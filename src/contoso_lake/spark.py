"""Local Spark session with Delta (Fabric notebooks already have a session called `spark`)."""

from pyspark.sql import SparkSession


def local_session(app: str = "contoso-lake", memory: str = "2g") -> SparkSession:
    from delta import configure_spark_with_delta_pip

    b = (SparkSession.builder.appName(app).master("local[*]")
         .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
         .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
         .config("spark.driver.memory", memory)
         .config("spark.sql.shuffle.partitions", "8")
         .config("spark.sql.session.timeZone", "UTC")
         .config("spark.ui.enabled", "false"))
    return configure_spark_with_delta_pip(b).getOrCreate()
