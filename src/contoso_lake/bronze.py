"""Bronze: the files as delivered, typed as strings, plus load metadata. Append-only, one batch id per load."""

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

TABLES = ["sales", "orders", "orderrows", "customer", "product", "store", "date", "currencyexchange"]


def read_csv(spark: SparkSession, path: str) -> DataFrame:
    return spark.read.option("header", True).option("inferSchema", False).option("multiLine", False).option("escape", '"').csv(path)


def ingest(spark: SparkSession, landing: str, bronze: str, batch_id: str) -> dict[str, int]:
    """bronze is a prefix: "Tables/bronze_" in Fabric, ".../bronze/" locally."""
    counts = {}
    for t in TABLES:
        df = (read_csv(spark, f"{landing}/{t}.csv")
              .withColumn("_batch_id", F.lit(batch_id))
              .withColumn("_ingested_at", F.current_timestamp())
              .withColumn("_source_file", F.lit(f"{t}.csv")))
        df.write.format("delta").mode("append").option("mergeSchema", "true").save(f"{bronze}{t}")
        counts[t] = df.count()
    return counts
