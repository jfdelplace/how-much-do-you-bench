#!/bin/bash
# Rebuilds the warehouse from scratch by replaying every daily load in order.
set -euo pipefail
CSV="${CUSTOMERS_CSV:-/app/data/customers_daily.csv}"
cd /app
rm -f /app/warehouse.duckdb
DAYS=$(python3 -c "
import csv
with open('$CSV') as f:
    print(' '.join(sorted({r['load_date'] for r in csv.DictReader(f)})))
")
for DAY in $DAYS; do
  /app/run_day.sh "$DAY"
done
echo "--- replayed daily loads"
