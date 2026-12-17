---
name: safe-data-changes
description: Use for Python/DuckDB/CSV work - migrating a live table, fixing scripts that write exports, reports or files, making jobs idempotent or faster.
---
Live data first:
- Copy the database/files before changing them (`cp db db.bak`). Do experiments on a copy.
- Never run a script that drops/reloads a live table "to test it". Sandbox: `mkdir -p /tmp/sb && cp -r /app/. /tmp/sb/`, rewrite paths only in the copies (`sed -i 's#/app/#/tmp/sb/#g' /tmp/sb/*.py`), run there. Do not `sed -i` the real scripts.
- Migrations: change in place inside one transaction (`ALTER TABLE ... ADD/DROP/RENAME`, `UPDATE`, `ALTER COLUMN TYPE ... USING`). If you must rebuild a table, recreate PRIMARY KEY, NOT NULL, defaults, column order. Compare `DESCRIBE`, row count and a checksum of the kept values before/after.
- Idempotent: guard each step on the current state (does the column exist yet?). Run it twice; the second run must change nothing.
- Update every consumer of the changed shape (loader scripts, DDL, reports). Run each one from scratch on a fresh scratch DB (never the live one) and compare its `DESCRIBE` with the migrated table: same columns, order, types, constraints.

Outputs:
- Derive everything from the arguments/inputs, never from the clock or from today's data (`date.today()`, hardcoded dates, offsets).
- Overwrite, don't append. Write to a temp file in the same directory then `os.replace()` / `mv` (atomic), so a crash midway never leaves a half or duplicated file where readers look. Use a name readers ignore (e.g. `.name.tmp` without the watched extension).
- Handle empty input: missing partition/folder, zero rows -> same header, no crash.
- Keep columns, order, header, formatting byte-identical unless told otherwise; diff old vs new output.

Performance: read only what is needed (the partition/path for the date - for a local-time day also the neighbouring UTC dates -, column pruning, filter pushdown with a `hive_partitioning`/glob filter); time before/after with `time`.

Verify: run the real command for several arguments (an old month, a closed/empty day, twice in a row) and check counts/duplicates against the source.
