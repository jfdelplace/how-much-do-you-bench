---
name: dbt-projects
description: Use when working in a dbt project - models, incremental models, schema.yml tests, dbt build failures.
---
- Read `dbt_project.yml`, every `schema.yml`/model description (model-level too, not only columns) and the models: each sentence in a description ("unique", "never null", "one of ...", "every order has", "per day") is a rule that needs a test.
- Generic tests: unique, not_null, accepted_values (lists every allowed value from the description, not only values seen today; empty string is not NULL, add a test for it), relationships. Range/condition rules: a singular test in `tests/*.sql` returning violating rows, or a generic test with `where`/custom macro. Model-level rules ("one row per day", "no day missing", "totals match") need a singular test, e.g. a date spine `generate_series(min(d), max(d), interval 1 day)` left-joined to the data, returning missing days. No extra packages unless installed.
- Prove each test: break a COPY of the data once per rule, `dbt build` must fail on that test; restore, build passes.
- Incremental models: `is_incremental()` filter must use a load/ingest watermark, not a business timestamp; set `unique_key` so reloaded rows merge instead of duplicating. Compare the table with a full refresh (`dbt build --full-refresh`) and with the raw source (count, distinct keys, latest values).
- Keep `dbt build` output short: `dbt build 2>&1 | tail -n 30`, or `--quiet`.
