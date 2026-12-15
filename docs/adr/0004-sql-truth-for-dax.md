# 4. SQL reference values to check DAX after every deployment

Date: 2026-12-15. Status: accepted.

## Context
- DAX cannot run without the Analysis Services engine, so CI cannot execute the measures.

## Decision
- The Lakehouse run computes the key numbers in Spark SQL from gold (`reference.json`: sales, margin %, orders, AOV,
  on-time %, sales last year, budget, by market and category).
- After deployment `scripts/parity_check.py` runs the same questions as DAX through the Power BI executeQueries API,
  also impersonating a market manager to prove RLS. Ratios must match to 0.01% relative (an absolute 0.01 tolerance
  would hide a one-point margin error; a unit test covers that), amounts to 0.01% or one cent.

## Consequences
- A wrong filter context or relationship shows up as a named failing measure on the first deploy.
