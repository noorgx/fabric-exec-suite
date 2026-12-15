# 2. Medallion layers with quarantine, not silent drops

Date: 2026-12-15. Status: accepted.

## Decision
- Bronze: files as delivered, strings, append-only, batch id and ingest time.
- Silver: typed (empty string -> null), latest batch per business key, rules as SQL strings
  (quantity > 0, price >= 0, delivery after order, rate > 0, keys present). Failing rows go to `silver_quarantine_*`
  with the rule names. More than 1% quarantined fails the notebook, so the model keeps yesterday's data.
- Gold: star schema; personal data (names, addresses, birthdays, coordinates) stops at silver.

## Consequences
- A double delivery of the same files changes no counts (tested). Bad rows are visible and explainable.
