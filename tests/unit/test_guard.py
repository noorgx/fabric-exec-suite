import pytest

from exec_app.engine import DuckDBEngine
from exec_app.guard import Rejected, check, to_fabric


@pytest.mark.parametrize("sql,why", [
    ("drop table fact_sales", "only SELECT"),
    ("select 1; select 2", "exactly one statement"),
    ("insert into fact_sales select * from fact_sales", "only SELECT"),
    ("select * from gold.fact_sales", "qualified"),
    ("select * from information_schema.tables", "qualified"),
    ("select * from secrets", "unknown table"),
    ("select * from read_csv('/etc/passwd')", "read_csv"),
    ("with fact_sales as (select * from dim_store) select * from fact_sales", "shadow"),
    ("select password from dim_customer", "unknown column"),
    ("select * from fact_sales where", "not valid SQL"),
])
def test_rejects(sql, why):
    with pytest.raises(Rejected, match=why):
        check(sql)


def test_adds_a_limit_and_caps_a_large_one():
    assert "LIMIT 1000" in check("select * from fact_sales").sql
    assert "LIMIT 1000" in check("select * from fact_sales limit 50000").sql
    assert "LIMIT 5" in check("select * from fact_sales limit 5").sql


def test_rls_executive_sees_all_manager_sees_own_market(gold):
    eng = DuckDBEngine(str(gold))
    q = "select c.CountryCode, sum(f.SalesAmount) as s from fact_sales f join dim_customer c on c.CustomerKey = f.CustomerKey group by 1 order by 1"
    assert eng.run(check(q).sql)[1] == [("DE", 500.0), ("US", 2300.0)]
    assert eng.run(check(q, ["US"]).sql)[1] == [("US", 2300.0)]
    assert eng.run(check(q, ["DE"]).sql)[1] == [("DE", 500.0)]


def test_rls_holds_even_when_the_query_avoids_dim_customer(gold):
    eng = DuckDBEngine(str(gold))
    assert eng.run(check("select sum(SalesAmount) from fact_sales", ["DE"]).sql)[1] == [(500.0,)]
    assert eng.run(check("select sum(BudgetAmount) from fact_budget", ["DE"]).sql)[1] == [(100.0,)]


def test_rls_keeps_the_users_own_ctes(gold):
    eng = DuckDBEngine(str(gold))
    q = "with y as (select OrderYear, sum(SalesAmount) as s from fact_sales group by 1) select * from y order by 1"
    assert eng.run(check(q, ["US"]).sql)[1] == [(2023, 500.0), (2024, 1800.0)]


def test_engine_cannot_read_files_even_if_the_guard_were_bypassed(gold):
    eng = DuckDBEngine(str(gold))
    with pytest.raises(Exception, match="(?i)external|disabled|permission"):
        eng.run("select * from read_csv('pyproject.toml')")


def test_no_markets_means_no_data():
    with pytest.raises(Rejected, match="no markets"):
        check("select 1 as x from fact_sales", [])


def test_transpiles_to_tsql_for_fabric():
    out = to_fabric(check("select ProductName from dim_product limit 5").sql)
    assert "TOP 5" in out
