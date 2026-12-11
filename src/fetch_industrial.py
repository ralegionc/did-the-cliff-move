"""Download SAT-Race 2006 (GBD track main_2006) and decompress to plain DIMACS.

The solvers here read plain files only (no zlib on this build), so each .xz is
decompressed once into data/industrial/cnf/. Writes data/industrial/instances.json.
"""
from __future__ import annotations

import json
import lzma
import shutil
import sqlite3
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "industrial"
XZ = OUT / "xz"
CNF = OUT / "cnf"


def main(track: str = "main_2006") -> None:
    db = sqlite3.connect(ROOT / "data" / "gbd" / "meta.db")
    rows = db.execute(
        "select t.hash, f.value, fe.family, fe.result from track t join filename f on f.hash=t.hash "
        "left join features fe on fe.hash=t.hash where (',' || t.value || ',') like ?",
        (f"%,{track},%",)).fetchall()
    print(len(rows), "instances in", track)
    XZ.mkdir(parents=True, exist_ok=True)
    CNF.mkdir(parents=True, exist_ok=True)
    inst, failed = [], []
    seen = set()
    for h, fname, family, result in sorted(rows):
        if h in seen:  # a hash can have several filename rows
            continue
        seen.add(h)
        xz = XZ / f"{h}.cnf.xz"
        cnf = CNF / f"{h}.cnf"
        try:
            if not xz.exists():
                url = f"https://benchmark-database.de/file/{h}?context=cnf"
                with urllib.request.urlopen(url, timeout=300) as r, open(xz, "wb") as f:
                    shutil.copyfileobj(r, f)
            if not cnf.exists():
                with lzma.open(xz) as src, open(cnf, "wb") as dst:
                    shutil.copyfileobj(src, dst, 1 << 20)
            inst.append({"hash": h, "name": fname.split(",")[0], "family": family, "result": result,
                         "path": str(cnf), "bytes": cnf.stat().st_size})
            print(f"ok {fname[:50]:50s} {cnf.stat().st_size/1e6:8.1f} MB", flush=True)
        except Exception as e:  # dropped and listed, per the pre-registration
            failed.append({"hash": h, "name": fname, "error": repr(e)})
            print("FAILED", fname, e, flush=True)
    (OUT / "instances.json").write_text(json.dumps(inst, indent=1))
    (OUT / "failed.json").write_text(json.dumps(failed, indent=1))
    print(len(inst), "ok,", len(failed), "failed; total", sum(i["bytes"] for i in inst) / 1e9, "GB")


if __name__ == "__main__":
    main(*sys.argv[1:])
