# 1. Every Fabric item is source code in Git

Date: 2026-12-15. Status: accepted.

## Decision
- Fabric items live in `fabric/` in Fabric's Git format: Lakehouse, Environment, 3 notebooks, Data Factory pipeline,
  semantic model as TMDL (PBIP), report as PBIR JSON.
- Business logic sits in a Python package (`src/contoso_lake`), shipped to Fabric as a wheel in the Environment.
  Notebooks are thin (parameters, one call, exit value), so the same code runs in CI on Spark 4.3 + Delta.
- Deployment with Microsoft's fabric-cicd library from GitHub Actions; per-workspace values in `parameter.yml`
  (SQL endpoint resolved by `$items.Lakehouse.lh_contoso.sqlendpoint`, connection ids from secrets).

## Consequences
- Every measure, visual and transform change is a reviewed diff. CI checks what Fabric would only find at publish time.
- Not deployed here: needs the owner's Fabric capacity, Entra app and workspaces (todo).
