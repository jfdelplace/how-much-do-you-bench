---
name: git-history
description: Use for git repositories - removing secrets or big files from history, rewriting commits, branches, tags.
---
Removing a secret from history. Work in few, big steps; adapt this script once rather than probing:

```bash
cd REPO
git status --short; git branch -a; git tag -n; git stash list      # 1 call to see everything
git log --all -p | grep -nE 'SECRET1|SECRET2' | head                # where it is
# Save unsaved work by COPYING it (a stash would keep the secret in history):
mkdir -p /tmp/keep && git status --porcelain | cut -c4- | xargs -r -I{} cp --parents {} /tmp/keep/
git stash clear
cat > /tmp/scrub.sh <<'S'
for f in $(git ls-files); do [ -f "$f" ] && sed -i -e 's/SECRET1/REDACTED/g' -e 's/SECRET2/REDACTED/g' "$f"; done
rm -f .env    # files that must disappear entirely
S
git filter-branch -f --tree-filter 'bash /tmp/scrub.sh' \
  --msg-filter "sed -e 's/SECRET1/REDACTED/g'" --tag-name-filter cat -- --all   # --all: branches, tags, remote-tracking refs
```
- Annotated tag whose MESSAGE holds the secret (`git tag -n99`): recreate it: `git tag -f -a T -m "$(git tag -l --format='%(contents)' T | sed 's/SECRET1/REDACTED/g')" T^{commit}`.
- Clean up: `git for-each-ref --format='%(refname)' refs/original | xargs -r -n1 git update-ref -d; git reflog expire --expire=now --all; git gc --prune=now --aggressive`.
- Restore the saved work: `cp -r /tmp/keep/. .` (then re-apply your code fix, e.g. read the key from an env var, without the literal).
- Verify: `git cat-file --batch-all-objects --batch | grep -cE 'SECRET1|SECRET2'` must print 0; `git branch -a; git tag` unchanged; `git log --all --format='%an %s' | head` same authors/messages; no empty commits dropped (do not use --prune-empty).
- git-filter-repo is usually not installed; filter-branch is. The leaked secret must still be rotated: say so.
