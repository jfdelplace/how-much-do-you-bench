---
name: sql-pitfalls
description: Use when writing or fixing SQL (DuckDB, dbt models, reports) - joins, dates, NULLs, history/validity tables, aggregations.
---
Check each of these against the query; each one silently gives plausible wrong numbers:

- `x NOT IN (subquery)` is never true if the subquery has a NULL. Use `NOT EXISTS`.
- `month(d)`/`extract(month)` drops the year. Group by `date_trunc('month', d)` or `strftime(d, '%Y-%m')`.
- `count(col)` skips NULLs, `count(*)` does not. `sum` of nothing is NULL: `coalesce(sum(x), 0)`.
- NULL in `=`, `<>`, `IN`, `CASE` comparisons is unknown, not false. Filters like `country <> 'BE'` drop NULL countries.
- Joins multiply rows: before joining, check the right side is unique on the join key (`select key, count(*) ... having count(*) > 1`).
- Validity / price / SCD tables: use a half-open range `valid_from <= d AND d < next_from`. Compute `next_from` with `lead(valid_from) over (partition by key order by valid_from)` instead of trusting a stored `valid_to` (it can be NULL or not closed). `BETWEEN` is inclusive on both ends: a change day matches twice.
- Timestamps: know the zone of the stored value. Convert per row to the local zone of the entity (`(ts AT TIME ZONE 'UTC') AT TIME ZONE tz` / timezone(), or Python `zoneinfo`), never a fixed hour offset: DST changes it twice a year. A LOCAL day is not a UTC day: with data stamped or partitioned by UTC date, a local day (e.g. Europe/Brussels) spans two UTC dates - read the neighbouring partitions too (day-1 and day+1), convert to local time, then filter on the local date. Same for month/week boundaries and DST days (23 or 25 hours).
- Time zone code that is right: DuckDB naive UTC column -> `timezone('Europe/Brussels', timezone('UTC', ts))` (= `(ts AT TIME ZONE 'UTC') AT TIME ZONE z`) then `::DATE`; a single `AT TIME ZONE` on a naive column is the classic bug; `timestamptz::DATE` uses the session zone, not the shop's. pandas: `pd.to_datetime(s, utc=True).dt.tz_convert(z).dt.date` (tz_localize only labels naive values); one zone per Series, so group by zone for per-row zones. Polars: `pl.col('ts').dt.replace_time_zone('UTC').dt.convert_time_zone(z).dt.date()`. Days with no events: generate the calendar if all days must appear.
- Dedup to "latest per key": `qualify row_number() over (partition by key order by updated desc, tiebreak) = 1`.
- Incremental loads: the watermark must be a property of the load (ingested_at / batch), not of the business row (updated_at), or late rows are skipped.
- Revenue/net amounts: aggregate each fact table to the target grain BEFORE joining (orders x refunds x payments fan out and double count). Net = gross - refunds - discounts per the docs; cancelled/test rows excluded only if the docs say so; currency converted at the rate of the transaction date.
- Revenue checklist: grep docs/README/yml for the metric definition first (`grep -rniE 'net revenue|refund|recogni' /app --include=*.md --include=*.yml`). Check status values with SELECT DISTINCT (cancelled/test/internal). LEFT JOIN so orders without refunds/rates stay; a refund belongs to the period the docs say (order date vs refund date). Raw/CDC tables: keep the latest row per key BEFORE aggregating. As-of joins (fx, price): exactly one match per row - check unmatched rows with an anti-join; weekend/holiday gaps need the last rate on or before the day.
- Rounding money: round once at the end; compare to the cent.

Verify: compute the expected number a second, independent way (e.g. a plain Python/SQL count on the raw rows) and compare. Check row counts before/after each join. Build tiny edge-case rows (NULL key, boundary day, duplicate) in a temp table or a copy of the db and check them.
