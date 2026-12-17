---
name: git-history
description: Use for git repositories - removing secrets or big files from history, rewriting commits, branches, tags.
---
A secret often survives where `git log` cannot see it: unreachable/dangling objects (after an amend, rebase or filter), reflog, stash, `refs/original`, notes, tag messages, ORIG_HEAD/FETCH_HEAD, packed-refs, a token in a remote URL in `.git/config`. Never conclude "clean" from `git log --all` alone.

Find it everywhere (one call):
```bash
cd REPO; git status --short; git branch -a; git tag -n; git stash list; git remote -v; git for-each-ref
git fsck --unreachable --no-reflogs 2>/dev/null | head          # dangling commits/blobs
git cat-file --batch-all-objects --batch | grep -a -n -iE 'key|secret|token|passw|sk_|AKIA' | head -20
git log -g --all -p 2>/dev/null | grep -nE 'PATTERN' | head                  # reflog history
```
- To RECOVER a lost secret: `git show <dangling-sha>` (commit) or `git cat-file -p <sha>` (blob) from the fsck list, or the grep above; write exactly the value to the requested file.
- If the secret is ONLY in unreachable objects (history already rewritten), scrubbing = drop those objects, keeping every reachable commit as is: delete refs/original, `git stash clear` if it holds it, `rm -f .git/ORIG_HEAD .git/FETCH_HEAD`, `git reflog expire --expire=now --expire-unreachable=now --all && git gc --prune=now --aggressive`, then `git fsck --unreachable` must list nothing holding it.

Removing a secret from reachable history. Work in few, big steps; adapt this script once rather than probing:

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
