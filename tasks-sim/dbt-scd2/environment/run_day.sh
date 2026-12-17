#!/bin/bash
# Loads one day's customer extract (YYYY-MM-DD) through the dbt project.
# Does not reset the warehouse: this is the daily job.
set -euo pipefail
DAY="$1"
CSV="${CUSTOMERS_CSV:-/app/data/customers_daily.csv}"
cd /app
python3 -c "
import duckdb
con = duckdb.connect('/app/warehouse.duckdb')
con.execute('''
    create or replace view raw_customers as
    select * from read_csv_auto('$CSV', header=true)
    where load_date = date '$DAY'
''')
con.close()
"
(cd /app/pipeline && dbt run --profiles-dir . --quiet)
