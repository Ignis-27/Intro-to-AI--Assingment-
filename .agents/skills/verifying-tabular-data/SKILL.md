---
name: verifying-tabular-data
description: Validates tabular datasets (CSV, Parquet, Excel, SQL tables, DataFrames) for schema, types, nulls, duplicates, ranges, referential integrity, and distribution drift before they are used for analysis, reporting, or modeling — and verifies that transformations preserve row counts and totals. Use when loading new data, joining/merging tables, building ETL pipelines, or before trusting any computed number. Do not use for unstructured text/image data, or for tiny hand-written fixtures already covered by unit tests.
---

# Verifying Tabular Data

## On ingest — profile before use
1. **Shape:** row/column counts; compare to expectation or source system.
2. **Schema:** column names, dtypes, parse failures (dates, numerics stored as strings, locale decimals).
3. **Keys:** primary key uniqueness; duplicate rows (exact and by key).
4. **Nulls:** per-column null %, and whether nulls are allowed; sentinel values (`-1`, `9999`, `""`, `"N/A"`).
5. **Ranges & domains:** min/max, negative where impossible, enum values outside allowed set, future dates.
6. **Referential integrity:** foreign keys exist in parent tables; orphan counts.
7. **Distributions:** summary stats; compare to previous load for drift.

## On transform — assert invariants
- Row counts before/after every join, filter, and groupby; explain every change.
- Joins: check key cardinality first (1:1, 1:N, N:M). Unexpected fan-out = bug.
- Control totals (sums of amounts, counts per category) reconcile between source and output.
- No silent type coercion; no silent dropping of NaN in aggregates without noting it.

## Encode checks as code
Write assertions (plain `assert`, pandera, Great Expectations, dbt tests, or SQL checks) that run in the pipeline and fail loudly. Keep them next to the transform.

## Privacy & security
- Treat PII columns explicitly: minimize, mask in samples/logs, never paste raw PII into chat or docs.
- Don't print full datasets; show `head()` with sensitive columns redacted.

## Report
```
DATASET: name (rows × cols, source, loaded at)
CHECKS: ✅ schema ✅ keys ❌ nulls in `amount` (2.3%) ...
RECONCILIATION: source total X vs output total Y (Δ ...)
ACTIONS: ...
```
