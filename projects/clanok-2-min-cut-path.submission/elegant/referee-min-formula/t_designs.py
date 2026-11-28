"""The solver's saved designs (elegant/min-formula/runs/*.json, built with its gen.Abs, imported read only): validated, P2, P shortest by
the exact solver, then rcheck.check on P, P reversed, the reversed instance, and other shortest walks.
Usage: t_designs.py LOG
"""
import glob
import json
import os
import sys
from collections import Counter

import rcheck
from rcheck import Fail

MF = os.path.normpath(os.path.join(rcheck.HERE, "..", "min-formula"))
sys.path.insert(0, MF)
from gen import Abs  # noqa: E402


def main():
    logf = sys.argv[1]
    st = Counter()
    lines = []
    for path in sorted(glob.glob(os.path.join(MF, "runs", "*.json"))):
        try:
            o = json.load(open(path, encoding="utf-8"))
            d = Abs.from_json(o)
            I, P = d.build()
        except Exception as e:  # noqa: BLE001
            lines.append("%s: not loaded (%s)" % (os.path.basename(path), e))
            continue
        I.validate()
        if not I.p2():
            lines.append("%s: P2 fails" % os.path.basename(path))
            continue
        W = I.shortest_walk(budget=10 ** 6)
        if W is None or len(W) != len(P):
            lines.append("%s: P not shortest (%s vs %d)" % (os.path.basename(path), None if W is None else len(W) - 1, len(P) - 1))
            continue
        loc = Counter()
        J = I.reversed_instance()
        walks = I.all_shortest(len(P) - 1, cap=10)
        if P not in walks:
            walks.append(P)
        try:
            for Q in walks:
                for K, R in ((I, Q), (I, Q[::-1]), (J, Q), (J, Q[::-1])):
                    r = rcheck.check(K, R, loc, "")
            lines.append("%s: ok, %d shortest walks, |A_P| = %d, |B_P| = %d, tie-free %s, two-sided C: %d, one-sided nonempty C: %d" % (
                os.path.basename(path), len(walks), len(r["A"]), len(r["B"]), r["tiefree"], loc["L3.3 C(a) two-sided (hypothesis holds)"],
                loc["L3.3 C(a) one-sided, nonempty"]))
        except Fail as e:
            lines.append("%s: FAIL %s" % (os.path.basename(path), e))
        st.update(loc)
    with open(logf, "w", encoding="utf-8") as lg:
        for ln in lines:
            print(ln, file=lg)
        for k in sorted(st):
            print(k, st[k], file=lg)


if __name__ == "__main__":
    main()
