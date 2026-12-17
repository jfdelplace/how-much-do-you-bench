"""Run report.sql on two new warehouses and compare with net revenue counted here.

The first has the rows the task ships, the second has other data, one more
channel and one more currency. Both are made from a seed, so nothing in /app is
trusted except report.sql.
"""
import sys
import tempfile
from bisect import bisect_right
from collections import defaultdict
from datetime import date
from pathlib import Path

import duckdb

sys.path.insert(0, "/tests")
from make_wh import make_warehouse  # noqa: E402

failures = 0


def check(label, ok, detail=""):
    global failures
    print(f"{'PASS' if ok else 'FAIL'} {label}" + ("" if ok else f": {detail}"))
    failures += not ok


def count_by_hand(t):
    """(month, channel) -> [orders, net revenue in euro], one order at a time."""
    internal = {c[0] for c in t["customers"] if c[2]}
    rate_days = defaultdict(list)
    for day, cur, rate in sorted(t["fx_rates"]):
        rate_days[cur].append((day, rate))
    gross = defaultdict(float)
    for _, order, _, qty, price, disc in t["order_lines"]:
        gross[order] += float(qty) * price * (1 - (disc or 0))
    refunded = defaultdict(float)
    for _, order, amount, _ in t["refunds"]:
        refunded[order] += amount
    out = defaultdict(lambda: [0, 0.0])
    stats = defaultdict(int)
    for order, customer, channel, day, status, cur in t["orders"]:
        if status == "cancelled" or customer in internal:
            continue
        if cur == "EUR":
            rate = 1.0
        else:
            days = [d for d, _ in rate_days[cur]]
            rate = rate_days[cur][bisect_right(days, day) - 1][1]
            stats["converted"] += 1
            stats["weekend"] += day.weekday() >= 5
        cell = out[(day.strftime("%Y-%m"), channel)]
        cell[0] += 1
        cell[1] += (gross[order] - refunded[order]) * rate
    assert stats["weekend"] > 50, "too few orders at a weekend"
    return dict(out)


def check_report(label, path, tables):
    want = count_by_hand(tables)
    con = duckdb.connect(path, read_only=True)
    try:
        con.execute(Path("/app/report.sql").read_text())
        names = [c[0] for c in con.description]
        rows = con.fetchall()
    except Exception as exc:
        check(f"{label}: report.sql runs", False, str(exc)[:400])
        return
    finally:
        con.close()
    check(f"{label}: columns", names == ["month", "channel", "orders", "net_revenue"], f"got {names}")
    if names != ["month", "channel", "orders", "net_revenue"]:
        return
    keys = [(str(r[0]), r[1]) for r in rows]
    check(f"{label}: one row per month and channel, sorted", keys == sorted(want),
          f"got {len(keys)} rows, expected {len(want)}")
    got = {(str(r[0]), r[1]): r for r in rows}
    if got.keys() != want.keys():
        missing, extra = sorted(want.keys() - got.keys())[:3], sorted(got.keys() - want.keys())[:3]
        check(f"{label}: same months and channels", False, f"missing {missing}, unexpected {extra}")
        return
    wrong = [k for k in sorted(want) if got[k][2] != want[k][0]]
    check(f"{label}: orders per month and channel", not wrong,
          f"wrong in {len(wrong)} of {len(want)}" + (f", first {wrong[0]}: {got[wrong[0]][2]} vs {want[wrong[0]][0]}" if wrong else ""))
    wrong = [k for k in sorted(want) if got[k][3] is None or abs(float(got[k][3]) - want[k][1]) > 0.011]
    check(f"{label}: net revenue per month and channel", not wrong,
          f"wrong in {len(wrong)} of {len(want)}" + (f", first {wrong[0]}: {got[wrong[0]][3]} vs {want[wrong[0]][1]:.2f}" if wrong else ""))
    total = sum(float(r[3] or 0) for r in rows)
    check(f"{label}: total", abs(total - sum(w[1] for w in want.values())) < 0.5,
          f"{total:.2f} vs {sum(w[1] for w in want.values()):.2f}")


with tempfile.TemporaryDirectory() as folder:
    p1 = f"{folder}/one.duckdb"
    check_report("this region", p1, make_warehouse(p1, seed=11))
    p2 = f"{folder}/two.duckdb"
    check_report("other region", p2, make_warehouse(p2, seed=12, orders=3_500, start=date(2025, 4, 1),
                                                    days=300, extra=True))
sys.exit(1 if failures else 0)
