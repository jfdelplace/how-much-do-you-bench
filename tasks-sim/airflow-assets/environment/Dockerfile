FROM hmdyb-task-base:1

ARG AIRFLOW_VERSION=3.0.6
RUN pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" \
      --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-3.12.txt" \
 && pip install --no-cache-dir pytest==8.4.1 pytest-json-ctrf==0.3.5

ENV AIRFLOW_HOME=/root/airflow \
    AIRFLOW__CORE__DAGS_FOLDER=/app/dags \
    PYTHONPATH=/app/dags \
    AIRFLOW__CORE__LOAD_EXAMPLES=False \
    AIRFLOW__CORE__EXECUTOR=LocalExecutor \
    AIRFLOW__DATABASE__SQL_ALCHEMY_CONN=sqlite:////root/airflow/airflow.db

WORKDIR /app
COPY dags/ /app/dags/
COPY README.md /app/README.md
RUN airflow db migrate > /tmp/migrate.log 2>&1 || (cat /tmp/migrate.log; exit 1)

RUN cd /app \
 && git init -q \
 && git config user.email fixtures@example.com \
 && git config user.name fixtures \
 && git add -A \
 && git commit -qm "task fixtures"

ENTRYPOINT []
CMD ["sleep", "infinity"]
