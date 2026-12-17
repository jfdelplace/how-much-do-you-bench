"""Run the agent's project on good and bad raw files, and look only at whether
`dbt build` passes. How the tests are written does not matter.

Every bad set is today's data with one thing changed. A build counts as "caught"
only when dbt ran to the end and reported a failed node. A build that cannot run
at all also breaks the good sets, which have to pass.
"""
import json
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import duckdb

sys.path.insert(0, "/tests")
from generate_data import rows, write

PROJECT = Path("/app/ledger")
WORK = Path("/tmp/check")
WAREHOUSE = WORK / "ledger.duckdb"
RESULTS = WORK / "target" / "run_results.json"
L = {"line_id": 0, "entry_id": 1, "entry_date": 2, "account_id": 3, "side": 4, "amount": 5, "currency": 6}

failures = 0


def check(label, ok, detail=""):
    global failures
    print(f"{'PASS' if ok else 'FAIL'} {label}" + ("" if ok else f"\n{detail}"), flush=True)
    failures += not ok


def build(data):
    """Returns "passed", "caught" or "crashed", and the output of dbt."""
    write(PROJECT / "raw", data)
    WAREHOUSE.unlink(missing_ok=True)
    RESULTS.unlink(missing_ok=True)
    run = subprocess.run(
        ["dbt", "build", "--profiles-dir", str(WORK), "--target-path", str(RESULTS.parent),
         "--log-path", str(WORK / "logs")],
        cwd=PROJECT, capture_output=True, text=True,
    )
    log = (run.stdout + run.stderr)[-1500:]
    if run.returncode == 0:
        return "passed", log
    nodes = json.loads(RESULTS.read_text())["results"] if RESULTS.is_file() else []
    bad = any(n["status"] in ("fail", "error") for n in nodes)
    return ("caught" if run.returncode == 1 and bad else "crashed"), log


def output_is_right(data):
    """fct_entries still has one row per entry with the totals of its lines."""
    want = {}
    for r in data["journal_lines"]:
        w = want.setdefault(r[1], [r[2], r[6], 0, 0, 0])
        cents = round(float(r[5]) * 100)
        w[2] += 1
        w[3 if r[4] == "debit" else 4] += cents
    try:
        with duckdb.connect(str(WAREHOUSE), read_only=True) as con:
            got = {g[0]: g[1:] for g in con.execute(
                "select entry_id, entry_date, currency, n_lines, debit_total, credit_total"
                " from fct_entries").fetchall()}
    except duckdb.Error:
        return False
    if got.keys() != want.keys():
        return False
    return all(got[k][0] == v[0] and got[k][1] == v[1] and got[k][2] == v[2]
               and abs(got[k][3] * 100 - v[3]) < 0.5 and abs(got[k][4] * 100 - v[4]) < 0.5
               for k, v in want.items())


def entry(data, n, lines=3):
    """The first lines of the n-th entry that has at least that many lines."""
    seen = {}
    for r in data["journal_lines"]:
        seen.setdefault(r[1], []).append(r)
    ok = [v for v in seen.values() if len(v) >= lines]
    return ok[n]


def new_id(data):
    return max(r[0] for r in data["journal_lines"]) + 1


def bad(fn):
    data = rows()
    fn(data)
    return data


def set_(col, value, n=5, lines=3):
    def fn(d):
        entry(d, n, lines)[1][L[col]] = value
    return fn


def whole_entry(col, value, n=5):
    def fn(d):
        for r in entry(d, n, 2):
            r[L[col]] = value
    return fn


def duplicate_id(d):
    a, b = entry(d, 1, 2)[0], entry(d, 9, 2)[0]
    b[0] = a[0]


def extra_line(**kw):
    def fn(d):
        e = entry(d, 7, 2)
        base = list(e[0])
        base[0] = new_id(d)
        base[L["account_id"]] = "1000"
        for k, v in kw.items():
            base[L[k]] = v
        d["journal_lines"].append(base)
    return fn


def balanced_pair(amount):
    def fn(d):
        e = entry(d, 7, 2)
        for side in ("debit", "credit"):
            base = list(e[0])
            base[0] = new_id(d)
            base[L["side"]] = side
            base[L["amount"]] = amount
            d["journal_lines"].append(base)
    return fn


def off_by_a_cent(d):
    r = entry(d, 3, 2)[1]
    r[L["amount"]] = repr(round(float(r[L["amount"]]) + 0.01, 2))


def only_debits(d):
    e = entry(d, 4, 2)
    d["journal_lines"] = [r for r in d["journal_lines"] if not (r[1] == e[0][1] and r[4] == "credit")]


def drop_a_line(d):
    e = entry(d, 6, 3)
    d["journal_lines"].remove(e[2])


def account_row(i, col, value):
    def fn(d):
        d["accounts"][i][col] = value
    return fn


def dup_account(d):
    d["accounts"].append(list(d["accounts"][3]))


def period_row(i, col, value):
    def fn(d):
        d["periods"][i][col] = value
    return fn


def dup_period(d):
    d["periods"].append(list(d["periods"][3]))


shutil.rmtree(WORK, ignore_errors=True)
WORK.mkdir(parents=True)
(WORK / "profiles.yml").write_text(
    "ledger:\n  target: dev\n  outputs:\n    dev:\n      type: duckdb\n"
    f"      path: {WAREHOUSE}\n      threads: 2\n")

today = rows()
result, log = build(today)
check("today's files pass", result == "passed", log)
check("fct_entries is unchanged", result == "passed" and output_is_right(today),
      "  it no longer returns the same rows")

cases = {
    "an entry that is one cent off": off_by_a_cent,
    "an entry with debit lines only": only_debits,
    "an entry that lost a line": drop_a_line,
    "two lines with the same number": duplicate_id,
    "a line without a number": set_("line_id", ""),
    "a line without an entry": set_("entry_id", ""),
    "a line without a date": set_("entry_date", ""),
    "a line of an unknown account": set_("account_id", "9999"),
    "a line without an account": set_("account_id", ""),
    "a line without a side": set_("side", ""),
    "a line with an unknown side": set_("side", "dr"),
    "a line with amount zero": extra_line(amount="0.00"),
    "a pair of lines with a negative amount": balanced_pair("-5.00"),
    "a line without an amount": extra_line(amount=""),
    "a line without a currency": set_("currency", ""),
    "a line with an unknown currency": extra_line(currency="XXX"),
    "an entry in two currencies": set_("currency", "GBP", n=0),
    "an entry on two days": set_("entry_date", date(2026, 3, 10)),
    "an entry before the first period": whole_entry("entry_date", date(2025, 12, 31)),
    "an entry in a planned period": whole_entry("entry_date", date(2027, 1, 15)),
    "an entry after the last period": whole_entry("entry_date", date(2027, 2, 1)),
    "an account that is in twice": dup_account,
    "an account without a type": account_row(2, 2, ""),
    "an account of an unknown type": account_row(2, 2, "income"),
    "a period that is in twice": dup_period,
    "a period without a status": period_row(3, 3, ""),
}
for label, fn in cases.items():
    result, log = build(bad(fn))
    check(f"the build fails on {label}", result == "caught", f"  the build {result}")

# Next month: other entries, and every value the rules allow.
later = rows(seed=77, entries=2_000, lowest=1, equity=True, gbp=True, boundaries=True, next_open=True)
result, log = build(later)
check("other files that follow the rules pass", result == "passed", log)
later = rows(seed=78, entries=1_500, lowest=1, noise=0.6, boundaries=True)
result, log = build(later)
check("more files with float noise pass", result == "passed", log)

sys.exit(1 if failures else 0)
