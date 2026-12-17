---
name: shell-scripts
description: Use when writing or fixing bash scripts, cron jobs, find/xargs pipelines, file rotation or cleanup.
---
- `find -mtime 7` means exactly 7 days; older than 7 days is `-mtime +7` (+N = more than N whole days). Same for `-mmin`.
- Never loop over `$(find ...)` or `$(ls)`: names with spaces split. Use `find ... -print0 | while IFS= read -r -d '' f; do ...; done` or `find ... -exec cmd {} +`.
- Quote every expansion: "$f", "${dir}/x". Use `set -euo pipefail`.
- Limit `find` scope: `-maxdepth 1`, `-type f`, `-name '*.log'` so it does not touch subdirectories or other files.
- Compress without losing: `gzip -c "$f" > "$dest.tmp" && mv "$dest.tmp" "$dest" && rm "$f"`; don't overwrite an existing archive silently.
- Script must be idempotent: a second run must succeed and change nothing.
- Test: seed a scratch copy with files of edge-case names (spaces, dots) and ages (`touch -d '8 days ago' f`), run twice, list the result (`find dir -printf '%p %TY-%Tm-%Td\n'`) and compare with the policy line by line.
