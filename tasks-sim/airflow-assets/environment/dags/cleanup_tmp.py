import pendulum
from airflow.sdk import DAG, task

with DAG(
    dag_id="cleanup_tmp",
    schedule="0 3 * * 0",
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=False,
    tags=["maintenance"],
) as dag:

    @task
    def purge():
        print("purging /tmp staging")

    purge()
