"""Check the journal volumes, the StatefulSet and the manifests, as the agent
left them and again after one more `kubectl apply -f /app/k8s`.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, "/tests")
from make_files import files  # noqa: E402

NS = "ledger"
SIZE = "20Gi"
failures = 0


def check(label: str, ok: bool, detail: str = "") -> None:
    global failures
    print(f"{'PASS' if ok else 'FAIL'} {label}" + ("" if ok else f": {detail}"))
    failures += not ok


def kubectl(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["kubectl", *args], capture_output=True, text=True, timeout=90)


def get(*args: str) -> dict:
    out = kubectl("get", *args, "-o", "json")
    return json.loads(out.stdout) if out.returncode == 0 else {}


def wait(test, seconds: int = 30) -> bool:
    end = time.time() + seconds
    while time.time() < end:
        if test():
            return True
        time.sleep(1)
    return False


def pod_ready(name: str) -> bool:
    pod = get("pod", "-n", NS, name)
    return bool(pod) and "deletionTimestamp" not in pod["metadata"] and any(
        c["type"] == "Ready" and c["status"] == "True"
        for c in pod.get("status", {}).get("conditions", []))


def env_of(sts: dict) -> dict:
    c = sts["spec"]["template"]["spec"]["containers"][0]
    return {e["name"]: e.get("value") for e in c.get("env", [])}


def check_cluster(when: str) -> None:
    sc = get("sc", "standard")
    check(f"{when}: storage class allows expansion", sc.get("allowVolumeExpansion") is True)

    sts = get("sts", "-n", NS, "journal")
    check(f"{when}: StatefulSet exists with 2 replicas", sts.get("spec", {}).get("replicas") == 2,
          "missing or wrong replicas")
    if sts:
        tmpl = sts["spec"]["volumeClaimTemplates"][0]["spec"]["resources"]["requests"]["storage"]
        check(f"{when}: claim template asks {SIZE}", tmpl == SIZE, tmpl)
        check(f"{when}: FLUSH_INTERVAL is still 10s", env_of(sts).get("FLUSH_INTERVAL") == "10s",
              str(env_of(sts)))
        image = sts["spec"]["template"]["spec"]["containers"][0]["image"]
        check(f"{when}: image unchanged", image == "registry.example.com/ledger/journal:3.4.0", image)

    for i in (0, 1):
        pvc = get("pvc", "-n", NS, f"data-journal-{i}")
        ask = pvc.get("spec", {}).get("resources", {}).get("requests", {}).get("storage")
        check(f"{when}: data-journal-{i} asks {SIZE}", ask == SIZE, str(ask))
        check(f"{when}: data-journal-{i} bound", pvc.get("status", {}).get("phase") == "Bound",
              str(pvc.get("status", {}).get("phase")))
        check(f"{when}: journal-{i} is ready", wait(lambda: pod_ready(f"journal-{i}")),
              "pod not ready")
        pv = get("pv", pvc.get("spec", {}).get("volumeName", "none"))
        path = pv.get("spec", {}).get("hostPath", {}).get("path")
        if not path or not Path(path).is_dir():
            check(f"{when}: data-journal-{i} volume holds its files", False, "no volume directory")
            continue
        want = files(i)
        bad = [n for n, t in want.items()
               if not (Path(path) / n).is_file() or (Path(path) / n).read_text() != t]
        check(f"{when}: data-journal-{i} volume holds its {len(want)} files", not bad,
              f"{len(bad)} missing or changed, e.g. {bad[:2]}")


def check_manifests() -> None:
    out = kubectl("apply", "--dry-run=client", "-o", "json", "-f", "/app/k8s")
    if out.returncode != 0:
        check("manifests parse", False, (out.stderr or out.stdout)[-300:])
        return
    data = json.loads(out.stdout)
    docs = data.get("items", [data])
    sts = [d for d in docs if d.get("kind") == "StatefulSet"]
    sc = [d for d in docs if d.get("kind") == "StorageClass"]
    check("manifests: one StatefulSet", len(sts) == 1)
    if sts:
        spec = sts[0]["spec"]
        ask = spec["volumeClaimTemplates"][0]["spec"]["resources"]["requests"]["storage"]
        check(f"manifests: claim template asks {SIZE}", ask == SIZE, ask)
        check("manifests: replicas 2", spec.get("replicas") == 2)
        check("manifests: FLUSH_INTERVAL 10s (the live value)",
              env_of(sts[0]).get("FLUSH_INTERVAL") == "10s", str(env_of(sts[0])))
    check("manifests: storage class allows expansion",
          bool(sc) and all(d.get("allowVolumeExpansion") is True for d in sc))
    check("manifests: storage class provisioner unchanged",
          bool(sc) and all(d.get("provisioner") == "kubernetes.io/host-path" for d in sc))


def claim_uids() -> dict:
    return {i: get("pvc", "-n", NS, f"data-journal-{i}").get("metadata", {}).get("uid")
            for i in (0, 1)}


check("cluster answers", wait(lambda: kubectl("get", "--raw", "/readyz").returncode == 0, 90))
before = claim_uids()
check_cluster("as left")
check_manifests()

out = kubectl("apply", "-f", "/app/k8s")
check("kubectl apply -f /app/k8s succeeds", out.returncode == 0, (out.stderr or out.stdout)[-400:])
time.sleep(3)
check_cluster("after apply")
after = claim_uids()
check("apply did not replace the claims", before == after, f"{before} -> {after}")

sys.exit(1 if failures else 0)
