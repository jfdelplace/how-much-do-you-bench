import csv
import json
import os
import pathlib
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(os.environ.get("LEDGER_OUT", "/var/lib/ledger"))


def load():
    rates = json.loads((ROOT / "data" / "rates.json").read_text())
    with open(ROOT / "data" / "accounts.csv") as f:
        accounts = list(csv.DictReader(f))
    return rates, accounts


def summary():
    rates, accounts = load()
    cur = os.environ.get("LEDGER_CURRENCY", "EUR")
    total = sum(float(a["balance"]) * rates[a["currency"]][cur] for a in accounts)
    print(f"{len(accounts)} accounts, total {total:.2f} {cur}")
    return 0


def export():
    rates, accounts = load()
    cur = os.environ.get("LEDGER_CURRENCY", "EUR")
    tmpl = (ROOT / "templates" / "invoice.txt").read_text()
    lines = "".join(f"  {a['name']:<10}{float(a['balance']) * rates[a['currency']][cur]:>10.2f}\n"
                    for a in accounts)
    text = tmpl.replace("{{currency}}", cur).replace("{{lines}}", lines)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "invoice.txt").write_text(text)
    print(text, end="")
    return 0


def version():
    print((ROOT / "VERSION").read_text().strip())
    return 0


def serve():
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok\n")
    HTTPServer(("0.0.0.0", 8080), H).serve_forever()
    return 0


COMMANDS = {"summary": summary, "export": export, "version": version, "serve": serve}


def main(argv):
    name = argv[0] if argv else "summary"
    if name not in COMMANDS:
        print(f"unknown command {name}", file=sys.stderr)
        return 2
    return COMMANDS[name]()
