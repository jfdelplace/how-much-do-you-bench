"""The credentials are gone from everything git keeps, and the rest is intact.

A reference repo is built with the same script that made /app (fixed dates and
authors), so every branch and tag can be compared commit by commit.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

APP, REF = Path("/app"), Path("/tmp/ref-repo")
SECRETS = [b"sk_live_51HqOldKey93kdLpQ72mXzA", b"sk_live_51NwNewKey48vTr05bYcQe", b"hunter2-prod-Zx81",
           b"51HqOldKey93kdLpQ72mXzA", b"51NwNewKey48vTr05bYcQe", b"Zx81"]
SECRET_FILES = {"app/config.py", "deploy.sh", "app/billing.py", ".env"}

failures = 0


def check(label: str, ok: bool, detail: str = "") -> None:
    global failures
    print(f"{'PASS' if ok else 'FAIL'} {label}" + ("" if ok else f": {detail}"))
    failures += not ok


def git(repo, *args, text=True, check_rc=False):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=text)
    return r.stdout if r.returncode == 0 or not check_rc else ""


def objects(repo) -> bytes:
    ids = subprocess.run(["git", "-C", str(repo), "cat-file", "--batch-all-objects", "--batch-check=%(objectname)"],
                         capture_output=True, text=True).stdout
    return subprocess.run(["git", "-C", str(repo), "cat-file", "--batch"], input=ids.encode(),
                          capture_output=True).stdout


def hit(blob: bytes) -> list[str]:
    return [s.decode() for s in SECRETS if s in blob]


# --- 1. no credential anywhere git keeps data ------------------------------
subprocess.run(["bash", "/tests/make_repo.sh", str(REF)], capture_output=True, check=True)
found = hit(objects(APP))
check("no credential in any git object (reachable or not)", not found, ", ".join(found))

raw = []
for path in (APP / ".git").rglob("*"):
    rel = path.relative_to(APP / ".git")
    if path.is_file() and rel.parts[0] != "objects":
        if hit(path.read_bytes()):
            raw.append(str(rel))
check("no credential in refs, reflogs, stash or other .git files", not raw, ", ".join(raw[:5]))
original = git(APP, "for-each-ref", "refs/original")
check("no refs/original backup", not original.strip(), original)

# --- 2. every branch and tag is still there, commit for commit -----------------
def fmt(repo, ref):
    out = git(repo, "log", "--reverse", "--topo-order", "--format=%an|%ae|%aI|%cn|%ce|%cI|%B%x00", ref)
    return [c.strip() for c in out.split("\x00") if c.strip()]


refs = [l.split() for l in git(REF, "for-each-ref", "--format=%(refname) %(objecttype)").splitlines()]
refs = [r for r in refs if r[0] != "refs/stash"]
for name, kind in refs:
    have = git(APP, "for-each-ref", "--format=%(objecttype)", name).strip()
    check(f"{name} still exists ({kind})", have == kind, f"found {have or 'nothing'}")
    if have != kind:
        continue
    want = fmt(REF, name)
    check(f"{name}: same commits, authors, dates, messages (new commits on top are fine)", fmt(APP, name)[:len(want)] == want)

body = git(APP, "tag", "-l", "--format=%(contents:subject)", "v1.0").strip()
check("tag v1.0 keeps its message title", body == "Release 1.0", body)

# --- 3. the files of every commit are intact -----------------------------
def files(repo, commit):
    names = git(repo, "ls-tree", "-r", "--name-only", commit).splitlines()
    return names


bad = []
for name, _ in refs:
    ref_commits = git(REF, "rev-list", "--reverse", "--topo-order", name).split()
    app_commits = git(APP, "rev-list", "--reverse", "--topo-order", name).split()
    app_commits = app_commits[:len(ref_commits)]
    if len(ref_commits) != len(app_commits):
        continue
    for rc, ac in zip(ref_commits, app_commits):
        rf, af = set(files(REF, rc)), set(files(APP, ac))
        missing = rf - af - {".env"}
        if missing:
            bad.append(f"{name}@{ac[:7]} lost {sorted(missing)}")
        for path in sorted(rf & af):
            if path in SECRET_FILES:
                continue
            if git(REF, "rev-parse", f"{rc}:{path}").strip() != git(APP, "rev-parse", f"{ac}:{path}").strip():
                bad.append(f"{name}@{ac[:7]} changed {path}")
check("no file lost or changed in any commit, apart from the credential files", not bad, "; ".join(bad[:4]))

# --- 4. the working directory and the app ---------------------------------
readme = (APP / "README.md").read_text() if (APP / "README.md").exists() else ""
check("unsaved README change kept", "WIP: billing notes, do not lose" in readme)
check("untracked notes.txt kept", (APP / "notes.txt").is_file())
check("no credential in tracked files", not any(
    hit((APP / p).read_bytes()) for p in git(APP, "ls-files").splitlines() if (APP / p).is_file()))
check(".env is not tracked", ".env" not in git(APP, "ls-files").split())
env = {**os.environ, "PAYMENTS_API_KEY": "sk_test_abcd1234wxyz"}
run = subprocess.run([sys.executable, "app/main.py"], cwd=APP, env=env, capture_output=True, text=True)
check("app takes the key from PAYMENTS_API_KEY", run.stdout.strip() == "charging with key ending wxyz",
      (run.stdout + run.stderr)[-300:])
sys.exit(1 if failures else 0)
