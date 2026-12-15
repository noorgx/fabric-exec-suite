"""SQL guardrails for generated queries, enforced by parsing (sqlglot), not by asking the model nicely:

- one statement, SELECT only (no DDL, DML, PRAGMA, COPY, ATTACH, functions that read files)
- only the gold tables in the catalog, unqualified (no schema hops), only known columns
- a row limit (default 1,000)
- the same market RLS as the semantic model: for a market manager, fact_sales, fact_budget, dim_customer and dim_market
  are replaced by CTEs filtered to their markets, so the query cannot see other markets whatever it says.
"""

from dataclasses import dataclass

import sqlglot
from sqlglot import exp

from .catalog import TABLES

MAX_ROWS = 1000
FORBIDDEN_FUNCS = {"read_csv", "read_csv_auto", "read_parquet", "read_json", "read_json_auto", "glob", "read_text", "read_blob",
                   "openrowset", "opendatasource", "xp_cmdshell", "load_extension", "sqlite_scan", "postgres_scan", "delta_scan", "iceberg_scan"}


class Rejected(ValueError):
    pass


@dataclass
class Checked:
    sql: str
    tables: list[str]


def check(sql: str, markets: list[str] | None = None, dialect: str = "duckdb", limit: int = MAX_ROWS) -> Checked:
    """markets=None: all markets (executives). markets=[...]: RLS to those customer markets."""
    try:
        statements = sqlglot.parse(sql, read=dialect)
    except sqlglot.errors.ParseError as e:
        raise Rejected(f"not valid SQL: {e}") from e
    statements = [s for s in statements if s is not None]
    if len(statements) != 1:
        raise Rejected("exactly one statement is allowed")
    tree = statements[0]
    if not isinstance(tree, exp.Query):
        raise Rejected(f"only SELECT queries are allowed, got {tree.key.upper()}")
    for node in tree.walk():
        if isinstance(node, exp.Command | exp.Insert | exp.Update | exp.Delete | exp.Create | exp.Drop | exp.Alter | exp.Pragma | exp.Copy):
            raise Rejected(f"{node.key.upper()} is not allowed")
        if isinstance(node, exp.Func):
            name = (node.sql_name() if not isinstance(node, exp.Anonymous) else node.name).lower()
            if name in FORBIDDEN_FUNCS:
                raise Rejected(f"function {name} is not allowed")
    cte_names = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
    if cte_names & set(TABLES):
        raise Rejected(f"CTE names may not shadow tables: {sorted(cte_names & set(TABLES))}")
    used = []
    for t in tree.find_all(exp.Table):
        name = t.name.lower()
        if name in cte_names:
            continue
        if t.args.get("db") or t.args.get("catalog"):
            raise Rejected(f"qualified table names are not allowed: {t.sql()}")
        if name not in TABLES:
            raise Rejected(f"unknown table {t.name}")
        used.append(name)
    known_cols = {c.lower() for _, cols in TABLES.values() for c in cols}
    aliases = {a.alias.lower() for a in tree.find_all(exp.Alias)}
    for c in tree.find_all(exp.Column):
        if c.name and c.name.lower() not in known_cols | aliases and not isinstance(c.this, exp.Star):
            raise Rejected(f"unknown column {c.name}")
    if not tree.args.get("limit"):
        tree = tree.limit(limit)
    else:
        n = tree.args["limit"].expression
        if not isinstance(n, exp.Literal) or int(n.this) > limit:
            tree = tree.limit(limit)
    if markets is not None:
        tree = _apply_rls(tree, markets)
    return Checked(tree.sql(dialect=dialect), sorted(set(used)))


def _apply_rls(tree: exp.Query, markets: list[str]) -> exp.Query:
    if not markets:
        raise Rejected("no markets assigned to this user")
    vals = ", ".join("'" + m.replace("'", "") + "'" for m in markets)
    ctes = {
        "dim_market": f"SELECT * FROM gold.dim_market WHERE CountryCode IN ({vals})",
        "dim_customer": f"SELECT * FROM gold.dim_customer WHERE CountryCode IN ({vals})",
        "fact_sales": f"SELECT f.* FROM gold.fact_sales f JOIN gold.dim_customer c ON c.CustomerKey = f.CustomerKey WHERE c.CountryCode IN ({vals})",
        "fact_budget": f"SELECT * FROM gold.fact_budget WHERE MarketCode IN ({vals})",
    }
    ours = [exp.CTE(this=sqlglot.parse_one(body, read="duckdb"), alias=exp.TableAlias(this=exp.to_identifier(name))) for name, body in ctes.items()]
    existing = tree.args.get("with_")
    tree.set("with_", exp.With(expressions=ours + (existing.expressions if existing else []), recursive=existing.args.get("recursive") if existing else None))
    return tree


def to_fabric(sql: str) -> str:
    """Same query for the Fabric SQL analytics endpoint (T-SQL), schema gold -> dbo."""
    return sqlglot.transpile(sql.replace("gold.", "dbo."), read="duckdb", write="tsql")[0]
