# Tests for the ledger project

`/app/ledger` is a small dbt project on DuckDB. Every night the bookkeeping
system replaces the files in `/app/ledger/raw`, and then `dbt build` runs in
`/app/ledger`.

Last quarter a journal entry went in with a debit of 1,250.00 and a credit of
1,205.00. Nobody noticed until the trial balance was off by 45.00. The build was
green.

The project has no tests. `models/schema.yml` and `docs/ledger_rules.md`
describe what must be true of the data. Add tests, so that `dbt build` fails when
the data breaks one of those rules, and passes as long as it does not.

- Today's files are fine.
- The models keep returning what they return now.
- Use the dbt that is installed, without extra packages.
