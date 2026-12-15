"""Medallion rules on small hand-made data (fast), then the real 100K-order run (slow, CI)."""

import datetime as dt
import json
import pathlib

import pytest
from pyspark.sql import functions as F

from contoso_lake import gold, silver

pytestmark = pytest.mark.spark
SALES_COLS = list(silver.SCHEMAS["sales"])


def sales_row(order, line=0, qty="1", price="10", cost="4", od="2024-03-01", dd="2024-03-04", batch="b1", at="2024-03-05 00:00:00"):
    return (str(order), str(line), od, dd, "1", "10", "100", qty, price, price, cost, "USD", "1.0", batch, at)


def bronze_sales(spark, rows):
    return spark.createDataFrame(rows, SALES_COLS + ["_batch_id", "_ingested_at"]).withColumn("_ingested_at", F.to_timestamp("_ingested_at"))


def test_failed_rules_are_quarantined_with_reasons_not_dropped(spark):
    df = silver.cast(bronze_sales(spark, [sales_row(1), sales_row(2, qty="0"), sales_row(3, od="2024-03-05", dd="2024-03-01"),
                                          sales_row(4, qty="-2", od="2024-03-05", dd="2024-03-01")]), silver.SCHEMAS["sales"])
    good, bad = silver.validate(df, silver.RULES["sales"])
    assert [r.OrderKey for r in good.collect()] == [1]
    reasons = {r.OrderKey: sorted(r._failed_rules) for r in bad.collect()}
    assert reasons == {2: ["quantity_positive"], 3: ["delivery_after_order"], 4: ["delivery_after_order", "quantity_positive"]}


def test_reloaded_batch_keeps_one_row_per_key_latest_wins(spark):
    rows = [sales_row(1, price="10", batch="b1", at="2024-03-05 00:00:00"), sales_row(1, price="12", batch="b2", at="2024-03-06 00:00:00")]
    out = silver.latest(silver.cast(bronze_sales(spark, rows), silver.SCHEMAS["sales"]), silver.KEYS["sales"]).collect()
    assert len(out) == 1 and float(out[0].NetPrice) == 12.0


def test_empty_strings_become_nulls_and_nulls_fail_key_rule(spark):
    df = silver.cast(bronze_sales(spark, [sales_row(1)]).withColumn("CustomerKey", F.lit("")), silver.SCHEMAS["sales"])
    good, bad = silver.validate(df, silver.RULES["sales"])
    assert good.count() == 0 and bad.first()._failed_rules == ["keys_present"]


@pytest.fixture(scope="module")
def lake(spark, tmp_path_factory):
    """The real pipeline on the 100K-order Contoso files (scripts/get_data.py), once per test module."""
    root = pathlib.Path("data")
    if not (root / "landing/100k/sales.csv").exists():
        pytest.skip("run scripts/get_data.py first")
    from contoso_lake import bronze, reference

    out = tmp_path_factory.mktemp("lake").as_posix()
    land = (root / "landing/100k").resolve().as_posix()
    first = bronze.ingest(spark, land, f"{out}/bronze/", "b1")
    bronze.ingest(spark, land, f"{out}/bronze/", "b2")                     # the same files delivered twice
    s = silver.build(spark, f"{out}/bronze/", f"{out}/silver/")
    g = gold.build(spark, f"{out}/silver/", f"{out}/gold/")
    ref = reference.compute(spark, f"{out}/gold/")
    pathlib.Path("data").mkdir(exist_ok=True)
    pathlib.Path("data/reference-test.json").write_text(json.dumps(ref, default=str, indent=1))
    return {"root": out, "bronze": first, "silver": s, "gold": g, "ref": ref}


def test_double_delivery_does_not_double_silver_or_gold(lake):
    assert lake["silver"]["sales"]["rows"] == lake["bronze"]["sales"] == lake["gold"]["fact_sales"]


def test_gold_has_no_personal_data(spark, lake):
    cols = set(spark.read.format("delta").load(f"{lake['root']}/gold/dim_customer").columns)
    assert not cols & {"GivenName", "Surname", "StreetAddress", "Birthday", "Latitude", "Longitude", "ZipCode"}


def test_budget_is_last_year_plus_8_percent(spark, lake):
    g = lake["root"] + "/gold/"
    spark.read.format("delta").load(f"{g}fact_sales").createOrReplaceTempView("fs")
    spark.read.format("delta").load(f"{g}dim_customer").createOrReplaceTempView("dc")
    spark.read.format("delta").load(f"{g}fact_budget").createOrReplaceTempView("fb")
    y = lake["ref"]["year"]
    actual_py = spark.sql(f"select sum(SalesAmount) from fs where year(OrderDate) = {y - 1}").first()[0]
    budget = spark.sql(f"select sum(BudgetAmount) from fb where year(MonthStart) = {y}").first()[0]
    assert abs(float(budget) - float(actual_py) * 1.08) < 1.0     # cents of rounding across rows


def test_every_market_has_a_manager_and_security_covers_all_markets(spark, lake):
    g = lake["root"] + "/gold/"
    markets = {r.CountryCode for r in spark.read.format("delta").load(f"{g}dim_market").collect()}
    mapped = {r.CountryCode for r in spark.read.format("delta").load(f"{g}security_country").collect()}
    assert markets == mapped and len(markets) == 8


def test_reference_values_are_consistent(lake):
    r = lake["ref"]
    assert abs(sum(float(c["sales_amount"]) for c in r["by_country"]) - float(r["total"]["sales_amount"])) < 0.05
    assert abs(sum(float(c["sales_amount"]) for c in r["by_category"]) - float(r["total"]["sales_amount"])) < 0.05
    assert 0 < float(r["total"]["margin_pct"]) < 1 and r["total"]["orders"] > 10_000
    assert dt.date.today().year >= r["year"] >= 2020
