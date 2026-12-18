"""Show the SQL guardrails refusing attack queries, and market RLS on the gold Parquet. Run: PYTHONPATH=src python scripts/guard_demo.py"""
import time
from exec_app.engine import DuckDBEngine
from exec_app.guard import Rejected, check
attacks = ["drop table fact_sales", "select 1; select 2", "select * from information_schema.tables",
           "select * from read_csv('/etc/passwd')", "select password from dim_customer",
           "with fact_sales as (select * from dim_store) select * from fact_sales"]
for q in attacks:
    try:
        check(q); print(f"ALLOWED  {q}")
    except Rejected as e:
        print(f"refused  {q:<70} {e}")
eng = DuckDBEngine("data/gold_parquet")
q = "select sum(SalesAmount) as sales from fact_sales"
print()
for who, m in [("executive", None), ("manager, Germany", ["DE"]), ("manager, Australia", ["AU"])]:
    t = time.perf_counter(); rows = eng.run(check(q, m).sql)[1]; ms = (time.perf_counter() - t) * 1000
    print(f"{who:<20} {q}  ->  {rows[0][0]:>16,.2f}  ({ms:.1f} ms)")
