#!/usr/bin/env python3
"""battle_catch.py FROM TO : copies the battle files as they appear, until it is stopped. The campaign deletes some of them within 0.1 s."""
import sys, time
from pathlib import Path

source, target, seen = Path(sys.argv[1]), Path(sys.argv[2]), {}
while True:
    for path in (*source.glob("coop battle *.ini"), *source.glob("coop pb *.ini")):
        try:
            stamp = path.stat().st_mtime_ns, path.stat().st_size
            if seen.get(path.name) != stamp:
                data = path.read_bytes()
                if data: (target / path.name).write_bytes(data); seen[path.name] = stamp
        except FileNotFoundError: pass
    time.sleep(.005)
