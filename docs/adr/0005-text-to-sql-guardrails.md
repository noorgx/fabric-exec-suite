# 5. Text-to-SQL: the model writes SQL, a parser decides what runs

Date: 2026-12-15. Status: accepted.

## Decision
- Claude (claude-opus-5-5, structured output, low effort, server-side fallback on refusal) sees the gold schema and
  the question, never data.
- sqlglot parses the answer: one SELECT, catalog tables only, no schema-qualified names, known columns, no file or
  extension functions, CTE names may not shadow tables, LIMIT 1000.
- RLS: for a market manager, `fact_sales`, `fact_budget`, `dim_customer` and `dim_market` are replaced by filtered CTEs,
  so a query that avoids the customer table is still filtered (tested). Same mapping table as the semantic model.
- Local engine: DuckDB with gold loaded into memory and external access switched off and locked. In Fabric: the
  Lakehouse SQL endpoint; the query is transpiled to T-SQL.
- 20-question eval set with reference SQL; CI proves every reference query passes the guardrails on real gold data.
  Scoring the model needs an API key and a budget yes (todo).

## Consequences
- A prompt injection that produces DROP, file reads or another market's rows is rejected or filtered by code.
