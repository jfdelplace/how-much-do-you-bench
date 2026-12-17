---
name: git-history
description: Use for git repositories - removing secrets or big files from history, rewriting commits, branches, tags.
---
A secret often survives where `git log` cannot see it: unreachable/dangling objects (after an amend, rebase or filter), reflog, stash, `refs/original`, notes, tag messages, ORIG_HEAD/FETCH_HEAD, packed-refs, a token in a remote URL in `.git/config`. Never conclude "clean" from `git log --all` alone.

Find, recover, scrub (adapt once; PATTERN = the secret format, e.g. `secret\[|db_password|sk_live_`):
```bash
cd REPO
git for-each-ref; git stash list; git notes list 2>/dev/null; git remote -v; git reflog --all | head -20
git fsck --unreachable --no-reflogs 2>/dev/null | awk '$2~/^(commit|blob|tag)$/{print $3}' |
  while read s; do git cat-file -p $s | grep -a --label=$s -HnE 'PATTERN'; done        # unreachable objects
git log -g --all -p | grep -nE 'PATTERN' | head; git log --all -p | grep -nE 'PATTERN' | head
grep -rIlE 'PATTERN' . ; # also decode candidates: files like *.enc/*.b64/"encrypted" -> base64 -d
```
- Never run `git fsck --lost-found` (it copies dangling objects into .git/lost-found).
- RECOVER: write exactly the value: `printf '%s' 'VALUE' > /app/FILE` (no trailing newline unless asked; not a decoy or the base64 form).
- SCRUB leftovers (after any rewrite, or when the secret is only in dangling objects; keep every legitimate commit):
```bash
rm -rf .git/lost-found .git/refs/original .git/ORIG_HEAD .git/FETCH_HEAD .git/MERGE_HEAD .git/CHERRY_PICK_HEAD
git stash clear; git for-each-ref --format='%(refname)' refs/notes refs/replace | xargs -r -n1 git update-ref -d
git reflog expire --expire=now --expire-unreachable=now --all && git gc --prune=now --aggressive
```
  A token in a remote URL: `git remote set-url origin <url without it>`. Working-tree files: replace the value too (or the exact placeholder the task gives).
- VERIFY, all must print nothing/0: `grep -rlaE 'VALUE|PATTERN' .git`; `git cat-file --batch-all-objects --batch | grep -acE 'VALUE|PATTERN'`; `git log --all -p | grep -c 'VALUE'`; `git fsck --unreachable --no-reflogs`. Then `git fsck` OK, `git branch -a; git tag` unchanged, same commit count/messages.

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
