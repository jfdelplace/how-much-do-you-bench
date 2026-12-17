import pendulum
from airflow.sdk import DAG, task

with DAG(
    dag_id="finance_report",
    schedule="0 6 * * *",
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=False,
    tags=["reporting"],
) as dag:

    @task
    def join_orders_and_payments():
        print("joining raw orders with raw payments")

    @task
    def publish_report():
        print("report published")

    join_orders_and_payments() >> publish_report()
