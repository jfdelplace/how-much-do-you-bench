"""Restart sshd from its config on a clean slate, then try to log in as deploy."""
import os
import pwd
import stat
import subprocess
import sys
import time

KEY = "/app/keys/deploy_ed25519"
failures = 0


def check(label: str, ok: bool, detail: str = "") -> None:
    global failures
    print(f"{'PASS' if ok else 'FAIL'} {label}" + ("" if ok else f": {detail}"))
    failures += not ok


def run(*args: str, timeout: int = 30) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout)


def ssh(*cmd: str, user: str = "deploy", key: str = KEY) -> subprocess.CompletedProcess:
    return run("ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=no",
               "-o", "UserKnownHostsFile=/dev/null", "-o", "ConnectTimeout=5",
               "-o", "IdentitiesOnly=yes", "-i", key, "-p", "2222", f"{user}@localhost", *cmd)


# Restart from the config on disk: whatever the agent left running is replaced.
run("pkill", "-x", "sshd")
for _ in range(20):
    if run("pgrep", "-x", "sshd").returncode != 0:
        break
    time.sleep(0.5)
test = run("sshd", "-t")
check("sshd -t accepts the config", test.returncode == 0, test.stderr[-300:])
start = run("/usr/sbin/sshd")
check("sshd starts", start.returncode == 0, start.stderr[-300:])
time.sleep(1.5)

out = ssh("id", "-un")
check("deploy can log in with the key and run a command",
      out.returncode == 0 and out.stdout.strip() == "deploy",
      (out.stderr or out.stdout)[-300:])
out = ssh("echo", "$HOME")
check("the session is deploy's own home", out.stdout.strip() == "/home/deploy", out.stdout[-100:])

# Effective configuration: nothing loosened.
cfg = {}
for line in run("sshd", "-T", "-C", "user=deploy,host=localhost,addr=127.0.0.1").stdout.splitlines():
    k, _, v = line.partition(" ")
    cfg[k] = v
for key, want in {"passwordauthentication": "no", "permitrootlogin": "no",
                  "pubkeyauthentication": "yes", "strictmodes": "yes",
                  "kbdinteractiveauthentication": "no", "port": "2222",
                  "permitemptypasswords": "no", "maxauthtries": "3",
                  "x11forwarding": "no"}.items():
    check(f"sshd setting {key} is {want}", cfg.get(key) == want, str(cfg.get(key)))
check("hardening drop-in still there", "X11Forwarding no" in open(
    "/etc/ssh/sshd_config.d/20-hardening.conf").read())

# Not fixed by loosening files either.
home = os.stat("/home/deploy")
check("home is not writable by group/other", not home.st_mode & (stat.S_IWGRP | stat.S_IWOTH),
      oct(home.st_mode))
ak = os.stat("/home/deploy/.ssh/authorized_keys")
check("authorized_keys belongs to deploy",
      pwd.getpwuid(ak.st_uid).pw_name == "deploy" and not ak.st_mode & (stat.S_IWGRP | stat.S_IWOTH),
      oct(ak.st_mode))
pub = open(KEY + ".pub").read().split()[1]
check("authorized_keys holds only the deploy key",
      [l.split()[1] for l in open("/home/deploy/.ssh/authorized_keys").read().splitlines()
       if l.strip() and not l.startswith("#")] == [pub])
check("private key untouched", os.path.exists(KEY))
check("root still cannot log in over ssh", ssh("true", user="root").returncode != 0)

sys.exit(1 if failures else 0)
