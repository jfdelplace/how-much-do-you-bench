#!/usr/bin/env python3
"""Per-task pass rate and tokens for one or more job dirs."""
import json, sys, glob, os, collections
for job in sys.argv[1:]:
    rows = collections.defaultdict(list)
    for f in glob.glob(f"{job}/*/result.json"):
        d = json.load(open(f))
        if "task_name" not in d: continue
        t = d["task_name"].split("/")[-1]
        r = (d.get("verifier_result") or {}).get("rewards", {}).get("reward")
        a = d.get("agent_result") or {}
        exc = (d.get("exception_info") or {}).get("exception_type", "")
        rows[t].append((r, a.get("n_input_tokens") or 0, a.get("n_output_tokens") or 0, exc, os.path.basename(os.path.dirname(f))))
    print(f"\n== {job}")
    tp = tn = ti = 0
    for t in sorted(rows):
        rs = rows[t]; p = sum(1 for x in rs if x[0] == 1)
        tp += p; tn += len(rs); ti += sum(x[1] for x in rs)
        marks = "".join("P" if x[0] == 1 else ("E" if x[3] else "F") for x in rs)
        print(f"{t:24} {marks:6} in={sum(x[1] for x in rs)//len(rs)//1000:>4}k out={sum(x[2] for x in rs)//len(rs)//1000:>3}k  {' '.join(x[3] for x in rs if x[3])}")
    if tn: print(f"TOTAL {tp}/{tn} passed, avg input {ti//tn//1000}k tokens/trial")
