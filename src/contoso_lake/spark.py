"""Local Spark session with Delta (Fabric notebooks already have a session called `spark`)."""

from pyspark.sql import SparkSession


def local_session(app: str = "contoso-lake", memory: str = "2g") -> SparkSession:
    import os
    import sys

    from delta import configure_spark_with_delta_pip

    # Python workers must run the driver's interpreter (a runner's system python3 may be a different minor version).
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)

    b = (SparkSession.builder.appName(app).master("local[*]")
         .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
         .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
         .config("spark.driver.memory", memory)
         .config("spark.sql.shuffle.partitions", "8")
         .config("spark.sql.session.timeZone", "UTC")
         .config("spark.ui.enabled", "false"))
    return configure_spark_with_delta_pip(b).getOrCreate()
