"""Manifest of the computed data of the deck: which program and inputs made every data file (SHA-256, first 16 characters).
python manifest.py <talk folder> write     after the programs ran
python manifest.py <talk folder> check     before a build: fails if a program, an input or a data file changed since
The inputs in raw/ are not in git (fetch.py, fetch_firms.py, fetch_ib01.py, shiller_csv.ps1 download them; later downloads may be revised)."""
import datetime
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
N = ["nets.py", "pe.py", "articles.py"]
RAW = ["ff_ind10_daily.zip", "ff_factors_daily.zip", "shiller.csv", "fred_GS10.csv", "fred_TB3MS.csv"]
DATA = {"data-articles.js": (["growth.py", "growth_results.py", "growth.json", *N], [*RAW, "growth.pt"]),
        "data-nn2000.js": (["results.py", "select.json", *N], [*RAW, "frozen.pt", "firms.json"]),
        "data-ep.js": (["ep.py", *N], [*RAW, "Portfolios_Formed_on_E-P.zip"]),
        "data-inv.js": (["inv.py", *N], [*RAW, "fred_BAA.csv", "fred_AAA.csv", "fred_USREC.csv"]),
        "data-sp500.js": (["../sp500/fetch.py", "../sp500/nn.py", "../sp500/weights.js", "../sp500/nn.json"], [])}
VERSION = "2026-11-29 IB01 4,3 %"


def sha(path):
    """text files are read with LF, so that the line ends of git do not matter"""
    b = open(path, "rb").read()
    if not path.endswith((".zip", ".pt")):
        b = b.replace(b"\r\n", b"\n")
    return hashlib.sha256(b).hexdigest()[:16]


def state(talk):
    return {d: {"data": sha(os.path.join(talk, d)), "programs": {p: sha(os.path.join(HERE, "nn2000", p)) for p in ps},
                "raw": {r: sha(os.path.join(HERE, "nn2000", "raw", r)) if os.path.exists(os.path.join(HERE, "nn2000", "raw", r)) else None for r in rs}} for d, (ps, rs) in DATA.items()}


if __name__ == "__main__":
    f = os.path.join(sys.argv[1], "manifest.js")
    if sys.argv[2] == "write":
        m = {"version": VERSION, "date": datetime.date.today().isoformat(), "files": state(sys.argv[1])}
        open(f, "w", encoding="utf-8", newline="").write("window.MANIFEST = " + json.dumps(m, ensure_ascii=False, indent=1) + ";\n")
    else:
        old, bad = json.loads(open(f, encoding="utf-8").read().replace("window.MANIFEST = ", "").rstrip().rstrip(";"))["files"], []
        for d, s in state(sys.argv[1]).items():
            o = old[d]
            if s["data"] != o["data"]:
                bad.append(f"{d}: the data file changed")
            for k in ("programs", "raw"):
                bad += [f"{d}: {p} {'missing' if v is None else 'changed'}" for p, v in s[k].items() if v != o[k][p]]
        print("\n".join(bad) or "manifest: all programs, inputs and data files agree")
        sys.exit(bool(bad))
