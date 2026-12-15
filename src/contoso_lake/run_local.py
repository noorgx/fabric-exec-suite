"""python -m contoso_lake.run_local [--size 100k] : landing CSV -> bronze -> silver -> gold -> reference.json (same code as Fabric)."""

import argparse
import datetime as dt
import json
import pathlib
import time

from . import bronze, gold, reference, silver
from .spark import local_session


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--size", default="100k")
    p.add_argument("--root", default="data")
    a = p.parse_args()
    root = pathlib.Path(a.root).resolve().as_posix()
    spark = local_session()
    t0 = time.time()
    out = {"bronze": bronze.ingest(spark, f"{root}/landing/{a.size}", f"{root}/lake/bronze/", dt.datetime.now(dt.UTC).strftime("%Y%m%dT%H%M%S"))}
    out["silver"] = silver.build(spark, f"{root}/lake/bronze/", f"{root}/lake/silver/")
    out["gold"] = gold.build(spark, f"{root}/lake/silver/", f"{root}/lake/gold/")
    out["seconds"] = round(time.time() - t0, 1)
    # Parquet copy of gold for the local text-to-SQL app (DuckDB); in Fabric the app queries the SQL analytics endpoint.
    for t in out["gold"]:
        spark.read.format("delta").load(f"{root}/lake/gold/{t}").write.mode("overwrite").parquet(f"{root}/gold_parquet/{t}")
    ref = reference.compute(spark, f"{root}/lake/gold/")
    pathlib.Path(f"{root}/reference.json").write_text(json.dumps(ref, indent=2, default=str))
    print(json.dumps({**out, "reference_year": ref["year"], "sales": ref["total"]["sales_amount"]}, default=str, indent=1))


if __name__ == "__main__":
    main()
