"""Query execution. Local: DuckDB over the gold Parquet export (schema gold + views in main for executives).
Fabric: the Lakehouse SQL analytics endpoint over TDS with an Entra ID token (pyodbc), not exercised in CI."""

import pathlib

import duckdb

from .catalog import TABLES


class DuckDBEngine:
    def __init__(self, parquet_root: str):
        self.con = duckdb.connect(":memory:")
        self.con.execute("create schema gold")
        root = pathlib.Path(parquet_root).as_posix()
        for t in TABLES:
            # Loaded into memory (2.2M lines at the 1M-order size is ~200 MB), so file access can be switched off below.
            self.con.execute(f"create table gold.{t} as select * from read_parquet('{root}/{t}/*.parquet')")
            self.con.execute(f"create view main.{t} as select * from gold.{t}")
        # The RLS mapping: read by the app, never exposed to generated SQL (no main view; the guard rejects gold.* names).
        self.con.execute(f"create table gold.security_country as select * from read_parquet('{root}/security_country/*.parquet')")
        self.con.execute("set enable_external_access = false")   # generated SQL cannot read files after this point
        self.con.execute("set lock_configuration = true")

    def run(self, sql: str) -> tuple[list[str], list[tuple]]:
        cur = self.con.cursor()
        cur.execute(sql)
        return [d[0] for d in cur.description], cur.fetchall()
