---
name: dbt-projects
description: Use for dbt projects - models, incremental models, snapshots/SCD2 history, schema.yml and data tests, dbt build failures.
---
- Read `dbt_project.yml`, every `schema.yml`/model description (model-level too, not only columns) and the models: each sentence in a description ("unique", "never null", "one of ...", "every order has", "per day") is a rule that needs a test.
- Generic tests: unique, not_null, accepted_values (lists every allowed value from the description, not only values seen today; empty string is not NULL, add a test for it), relationships. Range/condition rules: a singular test in `tests/*.sql` returning violating rows, or a generic test with `where`/custom macro. Model-level rules ("one row per day", "no day missing", "totals match") need a singular test, e.g. a date spine left-joined to the data, returning missing days. DuckDB form that works (a bare `from generate_series(...)` gives a STRUCT that cannot be cast):
  `with b as (select min(order_date)::date lo, max(order_date)::date hi from {{ ref('stg_orders') }}), spine as (select cast(unnest(generate_series(lo, hi, interval 1 day)) as date) as d from b) select d from spine where d not in (select distinct order_date::date from {{ ref('stg_orders') }} where order_date is not null)`
  Every new test must have run once with `dbt build` and passed on today's data before you stop: a test with a runtime error fails the build. No extra packages unless installed.
- Prove each test: break a COPY of the data once per rule, `dbt build` must fail on that test; restore, build passes. Sandbox in ONE call, then loop over breakages in ONE script:
  `rm -rf /tmp/sb && cp -r /app/PROJ /tmp/sb && grep -rl '/app/' /tmp/sb --include=*.yml | xargs sed -i 's#/app/PROJ#/tmp/sb#g; s#/app/\([a-z_]*\)\.duckdb#/tmp/sb/\1.duckdb#g'`
  then a bash script: for each rule: restore raw files, apply one breakage (sed/echo >> csv), `dbt build -q --project-dir /tmp/sb --profiles-dir /tmp/sb >/dev/null 2>&1 && echo "MISSED rule" || echo "caught rule"`.
- Incremental models: `is_incremental()` filter must use a load/ingest watermark, not a business timestamp; set `unique_key` so reloaded rows merge instead of duplicating. Compare the table with a full refresh (`dbt build --full-refresh`) and with the raw source (count, distinct keys, latest values).
- Keep `dbt build` output short, always: `dbt build -q 2>&1 | tail -n 20` (only errors/failures are printed).
- SCD type 2 / history: use a dbt SNAPSHOT, do not hand-write merge logic (it costs many slow replays). Recipe (dbt >= 1.9, check `dbt --version`):
  `snapshots/x_snapshot.yml`:
  ```yaml
  snapshots:
    - name: customer_snapshot
      relation: ref('stg_customers')        # the model/source holding the latest extract
      config:
        strategy: check                     # new version only when these columns change
        unique_key: customer_id
        check_cols: [name, email, tier, city]   # exactly the tracked attributes (NULL-safe)
        updated_at: load_date               # version dates = the load date, not the run time
        snapshot_meta_column_names: {dbt_valid_from: valid_from, dbt_valid_to: valid_to}
        hard_deletes: ignore                # or invalidate / new_record if deletions must close a version
  ```
  Then the dimension is a plain view on it: `select customer_id, name, ..., cast(valid_from as date) as valid_from, cast(valid_to as date) as valid_to, valid_to is null as is_current from {{ ref('customer_snapshot') }}`.
  - The run scripts must execute it: `dbt build` (runs snapshots in DAG order) or `dbt snapshot` before `dbt run`. A rebuild "from scratch" must drop the snapshot table/db first (snapshots ignore --full-refresh).
  - Re-running the same day adds nothing; current rows have valid_to NULL (set `dbt_valid_to_current` only if asked). On dbt < 1.9 use the `{% snapshot %}` Jinja block in snapshots/*.sql with the same configs (no meta rename: alias dbt_valid_from in the view).
  - Check: one replay, then `select customer_id, count(*) filter (where valid_to is null) c from dim group by 1 having c <> 1` and the versions of 2-3 customers.
- Business-rule tests (ledgers, accounting): each sentence with must/never/only/each/every is a test, on the model it is stated for. Ledger invariants: per entry sum(debit)=sum(credit) with a tolerance (`having abs(sum(debit)-sum(credit)) > 0.005`), amount > 0 and side in (debit, credit), >= 2 lines per entry, one date and one currency per entry, account exists (relationships) and account_type in the FULL documented list, posting date inside an open period (bounds inclusive unless stated), unique line ids, not_null AND `<> ''`.
  - Pitfalls: `severity: warn`/`warn_if` never fails the build (leave the default error); a `where:` config can hide the violating rows; no `error_if: ">N"`.
  - If "rule" means transformation logic, dbt 1.8+ unit tests (models/*.yml, every ref the model uses listed as an input): `unit_tests: [{name: t, model: m, given: [{input: "ref('stg')", rows: [{id: 1, amount: 10}]}], expect: {rows: [{id: 1, balance: 10}]}}]`.
- Work fast: `dbt build --select model+ -q` and `dbt test --select x` instead of full builds; each dbt call costs a turn.
