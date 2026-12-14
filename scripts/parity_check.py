"""After deployment: run DAX against the published model (Power BI executeQueries) and compare with data/reference.json,
the same numbers computed in SQL from gold. Any measure off by more than 0.01% fails.

Env: PBI_TENANT_ID, PBI_CLIENT_ID, PBI_CLIENT_SECRET, PBI_WORKSPACE_ID, PBI_DATASET_ID. Also checks RLS: a market manager
identity must see only their market's sales."""

import json
import math
import os
import sys

import httpx

API = "https://api.powerbi.com/v1.0/myorg"


def dax_queries(ref: dict) -> dict[str, str]:
    y = ref["year"]
    f = f"Calendar[Year] = {y}"
    return {
        "sales_amount": f"EVALUATE ROW(\"v\", CALCULATE([Sales Amount], {f}))",
        "margin_pct": f"EVALUATE ROW(\"v\", CALCULATE([Margin %], {f}))",
        "orders": f"EVALUATE ROW(\"v\", CALCULATE([Orders], {f}))",
        "avg_order_value": f"EVALUATE ROW(\"v\", CALCULATE([Avg Order Value], {f}))",
        "on_time_pct": f"EVALUATE ROW(\"v\", CALCULATE([On-time %], {f}))",
        "sales_py": f"EVALUATE ROW(\"v\", CALCULATE([Sales PY], {f}))",
        "budget": f"EVALUATE ROW(\"v\", CALCULATE([Budget], {f}))",
    }


def expected(ref: dict) -> dict[str, float]:
    t = ref["total"]
    return {"sales_amount": t["sales_amount"], "margin_pct": t["margin_pct"], "orders": t["orders"], "avg_order_value": t["avg_order_value"],
            "on_time_pct": t["on_time_pct"], "sales_py": ref["sales_py"], "budget": ref["budget"]}


def run(http: httpx.Client, token: str, ws: str, ds: str, dax: str, user: str | None = None) -> float:
    body = {"queries": [{"query": dax}], "serializerSettings": {"includeNulls": True}}
    if user:
        body["impersonatedUserName"] = user
    r = http.post(f"{API}/groups/{ws}/datasets/{ds}/executeQueries", headers={"Authorization": f"Bearer {token}"}, json=body)
    r.raise_for_status()
    row = r.json()["results"][0]["tables"][0]["rows"][0]
    return float(next(iter(row.values())))


def compare(ref: dict, measured: dict[str, float]) -> list[str]:
    bad = []
    for k, want in expected(ref).items():
        got = measured[k]
        # Ratios: 0.01% relative only (an absolute 0.01 would hide a 1-point margin error). Amounts: also allow 1 cent.
        tol = {"rel_tol": 1e-4} if k.endswith("pct") else {"rel_tol": 1e-4, "abs_tol": 0.01}
        if not math.isclose(float(got), float(want), **tol):
            bad.append(f"{k}: DAX {got} vs SQL {want}")
    return bad


def main() -> int:
    from exec_app.embed import EmbedConfig, aad_token

    ref = json.load(open("data/reference.json"))
    cfg = EmbedConfig(os.environ["PBI_TENANT_ID"], os.environ["PBI_CLIENT_ID"], os.environ["PBI_CLIENT_SECRET"], os.environ["PBI_WORKSPACE_ID"], "-")
    ds = os.environ["PBI_DATASET_ID"]
    token = aad_token(cfg)
    with httpx.Client(timeout=60) as http:
        measured = {k: run(http, token, cfg.workspace, ds, q) for k, q in dax_queries(ref).items()}
        bad = compare(ref, measured)
        de = next(c for c in ref["by_country"] if c["CountryCode"] == "DE")
        de_seen = run(http, token, cfg.workspace, ds, f"EVALUATE ROW(\"v\", CALCULATE([Sales Amount], Calendar[Year] = {ref['year']}))",
                      user="manager.de@contoso.example")
        if not math.isclose(de_seen, float(de["sales_amount"]), rel_tol=1e-4):
            bad.append(f"RLS: manager.de sees {de_seen}, expected only DE = {de['sales_amount']}")
    print("\n".join(bad) or f"all {len(measured)} measures match SQL; RLS holds")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
