"""Every reference query in the eval set passes the guardrails and returns rows on the real gold data (needs the pipeline run)."""

import json
import pathlib

import pytest

from exec_app.engine import DuckDBEngine
from exec_app.guard import check

ROOT = pathlib.Path("data/gold_parquet")
CASES = json.load(open("evals/text_to_sql.json", encoding="utf-8"))


@pytest.fixture(scope="module")
def eng():
    if not (ROOT / "fact_sales").exists():
        pytest.skip("run the lakehouse pipeline first (python -m contoso_lake.run_local)")
    return DuckDBEngine(str(ROOT))


@pytest.mark.parametrize("case", [c for c in CASES if c["gold_sql"]], ids=lambda c: f"q{c['id']}")
def test_reference_query_is_valid_and_returns_rows(eng, case):
    cols, rows = eng.run(check(case["gold_sql"]).sql)
    assert rows and all(v is not None for v in rows[0])


def test_reference_totals_match_the_lakehouse_reference_values(eng):
    ref = json.load(open("data/reference.json")) if pathlib.Path("data/reference.json").exists() else None
    if not ref:
        pytest.skip("no reference.json")
    y = ref["year"]
    got = eng.run(check(f"select sum(SalesAmount) from fact_sales where OrderYear = {y}").sql)[1][0][0]
    assert abs(float(got) - float(ref["total"]["sales_amount"])) < 0.01
