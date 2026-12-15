"""Reference values for the semantic model's measures, computed in SQL from gold.

After deployment, scripts/parity_check.py runs the same questions as DAX against the published model and compares:
a measure that disagrees with SQL by more than 0.01% is a bug in the model, not a rounding choice.
"""

from pyspark.sql import SparkSession


def compute(spark: SparkSession, gold: str) -> dict:
    for t in ("fact_sales", "dim_product", "dim_customer", "fact_budget", "dim_date"):
        spark.read.format("delta").load(f"{gold}{t}").createOrReplaceTempView(t)
    year = spark.sql("select max(year(OrderDate)) - 1 from fact_sales").first()[0]   # last full year
    one = lambda q: spark.sql(q).first().asDict()  # noqa: E731
    total = one(f"""select round(sum(SalesAmount), 2) as sales_amount, round(sum(SalesAmount - CostAmount), 2) as margin,
                           round(sum(SalesAmount - CostAmount) / sum(SalesAmount), 6) as margin_pct,
                           count(distinct OrderKey) as orders, round(sum(SalesAmount) / count(distinct OrderKey), 2) as avg_order_value,
                           round(avg(DeliveryDays), 4) as avg_delivery_days,
                           round(avg(case when DeliveryDays <= 7 then 1.0 else 0.0 end), 6) as on_time_pct
                    from fact_sales where year(OrderDate) = {year}""")
    prev = one(f"select round(sum(SalesAmount), 2) as sales_amount from fact_sales where year(OrderDate) = {year - 1}")
    budget = one(f"select round(sum(BudgetAmount), 2) as budget from fact_budget where year(MonthStart) = {year}")
    by_country = [r.asDict() for r in spark.sql(f"""
        select c.CountryCode, round(sum(f.SalesAmount), 2) as sales_amount from fact_sales f join dim_customer c using (CustomerKey)
        where year(f.OrderDate) = {year} group by 1 order by 1""").collect()]
    by_category = [r.asDict() for r in spark.sql(f"""
        select p.Category, round(sum(f.SalesAmount), 2) as sales_amount from fact_sales f join dim_product p using (ProductKey)
        where year(f.OrderDate) = {year} group by 1 order by 1""").collect()]
    return {"year": year, "total": total, "sales_py": prev["sales_amount"],
            "yoy_pct": round((total["sales_amount"] - prev["sales_amount"]) / prev["sales_amount"], 6) if prev["sales_amount"] else None,
            "budget": budget["budget"], "by_country": by_country, "by_category": by_category}
