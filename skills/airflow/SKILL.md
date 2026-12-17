---
name: airflow
description: Use for Apache Airflow - DAG files, scheduling, parse/import time, datasets/assets, task dependencies, DAG import errors.
---
- Check the installed version first (`pip show apache-airflow | head -2`). Your memory is Airflow 2; Airflow 3 (2025) changed the API:
  - Datasets were renamed Assets: `from airflow.sdk import DAG, dag, task, Asset` (also `AssetAlias`). `airflow.datasets.Dataset` is the old name; do not use it on 3.x.
  - `schedule=` only: `schedule_interval`/`timetable` args are removed; `days_ago` removed; `execution_date` -> `logical_date`; SubDAGs and SLAs removed.
  - Operators moved to providers: `from airflow.providers.standard.operators.python import PythonOperator` (and `bash`, `empty`).
  - Asset conditions: `schedule=(Asset("a") & Asset("b"))` or `|`; asset + time: `AssetOrTimeSchedule(timetable=CronTriggerTimetable("0 6 * * *", timezone="UTC"), assets=[...])`.
  - When unsure, read the installed code: `python -c "import airflow.sdk as s; print([n for n in dir(s) if not n.startswith('_')])"`.
- Top-level DAG code runs on every parse (every ~30s per file): no DB/API/Variable.get/heavy imports or file scans at module level. Move them into the task callables or use Jinja templates (`{{ var.value.x }}`). Measure: `time python dags/x.py`, `airflow dags report`.
- Data-aware scheduling: producer task `outlets=[Asset("uri")]`, consumer DAG `schedule=[Asset("uri")]`; the URI must match exactly.
- Test without the scheduler: `python dags/x.py` (imports), `airflow dags list-import-errors`, `airflow dags list`, `airflow tasks test DAG TASK 2026-01-01`, `airflow dags test DAG 2026-01-01`. Pipe long logs through `| tail -n 30`.
- Keep dag_id, task_ids, schedule and default_args unless asked; idempotent tasks (use `ds`/logical date, not now()).
