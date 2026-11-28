"""Show the rectangles of the atoms on a set of core elements in a padded design.  Usage: padshow.py DESIGN.json MODE NAME..."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rect import Rect, Abs  # noqa: E402
from pad import pad  # noqa: E402

d = Abs.from_json(json.load(open(sys.argv[1], encoding="utf-8")))
keep = None
if os.environ.get("KEEP"):
    keep = set(tuple(x) for x in json.load(open(os.environ["KEEP"]))["keep"])
I, P, core, sp = pad(d, sys.argv[2], keep)
R = Rect(I, P)
idx = {I.name(x): x for x in range(I.m)}
X = [idx[nm] for nm in sys.argv[3:]]
print(R.matrix())
for nm, G in R.set_atoms(X):
    if R.cells(G):
        print(R.show_rect(nm, G))
print("separates", R.separates(X))
