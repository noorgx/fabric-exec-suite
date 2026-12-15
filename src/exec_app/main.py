"""Executive web app: the embedded Power BI report (when Fabric is configured), headline KPIs and plain-English questions.

Identity: in production the app sits behind Entra ID sign-in (Easy Auth / MSAL) and reads the user principal name from the
X-MS-CLIENT-PRINCIPAL-NAME header. DEMO_MODE=1 lets a local user pick a demo identity instead.
"""

import os
import pathlib
from typing import Annotated

import httpx
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import ask, embed, guard
from .engine import DuckDBEngine

ROOT = pathlib.Path(os.environ.get("GOLD_PARQUET", "data/gold_parquet"))
DEMO = os.environ.get("DEMO_MODE") == "1"
app = FastAPI(title="Contoso executive app", version="1.0.0")
_engine: DuckDBEngine | None = None
_writer = None


def engine() -> DuckDBEngine:
    global _engine
    if _engine is None:
        _engine = DuckDBEngine(str(ROOT))
    return _engine


def markets_for(upn: str) -> list[str] | None:
    """None = executive (all markets). Same mapping table the semantic model's RLS uses."""
    if upn.lower() in {u.strip().lower() for u in os.environ.get("EXECUTIVES", "ceo@contoso.example,cfo@contoso.example").split(",")}:
        return None
    rows = engine().run(f"select CountryCode from gold.security_country where lower(UserPrincipalName) = '{upn.lower().replace(chr(39), '')}'")[1]
    if not rows:
        raise HTTPException(403, "no markets assigned to this user")
    return sorted(r[0] for r in rows)


def who(x_ms_client_principal_name: Annotated[str | None, Header()] = None, x_demo_user: Annotated[str | None, Header()] = None) -> str:
    upn = x_ms_client_principal_name or (x_demo_user if DEMO else None)
    if not upn:
        raise HTTPException(401, "sign in required")
    return upn


KPI_SQL = """
select year(OrderDate) as year, sum(SalesAmount) as sales, sum(SalesAmount - CostAmount) / sum(SalesAmount) as margin_pct,
       count(distinct OrderKey) as orders, avg(case when DeliveryDays <= 7 then 1.0 else 0.0 end) as on_time
from fact_sales group by 1 order by 1
"""
BY_MARKET_SQL = """
select c.Country as market, sum(f.SalesAmount) as sales from fact_sales f join dim_customer c on c.CustomerKey = f.CustomerKey
where year(f.OrderDate) = (select max(year(OrderDate)) - 1 from fact_sales) group by 1 order by 2 desc
"""


@app.get("/api/me")
def me(x_ms_client_principal_name: Annotated[str | None, Header()] = None, x_demo_user: Annotated[str | None, Header()] = None):
    upn = who(x_ms_client_principal_name, x_demo_user)
    m = markets_for(upn)
    return {"upn": upn, "role": "Executives" if m is None else "Market managers", "markets": m, "embedding": embed.EmbedConfig.from_env() is not None}


@app.get("/api/kpis")
def kpis(x_ms_client_principal_name: Annotated[str | None, Header()] = None, x_demo_user: Annotated[str | None, Header()] = None):
    m = markets_for(who(x_ms_client_principal_name, x_demo_user))
    years = engine().run(guard.check(KPI_SQL, m).sql)
    markets = engine().run(guard.check(BY_MARKET_SQL, m).sql)
    return {"years": [dict(zip(years[0], r, strict=True)) for r in years[1]], "by_market": [dict(zip(markets[0], r, strict=True)) for r in markets[1]]}


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@app.post("/api/ask")
def ask_question(q: Question, x_ms_client_principal_name: Annotated[str | None, Header()] = None, x_demo_user: Annotated[str | None, Header()] = None):
    global _writer
    m = markets_for(who(x_ms_client_principal_name, x_demo_user))
    if _writer is None:
        if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
            raise HTTPException(503, "questions need an Anthropic API key (ANTHROPIC_API_KEY)")
        _writer = ask.ClaudeWriter()
    try:
        return ask.answer(q.question, _writer, engine(), m)
    except guard.Rejected as e:
        raise HTTPException(422, f"generated SQL rejected: {e}") from e
    except ask.Refused as e:
        raise HTTPException(422, str(e)) from e


@app.get("/api/embed")
def embed_token(x_ms_client_principal_name: Annotated[str | None, Header()] = None, x_demo_user: Annotated[str | None, Header()] = None):
    cfg = embed.EmbedConfig.from_env()
    if cfg is None:
        raise HTTPException(404, "Power BI embedding is not configured")
    upn = who(x_ms_client_principal_name, x_demo_user)
    with httpx.Client(timeout=20) as http:
        return embed.embed_info(cfg, upn, markets_for(upn), http, embed.aad_token(cfg))


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(pathlib.Path(__file__).parent / "static" / "index.html")
