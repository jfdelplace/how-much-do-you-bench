#!/bin/bash
# Reference solution:
#  - ingest_payments: the outlet used a mistyped URI ("payment") and sat on the
#    extract task, which would announce an update before anything is loaded.
#    Use the lake path the loader really writes to, on load_payments.
#  - finance_report: replace the 06:00 cron with an asset schedule on both
#    inputs (a list means "all of them").
set -euo pipefail
cd /app/dags

python3 - <<'PY'
import re
p = open("ingest_payments.py").read()
p = p.replace('Asset("s3://lake/raw/payment")', "Asset(PAYMENTS_PATH)")
p = p.replace("@task(outlets=[payments])\n    def extract_payments", "@task\n    def extract_payments")
p = p.replace("@task\n    def load_payments", "@task(outlets=[payments])\n    def load_payments")
open("ingest_payments.py", "w").write(p)

f = open("finance_report.py").read()
f = f.replace("from airflow.sdk import DAG, task", "from airflow.sdk import DAG, Asset, task\n\nfrom include.lake import ORDERS_PATH, PAYMENTS_PATH")
f = f.replace('schedule="0 6 * * *"', "schedule=[Asset(ORDERS_PATH), Asset(PAYMENTS_PATH)]")
open("finance_report.py", "w").write(f)
PY

airflow dags reserialize >/dev/null 2>&1 || true
