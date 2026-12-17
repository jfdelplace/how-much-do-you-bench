"""Daily full extracts of the CRM customer table, one block per load_date."""
import csv
import random
import sys
from datetime import date, timedelta

TIERS = ["bronze", "silver", "gold"]
CITIES = ["Ghent", "Leuven", "Antwerp", "Brussels", "Liege", "Bruges"]


def generate(path, seed=11, start="2026-03-01", days=12):
    rnd = random.Random(seed)
    start_d = date.fromisoformat(start)
    state = {}

    def new_customer(cid):
        return {
            "name": f"Customer {cid:03d}",
            "email": None if rnd.random() < 0.2 else f"c{cid:03d}@example.com",
            "tier": rnd.choice(TIERS),
            "city": rnd.choice(CITIES),
        }

    for cid in range(1, 31):
        state[cid] = new_customer(cid)
    state[1]["tier"] = "silver"
    state[2]["email"] = None
    rows = []
    for d in range(days):
        day = start_d + timedelta(days=d)
        if d == 2:
            state[1]["tier"] = "gold"        # silver -> gold
        if d == 5:
            state[1]["tier"] = "silver"      # ... and back
        if d == 3:
            state[2]["email"] = "c002@example.com"   # NULL -> value
        if d == 6:
            state[2]["email"] = None                 # value -> NULL
        if d == 4:
            state[4]["name"] = "Customer 004 BV"
        if d >= 1 and d <= 8 and d % 2 == 1:
            cid = 31 + (d - 1) // 2
            state[cid] = new_customer(cid)          # new customers keep arriving
        for cid in list(state):
            if cid in (1, 2, 3, 4):
                pass
            elif rnd.random() < 0.07:
                field = rnd.choice(["tier", "city", "email"])
                if field == "tier":
                    state[cid]["tier"] = rnd.choice(TIERS)
                elif field == "city":
                    state[cid]["city"] = rnd.choice(CITIES)
                else:
                    state[cid]["email"] = f"c{cid:03d}.{d}@example.org"
            rec = state[cid]
            rows.append({
                "load_date": day.isoformat(),
                "customer_id": cid,
                "name": rec["name"],
                "email": rec["email"] or "",
                "tier": rec["tier"],
                "city": rec["city"],
                # untracked: changes on every single load
                "last_login_at": f"{day.isoformat()}T{rnd.randint(0, 23):02d}:{rnd.randint(0, 59):02d}:00",
                "loyalty_points": rnd.randint(0, 5000),
            })
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    out = sys.argv[1]
    kw = {}
    if len(sys.argv) > 2:
        kw = dict(seed=int(sys.argv[2]), start=sys.argv[3], days=int(sys.argv[4]))
    generate(out, **kw)
