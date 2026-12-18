# Contoso Executive Suite on Microsoft Fabric

Showcase project (not client work). Executive, finance and operations reporting on Microsoft Fabric. Data: SQLBI's Contoso V2 sample (MIT), a standard Power BI benchmark dataset.

- **Lakehouse:** notebooks in bronze, silver and gold layers.
- **Power BI:** a semantic model with row-level security and incremental refresh, and a three-page report.
- **Deployment:** Git-based, with fabric-cicd.
- **Web app:** embeds the report and answers plain-English questions with guarded text-to-SQL.
- **Stack:** Fabric (Lakehouse, Data Factory, Spark 4), Power BI (TMDL, PBIR, DAX, RLS), fabric-cicd, PySpark + Delta, DuckDB, FastAPI, Claude.

![Web app, signed in as the Europe market manager](docs/exec-app.png)

The Europe manager sees $10.2M of 2024 sales for 5 markets; the CEO sees $31.6M for 8. Same rule in the report and in questions.

## Results

| What | Number |
|---|---|
| Lakehouse run, 1M-order edition | **2,349,091 sales lines** bronze -> silver -> gold in 56 s (local Spark 4.3 + Delta, same code as the Fabric notebooks), 0 rows quarantined |
| Lakehouse run, 100K-order edition (CI) | 223,974 lines in 52 to 60 s; delivering the same files twice changes no counts |
| Semantic model | 10 tables, 18 measures, calculation group, 2 roles, incremental refresh (5 years, last 10 days); **Tabular Editor BPA: 0 errors, 0 warnings** on Microsoft's 71 rules |
| Report | 3 pages, 18 visuals; 25 JSON files valid against Microsoft's published schemas; all 32 field references exist in the model |
| Text-to-SQL guardrails | 10 attack cases rejected (DDL, multiple statements, file reads, schema hops, unknown tables and columns, CTE shadowing); RLS holds even when a query avoids the customer table |
| Query speed on 2.3M lines | 19 reference queries through the guardrails: p50 5.7 ms (executive), 11 ms (market manager with RLS), p95 under 30 ms |
| Tests | 27 unit, 8 Spark (incl. the real 100K run), 20 eval reference queries on real gold |

## What testing found

Not recorded for this project beyond the numbers above.

## How it works

```
Data Factory pipeline (daily 05:00 UTC)
  copy extract -> Files/landing
  nb_01_bronze  CSV -> bronze_* (strings, batch id)                        contoso_lake.bronze
  nb_02_silver  types, latest batch per key, rules -> silver_* / silver_quarantine_*  (>1% bad: stop)
  nb_03_gold    dim_*, fact_sales (by year), fact_budget, security_country, OPTIMIZE
  refresh       semantic model (incremental), alert email on failure
```

- **Semantic model** ([ADR 3](docs/adr/0003-semantic-model.md)): business names (Sales, Budget, Customer, Market,
  Calendar...), measures with formats and descriptions, `Market managers` role:
  `Market[Country Code] IN CALCULATETABLE(VALUES(Security[Country Code]), Security[UserPrincipalName] = USERPRINCIPALNAME())`.
  Market filters Customer -> Sales and Budget, so both follow the rule.
- **DAX parity** ([ADR 4](docs/adr/0004-sql-truth-for-dax.md)): the Lakehouse run writes reference values in SQL;
  after deploy, `scripts/parity_check.py` runs the same questions as DAX (executeQueries) and impersonates a manager.
- **Text-to-SQL** ([ADR 5](docs/adr/0005-text-to-sql-guardrails.md)): Claude writes SQL from the schema only; sqlglot
  decides what runs; RLS by filtered CTEs; DuckDB with file access off locally, T-SQL against the SQL endpoint in Fabric.
- **Embedding** ([ADR 6](docs/adr/0006-embedding.md)): service principal + GenerateToken with the user's identity and role.

## Screenshots

Web app on the local gold tables (`DEMO_MODE=1`). One row-level security rule, three sign-ins. The embedded Power BI report needs a Fabric workspace; questions need an Anthropic key.

<!-- gallery:screenshots:start -->
5 screenshots from local runs (showcase, not client data).

<table>
<tr><td width="50%" valign="top"><a href="docs/screenshots/01-ceo.png"><img src="docs/screenshots/01-ceo.png" alt="CEO: 8 markets, $31.6M of 2024 sales"></a><br><sub>CEO: 8 markets, $31.6M of 2024 sales</sub></td><td width="50%" valign="top"><a href="docs/screenshots/02-europe-manager.png"><img src="docs/screenshots/02-europe-manager.png" alt="Europe manager: 5 markets, $10.2M, same row-level security rule"></a><br><sub>Europe manager: 5 markets, $10.2M, same row-level security rule</sub></td></tr>
<tr><td width="50%" valign="top"><a href="docs/screenshots/03-australia-manager.png"><img src="docs/screenshots/03-australia-manager.png" alt="Australia manager: 1 market, $2.2M"></a><br><sub>Australia manager: 1 market, $2.2M</sub></td><td width="50%" valign="top"><a href="docs/screenshots/04-sql-guardrails.png"><img src="docs/screenshots/04-sql-guardrails.png" alt="SQL guardrails: 6 attack queries refused; the same query returns each manager only their market (2.3M lines, 5 to 7 ms)"></a><br><sub>SQL guardrails: 6 attack queries refused; the same query returns each manager only their market (2.3M lines, 5 to 7 ms)</sub></td></tr>
<tr><td width="50%" valign="top"><a href="docs/screenshots/05-tests.png"><img src="docs/screenshots/05-tests.png" alt="47 tests pass (27 unit, 20 eval); 25 report JSON files and 32 field references valid"></a><br><sub>47 tests pass (27 unit, 20 eval); 25 report JSON files and 32 field references valid</sub></td></tr>
</table>
<!-- gallery:screenshots:end -->

