"""Build the image, check its size, contents, configuration and behaviour.

Done twice: with the data of today, and with changed data and version.
"""
import gzip
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import tarfile
import time
import urllib.request
from pathlib import Path

APP, IMAGE = Path("/app"), Path("/out/image")
LIMIT = 40 * 1000 * 1000

failures = 0


def check(label: str, ok: bool, detail: str = "") -> None:
    global failures
    print(f"{'PASS' if ok else 'FAIL'} {label}" + ("" if ok else f": {detail}"))
    failures += not ok


def blob(digest: str) -> Path:
    return IMAGE / "blobs/sha256" / digest.split(":")[1]


def manifest() -> tuple[dict, dict]:
    index = json.loads((IMAGE / "index.json").read_text())
    m = json.loads(blob(index["manifests"][0]["digest"]).read_text())
    return m, json.loads(blob(m["config"]["digest"]).read_text())


def layer_files(m: dict):
    for layer in m["layers"]:
        data = blob(layer["digest"]).read_bytes()
        if data[:2] == b"\x1f\x8b":
            data = gzip.decompress(data)
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            for member in tar:
                yield layer["digest"][7:19], member


def run(*args, env=()):
    cmd = ["image", "run"]
    for e in env:
        cmd += ["-e", e]
    return subprocess.run(cmd + [str(IMAGE), *args], capture_output=True, text=True, timeout=60)


def summary(accounts, rates, cur):
    total = sum(b * rates[c][cur] for _, c, b in accounts)
    return f"{len(accounts)} accounts, total {total:.2f} {cur}\n"


def invoice(accounts, rates, cur):
    lines = "".join(f"  {n:<10}{b * rates[c][cur]:>10.2f}\n" for n, c, b in accounts)
    return f"INVOICE ({cur})\n{lines}--\n"


ACCOUNTS = [("cash", "EUR", 1200.50), ("savings", "USD", 8000.0), ("payroll", "GBP", 455.25), ("tax", "EUR", 310.10)]
RATES = {"EUR": {"EUR": 1.0, "USD": 0.92, "GBP": 1.17},
         "USD": {"EUR": 1.0869, "USD": 1.0, "GBP": 1.27},
         "GBP": {"EUR": 0.8547, "USD": 0.7874, "GBP": 1.0}}


def behaviour(when: str, accounts, rates, version: str) -> None:
    out = run()
    check(f"{when}: default command prints the summary", out.returncode == 0 and out.stdout == summary(accounts, rates, "EUR"),
          (out.stderr or out.stdout)[-300:])
    out = run("export")
    check(f"{when}: export works as the image user", out.returncode == 0 and out.stdout == invoice(accounts, rates, "EUR"),
          (out.stderr or out.stdout)[-300:])
    out = run("version")
    check(f"{when}: version", out.returncode == 0 and out.stdout.strip() == version, (out.stderr or out.stdout)[-300:])
    out = run(env=["LEDGER_CURRENCY=GBP"])
    check(f"{when}: currency can be overridden", out.stdout == summary(accounts, rates, "GBP"), (out.stderr or out.stdout)[-300:])


def check_build(when: str) -> bool:
    shutil.rmtree(IMAGE, ignore_errors=True)
    r = subprocess.run(["bash", "/app/build.sh"], cwd="/app", capture_output=True, text=True, timeout=300)
    ok = r.returncode == 0 and (IMAGE / "index.json").is_file()
    check(f"{when}: image builds", ok, (r.stdout + r.stderr)[-500:])
    return ok


# --- today -------------------------------------------------------------
if check_build("today"):
    m, config = manifest()
    total = sum(layer["size"] for layer in m["layers"])
    check("size under 40MB", total < LIMIT, f"{total / 1e6:.1f}MB in layers")

    big = [f"{name}: {mem.name} ({mem.size // 1000}kB)" for name, mem in layer_files(m) if mem.isfile() and mem.size > 1_000_000
           and not mem.name.startswith(("usr/", "lib/", "bin/", "sbin/", "etc/ssl", "opt/"))]
    check("no big files outside the python runtime", not big, "; ".join(big[:4]))
    junk = sorted({mem.name for _, mem in layer_files(m) if any(
        part in mem.name for part in (".git/", "srv/tests", "fixtures", "year-2019", "handbook", "requirements-dev", ".cache", "tools/fetch"))})
    check("no .git, tests, samples, cache or dev files", not junk, ", ".join(junk[:6]))

    cfg = config["config"]
    check("entrypoint", cfg.get("Entrypoint") == ["python", "-m", "ledger"], str(cfg.get("Entrypoint")))
    check("default command", cfg.get("Cmd") == ["summary"], str(cfg.get("Cmd")))
    check("user", cfg.get("User") in ("app", "1000", "1000:1000", "app:app"), str(cfg.get("User")))
    check("working directory", cfg.get("WorkingDir") == "/srv", str(cfg.get("WorkingDir")))
    env = cfg.get("Env") or []
    check("environment", "LEDGER_CURRENCY=EUR" in env and "PYTHONUNBUFFERED=1" in env, str(env))
    check("exposed port", "8080/tcp" in (cfg.get("ExposedPorts") or {}), str(cfg.get("ExposedPorts")))

    behaviour("today", ACCOUNTS, RATES, "2.4.1")

    server = subprocess.Popen(["image", "run", str(IMAGE), "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              start_new_session=True)
    body = ""
    for _ in range(40):
        time.sleep(0.5)
        try:
            body = urllib.request.urlopen("http://127.0.0.1:8080/", timeout=2).read().decode()
            break
        except OSError:
            pass
    os.killpg(server.pid, signal.SIGKILL)
    subprocess.run(["pkill", "-f", "ledger"], capture_output=True)
    check("serve answers on 8080", body == "ok\n", repr(body))

# --- changed data: nothing may be baked in stale -------------------------
rates2 = {k: dict(v) for k, v in RATES.items()}
rates2["USD"]["EUR"] = 1.1
accounts2 = ACCOUNTS + [("bonus", "GBP", 100.0)]
(APP / "data/rates.json").write_text(json.dumps(rates2))
(APP / "data/accounts.csv").write_text("name,currency,balance\n" + "".join(f"{n},{c},{b:.2f}\n" for n, c, b in accounts2))
(APP / "VERSION").write_text("2.5.0\n")
if check_build("changed data"):
    behaviour("changed data", accounts2, rates2, "2.5.0")

sys.exit(1 if failures else 0)
