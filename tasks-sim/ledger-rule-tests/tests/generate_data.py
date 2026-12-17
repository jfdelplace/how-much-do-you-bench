"""Generate the raw files of the ledger. Same seed, same bytes, every build."""
import csv
import sys
from datetime import date, timedelta
from pathlib import Path
from random import Random

ACCOUNTS = [
    ("1000", "Bank", "asset"), ("1100", "Receivables", "asset"),
    ("1200", "Inventory", "asset"), ("1500", "Equipment", "asset"),
    ("2000", "Payables", "liability"), ("2100", "VAT payable", "liability"),
    ("2200", "Loans", "liability"), ("3000", "Share capital", "equity"),
    ("3100", "Retained earnings", "equity"), ("4000", "Product sales", "revenue"),
    ("4100", "Service sales", "revenue"), ("5000", "Cost of goods", "expense"),
    ("5100", "Salaries", "expense"), ("5200", "Rent", "expense"),
    ("5300", "Software", "expense"),
]
DEBIT = ["1000", "1100", "1200", "1500", "5000", "5100", "5200", "5300"]
CREDIT = ["1000", "2000", "2200", "4000", "4100"]
HEADER = {
    "accounts": ["account_id", "name", "type"],
    "periods": ["period_id", "start_date", "end_date", "status"],
    "journal_lines": ["line_id", "entry_id", "entry_date", "account_id", "side", "amount", "currency"],
}


def month_end(y, m):
    return (date(y + (m == 12), m % 12 + 1, 1)) - timedelta(days=1)


def periods(next_open=False):
    out = []
    for m in range(1, 13):
        status = "closed" if m < 12 else "open"
        out.append([f"2026-{m:02d}", date(2026, m, 1), month_end(2026, m), status])
    out.append(["2027-01", date(2027, 1, 1), date(2027, 1, 31), "open" if next_open else "planned"])
    if next_open:
        out[11][3] = "closed"
    return out


def amount(cents, rng, noise):
    """The way the export writes it: a float, now and then with noise from the arithmetic."""
    value = cents / 100
    if rng.random() < noise:
        value += rng.choice([1e-13, -1e-13, 2e-14])
    return repr(value)


def rows(seed=2406, entries=2_400, lowest=100, noise=0.2, equity=False, gbp=False,
         boundaries=False, next_open=False):
    rng = Random(seed)
    accounts = [list(a) for a in ACCOUNTS if equity or a[2] != "equity"]
    debit = DEBIT + (["3100"] if equity else [])
    credit = CREDIT + (["3000"] if equity else [])
    days = [date(2026, 1, 1) + timedelta(days=i) for i in range(351)]
    plain = [d for d in days if 1 < d.day < 28]
    edge = [d for d in days if d.day == 1 or d == month_end(d.year, d.month)]
    currencies = ["EUR"] * 9 + ["USD"] + (["GBP"] * 2 if gbp else [])
    lines, line_id = [], 0
    for e in range(entries):
        day = rng.choice(edge) if boundaries and e % 7 == 0 else rng.choice(plain)
        if boundaries and e == 1:
            day = date(2027, 1, 31) if next_open else date(2026, 12, 16)
        if boundaries and e == 2:
            day = date(2026, 12, 31) if next_open else date(2026, 12, 1)
        cur = rng.choice(currencies)
        total = rng.randrange(lowest, 500_000)
        kind = rng.choice(["simple", "simple", "vat", "split"])
        d, c = rng.choice(debit), rng.choice(credit)
        if kind == "simple":
            parts = [("debit", d, total), ("credit", c, total)]
        elif kind == "vat":
            net = total - total * 21 // 121
            parts = [("debit", "1100", total), ("credit", "4000", net), ("credit", "2100", total - net)]
        else:
            a = rng.randrange(lowest, max(lowest + 1, total - lowest))
            b = rng.randrange(lowest, max(lowest + 1, total - a)) if total - a > lowest else 0
            rest = total - a - b
            credits = [x for x in (a, b, rest) if x > 0]
            parts = [("debit", d, total)] + [("credit", rng.choice(credit), x) for x in credits]
        for side, acc, cents in parts:
            line_id += 1
            lines.append([line_id, 1000 + e, day, acc, side, amount(cents, rng, noise), cur])
    if boundaries:
        # the edge values the rules allow, one balanced entry each
        extra = [
            ("0.01", "0.01", "EUR"), ("0.1", "0.1", "EUR"), ("12.5", "12.50", "USD"),
            ("1000000.00", "1000000", "EUR"),
        ]
        for k, (dr, cr, cur) in enumerate(extra):
            for side, acc, val in (("debit", "1000", dr), ("credit", "4100", cr)):
                line_id += 1
                lines.append([line_id, 900_000 + k, date(2026, 6, 15), acc, side, val, cur])
        # 0.1 + 0.2 = 0.3 in words, not in floats
        for side, acc, val in (("debit", "1000", "0.1"), ("debit", "1100", "0.2"), ("credit", "4000", "0.3")):
            line_id += 1
            lines.append([line_id, 900_100, date(2026, 7, 10), acc, side, val, "EUR"])
    return {"accounts": accounts, "periods": periods(next_open), "journal_lines": lines}


def write(folder, data):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, header in HEADER.items():
        with open(folder / f"{name}.csv", "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(header)
            w.writerows([["" if v is None else v for v in r] for r in data[name]])


if __name__ == "__main__":
    write(sys.argv[1], rows())