## Architecture

<!-- gallery:architecture:start -->
Nine draw.io diagrams; source in `docs/diagrams/architecture.drawio`. Click for full size.

<table>
<tr><td width="33%" valign="top"><a href="docs/diagrams/1-context.png"><img src="docs/diagrams/1-context.png" alt="1. System context"></a><br><sub>1. System context</sub></td><td width="33%" valign="top"><a href="docs/diagrams/2-containers.png"><img src="docs/diagrams/2-containers.png" alt="2. Containers"></a><br><sub>2. Containers</sub></td><td width="33%" valign="top"><a href="docs/diagrams/3-deployment.png"><img src="docs/diagrams/3-deployment.png" alt="3. Deployment"></a><br><sub>3. Deployment</sub></td></tr>
<tr><td width="33%" valign="top"><a href="docs/diagrams/4-data-flow.png"><img src="docs/diagrams/4-data-flow.png" alt="4. Data flow"></a><br><sub>4. Data flow</sub></td><td width="33%" valign="top"><a href="docs/diagrams/5-sequence.png"><img src="docs/diagrams/5-sequence.png" alt="5. Sequence"></a><br><sub>5. Sequence</sub></td><td width="33%" valign="top"><a href="docs/diagrams/6-use-cases.png"><img src="docs/diagrams/6-use-cases.png" alt="6. Use cases"></a><br><sub>6. Use cases</sub></td></tr>
<tr><td width="33%" valign="top"><a href="docs/diagrams/7-modules.png"><img src="docs/diagrams/7-modules.png" alt="7. Modules"></a><br><sub>7. Modules</sub></td><td width="33%" valign="top"><a href="docs/diagrams/8-data-model.png"><img src="docs/diagrams/8-data-model.png" alt="8. ERD"></a><br><sub>8. ERD</sub></td><td width="33%" valign="top"><a href="docs/diagrams/9-state-machines.png"><img src="docs/diagrams/9-state-machines.png" alt="9. State machine"></a><br><sub>9. State machine</sub></td></tr>
</table>
<!-- gallery:architecture:end -->

## Run it

```bash
uv venv --python 3.12 && uv pip install -e ".[lake,app,dev]"      # Java 17+ for Spark
python scripts/get_data.py --size 100k                              # SQLBI Contoso V2 CSV
python -m contoso_lake.run_local --size 100k                        # bronze, silver, gold, reference.json, gold Parquet
pytest tests/unit && pytest -m spark tests/spark && pytest tests/eval
python scripts/validate_fabric.py                                   # report schemas + field references
PYTHONPATH=src python scripts/guard_demo.py                         # guardrails + RLS on gold
DEMO_MODE=1 uvicorn exec_app.main:app --port 8091                   # http://localhost:8091
```

Questions need `ANTHROPIC_API_KEY`; embedding needs `PBI_TENANT_ID, PBI_CLIENT_ID, PBI_CLIENT_SECRET, PBI_WORKSPACE_ID, PBI_REPORT_ID`.

## Cloud version

Deploy to Fabric (not run here). `.github/workflows/deploy.yml` (manual): builds the wheel into the Environment, publishes all items with fabric-cicd, then runs the DAX parity and RLS check. Needs:

| Needs | For |
|---|---|
| Fabric capacity (F2 or more) and DEV/PROD workspaces | Lakehouse, notebooks, pipeline, model |
| Entra ID app (service principal), tenant setting "Service principals can use Fabric APIs" | fabric-cicd, embedding, parity check |
| Data Factory connection to the extract source | the copy activity |
| Entra groups for Executives and Market managers | role membership |

Cost (list prices, estimate):

| Item | Monthly |
|---|---|
| Fabric F2 capacity, pay as you go | ~$263 (F64 ~$8,410 lets viewers read without Power BI licences) |
| Power BI Pro for authors | $14 per user |
| Claude questions (Opus 5.5, ~2k tokens in, 300 out) | ~$0.014 per question |
| Web app (small container) | ~$15 |

## Decisions

<!-- gallery:decisions:start -->
- [1. Every Fabric item is source code in Git](docs/adr/0001-everything-in-git.md)
- [2. Medallion layers with quarantine, not silent drops](docs/adr/0002-medallion-and-quality.md)
- [3. Import semantic model with incremental refresh, RLS and a calculation group](docs/adr/0003-semantic-model.md)
- [4. SQL reference values to check DAX after every deployment](docs/adr/0004-sql-truth-for-dax.md)
- [5. Text-to-SQL: the model writes SQL, a parser decides what runs](docs/adr/0005-text-to-sql-guardrails.md)
- [6. Power BI Embedded "app owns data" with the user's identity](docs/adr/0006-embedding.md)
<!-- gallery:decisions:end -->

## Limits

- Not deployed to Fabric: needs a capacity, an Entra app and workspaces (table above).
- The embedded Power BI report needs a Fabric workspace; questions need an Anthropic key.
