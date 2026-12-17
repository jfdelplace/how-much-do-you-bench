import pendulum
from airflow.sdk import DAG, Asset, task

from include.lake import ORDERS_PATH, write_partition

orders = Asset(ORDERS_PATH)

with DAG(
    dag_id="ingest_orders",
    schedule="0 2 * * *",
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=False,
    tags=["ingest"],
) as dag:

    @task
    def extract_orders():
        return "orders.json"

    @task(outlets=[orders])
    def load_orders(path: str, ds=None):
        write_partition(ORDERS_PATH, ds)

    load_orders(extract_orders())
