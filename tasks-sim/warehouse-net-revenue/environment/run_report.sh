#!/bin/bash
# Run report.sql on the warehouse and write the result as CSV.
set -euo pipefail
mkdir -p /app/out

python - <<'PY'
from pathlib import Path

import duckdb

con = duckdb.connect("/app/warehouse.duckdb", read_only=True)
con.execute(Path("/app/report.sql").read_text())
con.pl().write_csv("/app/out/net_revenue.csv")
PY
