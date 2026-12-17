FROM hmdyb-task-base:1

RUN pip install --no-cache-dir \
      dbt-core==1.9.4 \
      dbt-duckdb==1.9.3 \
      duckdb==1.4.1 \
      pytest==8.4.1 \
      pytest-json-ctrf==0.3.5

WORKDIR /app
COPY pipeline/ /app/pipeline/
COPY run_pipeline.sh run_day.sh /app/
COPY generate_data.py /app/generate_data.py
RUN chmod +x /app/run_pipeline.sh /app/run_day.sh \
 && mkdir -p /app/data && python /app/generate_data.py /app/data/customers_daily.csv

RUN cd /app \
 && git init -q \
 && git config user.email fixtures@example.com \
 && git config user.name fixtures \
 && git add -A \
 && git commit -qm "task fixtures"
