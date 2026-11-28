"""Load saved instances (m, UP, edges, u, v, P) and print the construction of gp_core.analyse in both frames.
Usage: show_json.py F1.json ...
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gp_core  # noqa: E402,F401
from gp_core import analyse  # noqa: E402
from zz_core import Inst  # noqa: E402

KEYS = ("nA", "nB", "clA", "clB", "tiesA", "tiesB", "l*", "r*", "mode", "k", "k_ok", "row_k", "rowx_best", "primal_best",
        "claim_max", "claim_max_cls", "nmiddle", "col_best")

for path in sys.argv[1:]:
    o = json.load(open(path))
    I = Inst(o["m"], o["UP"], [tuple(e) for e in o["edges"]], o["u"], o["v"], o.get("names"))
    P = o["P"]
    I.validate()
    print(path, "frame", o.get("frame"), "P2", I.p2(), "len", len(P) - 1)
    for J, tag in ((I, "this"), (I.reversed_instance(), "reversed")):
        r = analyse(J, P)
        print("  ", tag, {k: r.get(k) for k in KEYS})
