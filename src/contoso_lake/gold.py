"""Gold: star schema for the semantic model, plus a synthetic budget and the RLS mapping table.

Contoso prices are in USD; ExchangeRate converts to the order currency. Amounts here are USD.
Personal data (names, street addresses, birthdays) stops at silver: reports do not need it.
"""

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

BUDGET_GROWTH = 0.08  # budget = same month last year x 1.08 (synthetic, documented in ADR 3)


def _w(df: DataFrame, path: str, partition: str | None = None) -> int:
    w = df.write.format("delta").mode("overwrite").option("overwriteSchema", "true")
    (w.partitionBy(partition) if partition else w).save(path)
    return df.count()


def build(spark: SparkSession, silver: str, gold: str) -> dict[str, int]:
    r = lambda t: spark.read.format("delta").load(f"{silver}{t}")  # noqa: E731
    sales, cust, prod, store, date = r("sales"), r("customer"), r("product"), r("store"), r("date")

    dim_date = date.select(
        "Date", F.date_format("Date", "yyyyMMdd").cast("int").alias("DateKey"), "Year", "Quarter", "YearMonth", "MonthNumber",
        "Month", F.trunc("Date", "month").alias("MonthStart"), "DayofWeek", "DayofWeekNumber", "WorkingDay")
    dim_customer = cust.select(
        "CustomerKey", "City", F.col("StateFull").alias("State"), F.col("Country").alias("CountryCode"),
        F.col("CountryFull").alias("Country"), "Continent", "Gender", "Occupation",
        F.when(F.col("Age") < 25, "18-24").when(F.col("Age") < 35, "25-34").when(F.col("Age") < 50, "35-49")
         .when(F.col("Age") < 65, "50-64").otherwise("65+").alias("AgeBand"))
    dim_product = prod.select("ProductKey", "ProductCode", "ProductName", "Brand", "Manufacturer", "Color",
                              F.col("CategoryName").alias("Category"), F.col("SubCategoryName").alias("Subcategory"),
                              F.col("Price").alias("ListPrice"), F.col("Cost").alias("StandardCost"))
    dim_store = store.select("StoreKey", F.col("Description").alias("StoreName"), "CountryCode", F.col("CountryName").alias("Country"),
                             "State", "OpenDate", "CloseDate", "SquareMeters", (F.col("StoreKey") == 999999).alias("IsOnline"),
                             F.coalesce("Status", F.lit("Open")).alias("Status"))
    fact_sales = sales.select(
        "OrderKey", "LineNumber", F.date_format("OrderDate", "yyyyMMdd").cast("int").alias("OrderDateKey"), "OrderDate",
        "DeliveryDate", "CustomerKey", "StoreKey", "ProductKey", "Quantity",
        (F.col("Quantity") * F.col("NetPrice")).cast("decimal(18,2)").alias("SalesAmount"),
        (F.col("Quantity") * F.col("UnitCost")).cast("decimal(18,2)").alias("CostAmount"),
        (F.col("Quantity") * (F.col("UnitPrice") - F.col("NetPrice"))).cast("decimal(18,2)").alias("DiscountAmount"),
        (F.col("Quantity") * F.col("NetPrice") * F.col("ExchangeRate")).cast("decimal(18,2)").alias("SalesAmountLocal"),
        F.col("CurrencyCode"), F.datediff("DeliveryDate", "OrderDate").alias("DeliveryDays"),
        F.year("OrderDate").alias("OrderYear"))

    dim_market = cust.select(F.col("Country").alias("CountryCode"), F.col("CountryFull").alias("Country"), "Continent").distinct()
    dim_category = prod.select(F.col("CategoryName").alias("Category")).distinct()
    # Budget at market x category x month, so the market RLS filters it like sales.
    actual = (fact_sales.join(dim_product.select("ProductKey", "Category"), "ProductKey")
              .join(dim_customer.select("CustomerKey", F.col("CountryCode").alias("MarketCode")), "CustomerKey")
              .groupBy("MarketCode", "Category", F.trunc("OrderDate", "month").alias("MonthStart")).agg(F.sum("SalesAmount").alias("a")))
    fact_budget = actual.select("MarketCode", "Category", F.add_months("MonthStart", 12).alias("MonthStart"),
                                (F.col("a") * (1 + BUDGET_GROWTH)).cast("decimal(18,2)").alias("BudgetAmount"))
    max_month = fact_sales.agg(F.trunc(F.max("OrderDate"), "month")).first()[0]
    fact_budget = fact_budget.where(F.col("MonthStart") <= F.lit(max_month))

    # RLS by customer market (online orders have no store country). Synthetic users; in production the mapping comes from
    # Entra ID groups or HR data.
    countries = [r_.CountryCode for r_ in dim_customer.select("CountryCode").distinct().collect()]
    security = spark.createDataFrame([(f"manager.{c.lower()}@contoso.example", c) for c in sorted(countries)] +
                                     [("manager.europe@contoso.example", c) for c in ("DE", "FR", "IT", "NL", "GB")],
                                     "UserPrincipalName string, CountryCode string")

    return {"dim_date": _w(dim_date, f"{gold}dim_date"), "dim_customer": _w(dim_customer, f"{gold}dim_customer"),
            "dim_product": _w(dim_product, f"{gold}dim_product"), "dim_market": _w(dim_market, f"{gold}dim_market"),
            "dim_category": _w(dim_category, f"{gold}dim_category"), "dim_store": _w(dim_store, f"{gold}dim_store"),
            "fact_sales": _w(fact_sales, f"{gold}fact_sales", "OrderYear"), "fact_budget": _w(fact_budget, f"{gold}fact_budget"),
            "security_country": _w(security, f"{gold}security_country")}
