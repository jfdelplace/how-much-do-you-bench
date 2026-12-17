import pendulum
from airflow.sdk import DAG, Asset, task

from include.lake import PAYMENTS_PATH, write_partition

payments = Asset("s3://lake/raw/payment")

with DAG(
    dag_id="ingest_payments",
    schedule="30 2 * * *",
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=False,
    tags=["ingest"],
) as dag:

    @task(outlets=[payments])
    def extract_payments():
        return "payments.json"

    @task
    def load_payments(path: str, ds=None):
        write_partition(PAYMENTS_PATH, ds)

    load_payments(extract_payments())
