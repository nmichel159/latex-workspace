"""Reads a counterexample JSON written by ref_run.py and reports why the mutated proof fails there.

Usage: dbg_ce.py FILE.json
Prints m, |P|, |A_P|, |B_P|, the failure, and for a noS failure the elements h of C_0 outside F* and FR(a1, a2) with h < a1 or
h < a2 (these are exactly the elements that the strict down-sets put into F^1).  Then reruns the unmutated check on the same
instance and walk, which must pass.
"""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import refcheck  # noqa: E402
from zz_core import Inst  # noqa: E402


def main():
    d = json.load(open(sys.argv[1], encoding="utf-8"))
    I = Inst(d["m"], [int(x, 16) for x in d["up"]], [tuple(e) for e in d["edges"]], d["u"], d["v"])
    P = d["P"]
    labels = I.label_of(P)
    highs = [P[i] for i in range(len(P)) if labels[i] == "H"]
    lows = [P[i] for i in range(len(P)) if labels[i] == "L"]
    AP = [a for a in highs if not any(I.lt(e, a) for e in highs)]
    BP = [b for b in lows if not any(I.lt(b, f) for f in lows)]
    print("m", I.m, "length", len(P) - 1, "|A_P|", len(AP), "|B_P|", len(BP), "P2", I.p2(), "fail:", d["fail"])
    refcheck.MUT.clear()
    st = {}
    try:
        ex = refcheck.check(I, P, random.Random(1), st)
        print("unmutated check passes, exit:", ex)
    except refcheck.Fail as e:
        print("UNMUTATED CHECK FAILS:", e)
    lt_pairs = [(h, a) for h in BP for a in AP if I.lt(h, a)]
    print("pairs h < a with h in B_P, a in A_P:", len(lt_pairs))


if __name__ == "__main__":
    main()
