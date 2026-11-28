"""Independent check of the saved design k4-proof/g6-a-design.json: P valid, P2, P shortest (exact), pure, tie-free, block, and the least
number of core elements whose guaranteed rectangles (k4-proof.md Section 2) cover B_P x A_P.
Guaranteed rectangles of X: rows {f} for f in X cap B_P, rows {f : f < e} for e in X cap A_P, rows B_P - C(e) - C(e') for far pairs
e, e' in X cap A_P; columns {e} for e in X cap A_P, columns {e : f < e} for f in X cap B_P, columns A_P - C'(f) - C'(f') for far pairs in X cap B_P.
Usage: g6check.py [design.json]
"""
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rk_core import WalkInfo, valid_walk, lab, ELEG  # noqa: E402
from gen import Abs  # noqa: E402


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ELEG, "k4-proof", "g6-a-design.json")
    d = Abs.from_json(json.load(open(path, encoding="utf-8")))
    I, seq = d.build()
    ok, why = valid_walk(I, seq, [lab(p) for p in range(len(seq))])
    WI = WalkInfo(I, seq)
    print("m", I.m, "q", len(seq) - 1, "valid", ok, why, "P2", I.p2(), "distinct", WI.distinct)
    print("pure", WI.pure(), "tie_free", WI.tie_free(), "block", WI.block(), "|B_P|", len(WI.B), "|A_P|", len(WI.A))
    S = I.shortest_walk(bound=len(seq) - 1, budget=600000)
    print("shorter walk:", None if S is None else [I.name(x) for x in S])
    pos = WI.pos
    B, A = WI.B, WI.A
    core = B + A
    for k in range(1, len(core) + 1):
        hits = []
        for X in itertools.combinations(core, k):
            XB = [x for x in X if x in B]
            XA = [x for x in X if x in A]
            rows = set(XB)
            for e in XA:
                rows |= {f for f in B if I.lt(f, e)}
            for e, e2 in itertools.combinations(XA, 2):
                if abs(pos[e] - pos[e2]) >= 6:
                    rows |= set(B) - set(WI.C(e)) - set(WI.C(e2))
            cols = set(XA)
            for f in XB:
                cols |= {e for e in A if I.lt(f, e)}
            for f, f2 in itertools.combinations(XB, 2):
                if abs(pos[f] - pos[f2]) >= 6:
                    cols |= set(A) - set(WI.Cp(f)) - set(WI.Cp(f2))
            if rows == set(B) or cols == set(A):
                hits.append([I.name(x) for x in X])
        if hits:
            print("least guaranteed cover:", k, "number of sets:", len(hits), "example:", hits[:3])
            break


if __name__ == "__main__":
    main()
