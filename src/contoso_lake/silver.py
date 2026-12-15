"""Silver: typed, deduplicated (latest batch wins), validated. Rows failing rules go to a quarantine table, not away."""

from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

SCHEMAS = {
    "sales": {"OrderKey": "bigint", "LineNumber": "int", "OrderDate": "date", "DeliveryDate": "date", "CustomerKey": "bigint",
              "StoreKey": "int", "ProductKey": "int", "Quantity": "int", "UnitPrice": "decimal(18,4)", "NetPrice": "decimal(18,4)",
              "UnitCost": "decimal(18,4)", "CurrencyCode": "string", "ExchangeRate": "decimal(18,6)"},
    "customer": {"CustomerKey": "bigint", "GeoAreaKey": "int", "Continent": "string", "Gender": "string", "City": "string",
                 "State": "string", "StateFull": "string", "Country": "string", "CountryFull": "string", "Birthday": "date",
                 "Age": "int", "Occupation": "string"},
    "product": {"ProductKey": "int", "ProductCode": "string", "ProductName": "string", "Manufacturer": "string", "Brand": "string",
                "Color": "string", "Cost": "decimal(18,4)", "Price": "decimal(18,4)", "CategoryKey": "int", "CategoryName": "string",
                "SubCategoryKey": "int", "SubCategoryName": "string"},
    "store": {"StoreKey": "int", "StoreCode": "int", "CountryCode": "string", "CountryName": "string", "State": "string",
              "OpenDate": "date", "CloseDate": "date", "Description": "string", "SquareMeters": "int", "Status": "string"},
    "date": {"Date": "date", "Year": "int", "Quarter": "string", "YearMonth": "string", "MonthNumber": "int", "Month": "string",
             "DayofWeek": "string", "DayofWeekNumber": "int", "WorkingDay": "boolean"},
    "currencyexchange": {"Date": "date", "FromCurrency": "string", "ToCurrency": "string", "Exchange": "decimal(18,6)"},
}
KEYS = {"sales": ["OrderKey", "LineNumber"], "customer": ["CustomerKey"], "product": ["ProductKey"], "store": ["StoreKey"],
        "date": ["Date"], "currencyexchange": ["Date", "FromCurrency", "ToCurrency"]}

# Rules per table: (name, SQL condition that must hold). Failing rows are quarantined with the rule names.
RULES = {
    "sales": [("quantity_positive", "Quantity > 0"), ("price_not_negative", "NetPrice >= 0"),
              ("delivery_after_order", "DeliveryDate >= OrderDate"), ("rate_positive", "ExchangeRate > 0"),
              ("keys_present", "OrderKey IS NOT NULL AND CustomerKey IS NOT NULL AND ProductKey IS NOT NULL AND StoreKey IS NOT NULL")],
    "product": [("price_not_negative", "Price >= 0")],
}


def cast(df: DataFrame, schema: dict[str, str]) -> DataFrame:
    # "0"/"1" flags need int first; empty strings become null for every type.
    def typed(c: str, t: str):
        v = F.when(F.trim(F.col(c)) == "", None).otherwise(F.col(c))
        return (v.cast("int").cast("boolean") if t == "boolean" else v.cast(t)).alias(c)

    return df.select(*[typed(c, t) for c, t in schema.items()], "_batch_id", "_ingested_at")


def latest(df: DataFrame, keys: list[str]) -> DataFrame:
    w = Window.partitionBy(*keys).orderBy(F.col("_ingested_at").desc(), F.col("_batch_id").desc())
    return df.withColumn("_rn", F.row_number().over(w)).where("_rn = 1").drop("_rn")


def validate(df: DataFrame, rules) -> tuple[DataFrame, DataFrame]:
    if not rules:
        return df, df.limit(0).withColumn("_failed_rules", F.array().cast("array<string>"))
    failed = F.array_compact(F.array(*[F.when(~F.coalesce(F.expr(cond), F.lit(False)), F.lit(name)) for name, cond in rules]))
    tagged = df.withColumn("_failed_rules", failed)
    return tagged.where(F.size("_failed_rules") == 0).drop("_failed_rules"), tagged.where(F.size("_failed_rules") > 0)


def build(spark: SparkSession, bronze: str, silver: str) -> dict[str, dict[str, int]]:
    out = {}
    for t, schema in SCHEMAS.items():
        raw = spark.read.format("delta").load(f"{bronze}{t}")
        good, bad = validate(latest(cast(raw, schema), KEYS[t]), RULES.get(t))
        good.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(f"{silver}{t}")
        bad.write.format("delta").mode("overwrite").option("overwriteSchema", "true").save(f"{silver}quarantine_{t}")
        out[t] = {"rows": good.count(), "quarantined": bad.count()}
    return out
