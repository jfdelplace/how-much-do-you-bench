# Net revenue does not match finance

`bash /app/run_report.sh` runs `/app/report.sql` on `/app/warehouse.duckdb` and
writes net revenue per month and channel to `/app/out/net_revenue.csv`.

Finance compared the March figures with the ledger and the report is far too
high for some channels. They want it to follow the net revenue definition in
`/app/docs/metrics.md`.

Fix `/app/report.sql`. Change nothing else: not the database, not
`run_report.sh`. Keep the columns `month` (like `2025-05`), `channel`, `orders`
and `net_revenue` (in euro, to the cent), one row per month and channel, sorted
by month, then channel. A month and channel without any order that counts has no row.

The same report runs on the database of our other region, so it has to work there too.
