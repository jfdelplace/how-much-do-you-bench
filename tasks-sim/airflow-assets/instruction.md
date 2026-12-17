The finance report is regularly built on yesterday's data. `finance_report` is
scheduled for 06:00, but the two ingest DAGs it reads from (`ingest_orders` and
`ingest_payments`) land their data at different moments and sometimes late, so
the report sometimes runs before one of them has finished.

Make `finance_report` run when its inputs have actually been refreshed: once
both the raw orders and the raw payments have been loaded, and not at a fixed
time. The DAGs are in `/app/dags` (Airflow 3, see `/app/README.md`).

Leave the other DAGs' behaviour alone; `refresh_dashboard` already works and
other teams depend on it.
