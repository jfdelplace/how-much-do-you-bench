import pendulum
from airflow.sdk import DAG, Asset, task

with DAG(
    dag_id="refresh_dashboard",
    schedule=[Asset("s3://lake/raw/orders")],
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=False,
    tags=["reporting"],
) as dag:

    @task
    def refresh():
        print("dashboard refreshed")

    refresh()
