# 3. Import semantic model with incremental refresh, RLS and a calculation group

Date: 2026-12-15. Status: accepted.

## Decision
- Import from the Lakehouse SQL analytics endpoint. Sales has an incremental refresh policy: 5 years kept, last 10
  days refreshed (RangeStart/RangeEnd folded into the SQL query).
- RLS: Market managers filter `Market[Country Code]` by `USERPRINCIPALNAME()` through the hidden Security table.
  Market is shared by Customer (-> Sales) and Budget, so the budget follows the same rule. Executives see all.
- Budget is synthetic: the same month last year plus 8% (no budget in the sample data); stated in the measure description.
- 18 measures with formats and descriptions; time intelligence also as a calculation group.
- Tabular Editor 2 Best Practice Analyzer (Microsoft's 71 rules) in CI on Windows: 0 errors, 0 warnings. Two
  exemptions are annotated on the objects: date/code relationship keys (date table and small conformed dimensions)
  and the deliberate snowflake through Market and Category, which Budget needs.

## Consequences
- Market managers cannot see other markets' sales or budget, in the report or through the API (ADR 5).
