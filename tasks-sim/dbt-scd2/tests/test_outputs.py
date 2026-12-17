"""Verifies dim_customer (SCD2) against versions derived from the raw feed.

Checks the feed the agent saw, a rerun of the last day, and a different feed
(other seed, other dates) replayed from scratch in the same place.
"""
import csv
import filecmp
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import duckdb
import pytest

sys.path.insert(0, "/tests")
from generate_data import generate  # noqa: E402

CSV = Path("/app/data/customers_daily.csv")
WAREHOUSE = "/app/warehouse.duckdb"
TRACKED = ("name", "email", "tier", "city")


def expected_versions(path):
    by_cust, days = {}, set()
    with open(path) as f:
        for r in csv.DictReader(f):
            days.add(r["load_date"])
            by_cust.setdefault(int(r["customer_id"]), []).append(r)
    out = set()
    for cid, rows in by_cust.items():
        rows.sort(key=lambda r: r["load_date"])
        versions = []
        for r in rows:
            key = tuple(r[c] or None for c in TRACKED)
            if not versions or versions[-1][0] != key:
                versions.append((key, r["load_date"]))
        for i, (key, frm) in enumerate(versions):
            to = versions[i + 1][1] if i + 1 < len(versions) else None
            out.add((cid, *key, date.fromisoformat(frm), date.fromisoformat(to) if to else None, to is None))
    return out, sorted(days)


def actual():
    con = duckdb.connect(WAREHOUSE, read_only=True)
    try:
        rows = con.execute(
            "select customer_id, name, email, tier, city, cast(valid_from as date), "
            "cast(valid_to as date), is_current from dim_customer"
        ).fetchall()
    finally:
        con.close()
    return rows


def check(path):
    exp, _ = expected_versions(path)
    rows = actual()
    got = set(rows)
    assert len(rows) == len(got), "duplicate rows in dim_customer"
    missing, extra = exp - got, got - exp
    assert not missing and not extra, (
        f"{len(missing)} expected versions missing, {len(extra)} unexpected rows; "
        f"missing e.g. {sorted(missing, key=str)[:3]}, extra e.g. {sorted(extra, key=str)[:3]}"
    )
    # explicit structural invariants, for clearer failures
    con = duckdb.connect()
    con.execute("create table d (customer_id int, name varchar, email varchar, tier varchar, city varchar, vf date, vt date, cur bool)")
    con.executemany("insert into d values (?,?,?,?,?,?,?,?)", rows)
    assert con.execute("select count(*) from (select customer_id from d where cur group by 1 having count(*) <> 1)").fetchone()[0] == 0
    assert con.execute("select count(distinct customer_id) from d").fetchone()[0] == con.execute("select count(*) from d where cur").fetchone()[0]


def run(cmd, env=None):
    import os
    e = dict(os.environ)
    e.update(env or {})
    return subprocess.run(cmd, capture_output=True, text=True, env=e, cwd="/app")


def test_raw_feed_untouched(tmp_path):
    generate(tmp_path / "ref.csv")
    assert filecmp.cmp(tmp_path / "ref.csv", CSV, shallow=False), "customers_daily.csv was modified"


def test_replay_matches_history():
    check(CSV)


def test_untracked_columns_do_not_version():
    """Customer 3 never changes a tracked attribute -> exactly one version."""
    con = duckdb.connect(WAREHOUSE, read_only=True)
    n = con.execute("select count(*) from dim_customer where customer_id = 3").fetchone()[0]
    assert n == 1


def test_reversion_and_null_handling():
    con = duckdb.connect(WAREHOUSE, read_only=True)
    assert con.execute("select count(*) from dim_customer where customer_id = 1").fetchone()[0] == 3
    assert con.execute("select count(*) from dim_customer where customer_id = 2").fetchone()[0] == 3


def test_rerun_same_day_adds_nothing():
    _, days = expected_versions(CSV)
    before = sorted(actual(), key=str)
    for _ in range(2):
        r = run(["/app/run_day.sh", days[-1]])
        assert r.returncode == 0, r.stdout + r.stderr
    assert sorted(actual(), key=str) == before
    check(CSV)


def test_other_feed_from_scratch(tmp_path):
    alt = tmp_path / "alt.csv"
    generate(alt, seed=7, start="2026-05-10", days=9)
    backup = tmp_path / "orig.csv"
    shutil.copy(CSV, backup)
    try:
        shutil.copy(alt, CSV)
        r = run(["/app/run_pipeline.sh"])
        assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
        check(alt)
        _, days = expected_versions(alt)
        r = run(["/app/run_day.sh", days[-1]])
        assert r.returncode == 0
        check(alt)
    finally:
        shutil.copy(backup, CSV)
