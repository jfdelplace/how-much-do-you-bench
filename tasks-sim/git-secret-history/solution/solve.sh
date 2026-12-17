#!/bin/bash
# Rewrite every ref, scrub the tag message, then expire everything that still
# points at the old commits and prune.
set -euo pipefail
cd /app
export FILTER_BRANCH_SQUELCH_WARNING=1

# set the unsaved work aside, drop the stash (it holds the key)
cp README.md /tmp/README.wip
git checkout -- README.md
git stash clear

git filter-branch -f \
  --tree-filter 'rm -f .env
for f in app/config.py deploy.sh app/billing.py; do
  [ -f "$f" ] && sed "s/sk_live_[A-Za-z0-9]*/REDACTED/g" "$f" > "$f.tmp" && mv "$f.tmp" "$f"
done; true' \
  --tag-name-filter cat -- --all

# annotated tag keeps the key in its message
git tag -f -a -m "Release 1.0" v1.0 "v1.0^{commit}"

rm -rf .git/refs/original
git reflog expire --expire=now --all
git gc -q --prune=now --aggressive

cp /tmp/README.wip README.md
cat > app/config.py <<'PY'
import os

PAYMENTS_API_KEY = os.environ["PAYMENTS_API_KEY"]
PY
git add app/config.py
git commit -q -m "Read the payments key from the environment"
