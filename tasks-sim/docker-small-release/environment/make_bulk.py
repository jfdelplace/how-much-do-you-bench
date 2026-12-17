"""Bulk that a real repo accumulates: a test dump, old samples, docs."""
import os
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
for name, mb in (("tests/fixtures/ledger_dump.bin", 25), ("data/samples/year-2019.bin", 20), ("docs/handbook.pdf", 5)):
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(os.urandom(mb * 1024 * 1024))
