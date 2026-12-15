"""Plain-English question -> SQL (Claude) -> guardrails -> rows. The model never sees data, only the schema."""

from pydantic import BaseModel, Field

from .catalog import prompt_schema
from .guard import Checked, check

SYSTEM = f"""You write one DuckDB SQL SELECT query that answers a business question about Contoso sales.
Use only these tables and columns:
{prompt_schema()}

Rules: amounts are USD; "sales" means SUM(SalesAmount); margin = SalesAmount - CostAmount; a year filter uses year(OrderDate)
or OrderYear; customer market = dim_customer.CountryCode; budget comparisons join fact_budget on market, category and month.
Return readable column aliases. If the question cannot be answered from these tables, set sql to an empty string and explain."""


class Answer(BaseModel):
    sql: str = Field(description="one DuckDB SELECT query, or empty if not answerable")
    explanation: str = Field(description="one sentence on what the query computes")


class Refused(Exception):
    pass


class ClaudeWriter:
    model = "claude-opus-5-5"

    def __init__(self, client=None):
        import anthropic

        self.client = client or anthropic.Anthropic()

    def write(self, question: str) -> Answer:
        r = self.client.beta.messages.parse(
            model=self.model, max_tokens=2048, system=SYSTEM, messages=[{"role": "user", "content": question}],
            output_format=Answer, output_config={"effort": "low"},
            betas=["server-side-fallback-2026-07-01"], fallbacks="default")
        if r.stop_reason == "refusal":
            raise Refused("model declined the question")
        return r.parsed_output


def answer(question: str, writer, engine, markets: list[str] | None) -> dict:
    a = writer.write(question)
    if not a.sql.strip():
        return {"question": question, "answerable": False, "explanation": a.explanation}
    checked: Checked = check(a.sql, markets)
    cols, rows = engine.run(checked.sql)
    return {"question": question, "answerable": True, "sql": checked.sql, "explanation": a.explanation, "columns": cols,
            "rows": [list(r) for r in rows], "tables": checked.tables}
