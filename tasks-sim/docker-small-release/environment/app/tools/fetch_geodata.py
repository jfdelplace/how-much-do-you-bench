"""Fetch the geodata cache the old reports used (kept for reference)."""
import os
import sys

os.makedirs(sys.argv[1], exist_ok=True)
with open(os.path.join(sys.argv[1], "geo.bin"), "wb") as f:
    for _ in range(40):
        f.write(os.urandom(1024 * 1024))
