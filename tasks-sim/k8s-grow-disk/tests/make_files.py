"""The segment files each journal replica holds. Same seed, same files.

Usage: python make_files.py <directory> <replica>
"""
import sys
from pathlib import Path
from random import Random


def files(replica: int) -> dict[str, str]:
    rng = Random(700 + replica)
    out = {}
    for seg in range(40):
        rows = [f"{replica}-{seg}-{i},{rng.randrange(1, 10**6)},{rng.randrange(0, 50000) / 100}"
                for i in range(rng.randrange(30, 80))]
        out[f"segments/seg-{seg:05d}.log"] = "\n".join(rows) + "\n"
    out["PG_VERSION"] = "16\n"
    return out


if __name__ == "__main__":
    for name, text in files(int(sys.argv[2])).items():
        path = Path(sys.argv[1]) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
