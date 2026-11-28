"""Print a hub-free design as a contact matrix.  Usage: show_design.py FILE.json  (record JSON with key "design")

Rows of the matrix: core lows F (position, class); columns: core highs E.  Cell: A = meet above only, B = meet below
only, X = both, s = strict (low below high), . = nothing (only possible if strict).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fh_core  # noqa: E402,F401
from gen import Abs  # noqa: E402

o = json.load(open(sys.argv[1], encoding="utf-8"))
d = Abs.from_json(o.get("design", o))
print("word", "".join(d.word), "r", len(d.word))
E, F = d.E(), d.F()
cmap = {}
for p in range(len(d.word)):
    cmap.setdefault(d.cls[p], len(cmap))
print("classes:", " ".join("%s%d:c%d" % (d.word[p], p, cmap[d.cls[p]]) for p in range(len(d.word))))
print("      " + " ".join("%3d" % e for e in E))
for f in F:
    row = []
    for e in E:
        a = (e, f) in d.mA
        b = (f, e) in d.mB
        s = d.is_strict(f, e)
        ch = "s" if s and not (a or b) else ("X" if a and b else ("A" if a else ("B" if b else ".")))
        if s and (a or b):
            ch = ch.lower()
        row.append("  " + ch)
    print("%3d c%-2d" % (f, cmap[d.cls[f]]) + " ".join(row))
for k in ("val", "vals", "v", "primal", "dual"):
    if k in o:
        print(k, o[k])
