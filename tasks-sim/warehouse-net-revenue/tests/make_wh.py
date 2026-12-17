"""Build the warehouse. Same seed, same rows."""
import sys
from datetime import date, timedelta
from random import Random

import duckdb


def make_warehouse(path, seed=11, orders=6_000, start=date(2025, 1, 1), days=365, extra=False):
    """Writes the database and returns the tables as lists, for counting by hand."""
    rng = Random(seed)
    channels = ["web", "app", "marketplace"] + (["partner"] if extra else [])
    currencies = ["EUR"] * 7 + ["USD"] * 2 + ["GBP"] + (["SEK"] * 3 if extra else [])
    base_rate = {"USD": 0.92, "GBP": 1.17, "SEK": 0.088}
    customers = [[c, rng.choice(["BE", "NL", "FR", "DE", "US", "UK"]), rng.random() < 0.03]
                 for c in range(1, 401)]
    # one rate per weekday and currency, none for euro and none at weekends
    rates, last = [], dict(base_rate)
    for i in range(-10, days + 5):
        day = start + timedelta(days=i)
        for cur in sorted(last):
            last[cur] = round(last[cur] * (1 + rng.uniform(-0.01, 0.01)), 6)
            if day.weekday() < 5:
                rates.append([day, cur, last[cur]])
    order_rows, lines, refunds = [], [], []
    line_id = refund_id = 0
    for o in range(1, orders + 1):
        day = start + timedelta(days=rng.randrange(days))
        status = rng.choices(["placed", "shipped", "delivered", "cancelled"], [1, 3, 8, 1])[0]
        cur = rng.choice(currencies)
        order_rows.append([o, rng.choice(customers)[0], rng.choice(channels), day, status, cur])
        gross = 0
        for _ in range(rng.choice([1, 1, 2, 3, 4])):
            line_id += 1
            qty = rng.randrange(1, 6)
            price = rng.randrange(500, 20_000) / 100
            disc = None if rng.random() < 0.55 else rng.choice([0.05, 0.1, 0.15, 0.2, 0.25])
            lines.append([line_id, o, f"SKU-{rng.randrange(1, 80):03d}", qty, price, disc])
            gross += qty * price * (1 - (disc or 0))
        if rng.random() < 0.15:
            left = int(gross * 100)
            for _ in range(rng.choice([1, 1, 2, 3])):
                if left < 2:
                    break
                cents = rng.randrange(1, left + 1) if rng.random() < 0.8 else left
                left -= cents
                refund_id += 1
                refunds.append([refund_id, o, cents / 100, day + timedelta(days=rng.randrange(1, 60))])
    tables = {"customers": customers, "orders": order_rows, "order_lines": lines,
              "refunds": refunds, "fx_rates": rates}
    con = duckdb.connect(path)
    con.execute("create table dim_customers (customer_id integer, country varchar, is_internal boolean)")
    con.execute("create table orders (order_id integer, customer_id integer, channel varchar,"
                " order_date date, status varchar, currency varchar)")
    con.execute("create table order_lines (line_id integer, order_id integer, sku varchar,"
                " quantity integer, unit_price decimal(10, 2), discount double)")
    con.execute("create table refunds (refund_id integer, order_id integer, amount decimal(12, 2),"
                " refunded_on date)")
    con.execute("create table fx_rates (rate_date date, currency varchar, eur_per_unit double)")
    for name, table in (("dim_customers", customers), ("orders", order_rows), ("order_lines", lines),
                        ("refunds", refunds), ("fx_rates", rates)):
        con.executemany(f"insert into {name} values ({', '.join('?' * len(table[0]))})", table)
    con.close()
    return tables


if __name__ == "__main__":
    make_warehouse(sys.argv[1])
