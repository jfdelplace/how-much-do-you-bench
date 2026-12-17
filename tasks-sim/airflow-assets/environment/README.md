# Data platform DAGs

Airflow 3 project. DAG files live in `dags/`; the Airflow home is
`/root/airflow` (SQLite, already migrated). `airflow dags list` shows what the
scheduler would pick up; `airflow dags list-import-errors` shows parse errors.
