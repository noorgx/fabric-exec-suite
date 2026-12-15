# Contoso Executive Suite on Microsoft Fabric

Showcase project (not client work). Executive, finance and operations reporting on Microsoft Fabric: Lakehouse
notebooks (bronze, silver, gold), a Power BI semantic model with row-level security and incremental refresh, a
three-page report, Git-based deployment with fabric-cicd, a web app that embeds the report and answers plain-English
questions with guarded text-to-SQL. Data: SQLBI's Contoso V2 sample (MIT), a standard Power BI benchmark dataset.

Fabric (Lakehouse, Data Factory, Spark 4) · Power BI (TMDL, PBIR, DAX, RLS) · fabric-cicd · PySpark + Delta · DuckDB · FastAPI · Claude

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

## Screenshots
Web app on the local gold tables (`DEMO_MODE=1`). One row-level security rule, three sign-ins.

| CEO: 8 markets, $31.6M | Europe manager: 5 markets, $10.2M | Australia manager: 1 market, $2.2M |
|---|---|---|
| ![CEO](docs/screenshots/01-ceo.png) | ![Europe](docs/screenshots/02-europe-manager.png) | ![Australia](docs/screenshots/03-australia-manager.png) |

The embedded Power BI report needs a Fabric workspace; questions need an Anthropic key.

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

## Run it

```bash
uv venv --python 3.12 && uv pip install -e ".[lake,app,dev]"      # Java 17+ for Spark
python scripts/get_data.py --size 100k                              # SQLBI Contoso V2 CSV
python -m contoso_lake.run_local --size 100k                        # bronze, silver, gold, reference.json, gold Parquet
pytest tests/unit && pytest -m spark tests/spark && pytest tests/eval
python scripts/validate_fabric.py                                   # report schemas + field references
DEMO_MODE=1 uvicorn exec_app.main:app --port 8091                   # http://localhost:8091
```

Questions need `ANTHROPIC_API_KEY`; embedding needs `PBI_TENANT_ID, PBI_CLIENT_ID, PBI_CLIENT_SECRET, PBI_WORKSPACE_ID, PBI_REPORT_ID`.

## Deploy to Fabric (not run here)

`.github/workflows/deploy.yml` (manual): builds the wheel into the Environment, publishes all items with fabric-cicd,
then runs the DAX parity and RLS check. Needs:

| Needs | For |
|---|---|
| Fabric capacity (F2 or more) and DEV/PROD workspaces | Lakehouse, notebooks, pipeline, model |
| Entra ID app (service principal), tenant setting "Service principals can use Fabric APIs" | fabric-cicd, embedding, parity check |
| Data Factory connection to the extract source | the copy activity |
| Entra groups for Executives and Market managers | role membership |

## Cost (list prices, estimate)

| Item | Monthly |
|---|---|
| Fabric F2 capacity, pay as you go | ~$263 (F64 ~$8,410 lets viewers read without Power BI licences) |
| Power BI Pro for authors | $14 per user |
| Claude questions (Opus 5.5, ~2k tokens in, 300 out) | ~$0.014 per question |
| Web app (small container) | ~$15 |

## Docs

- Diagrams: [docs/diagrams/architecture.drawio](docs/diagrams/architecture.drawio), 9 pages (context, containers,
  deployment, data flow, sequence with failure paths, use cases, modules, ERD, state machines).
- ADRs: [docs/adr](docs/adr).
