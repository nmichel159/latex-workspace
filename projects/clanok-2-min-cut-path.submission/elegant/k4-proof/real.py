"""Realise an abstract block matrix in the hub-free planted model of min-formula/gen.py and test it.

realize(cell) -> Abs with word F^n E^n.  check(d) -> dict(p2, shortest, shorter walk, guaranteed k, planted k by separation).
Usage: real.py MATRIX.json [K]   (MATRIX.json from absa.py: keys cell)
"""
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rect import Rect, Abs  # noqa: E402
from guar import cover_number  # noqa: E402


def realize(cell):
    n, m = len(cell), len(cell[0])
    d = Abs("F" * n + "E" * m)
    for i in range(n):
        for j in range(m):
            e = n + j
            c = cell[i][j]
            if "s" in c:
                d.strict.add((d.cls[i], d.cls[e]))
            if "A" in c:
                d.mA.add((e, i))
            if "B" in c:
                d.mB.add((i, e))
    return d


def check(d, budget=300000, kmax=5, planted=True):
    I, P = d.build()
    out = dict(m=I.m, q=len(P) - 1, p2=I.p2())
    if not out["p2"]:
        return out
    W = I.shortest_walk(bound=len(P) - 1, budget=budget)
    out["shortest"] = W is None
    if W is not None:
        out["shorter"] = " ".join(I.name(x) for x in W)
        return out
    R = Rect(I, P)
    if planted:
        elts = list(range(2, 2 + len(d.word)))
        for k in range(1, kmax + 1):
            good = [X for X in itertools.combinations(elts, k) if R.separates(X)]
            if good:
                out["planted_k"] = k
                out["planted_sets"] = [" ".join(I.name(x) for x in X) for X in good[:12]]
                out["planted_count"] = len(good)
                break
    return out


if __name__ == "__main__":
    o = json.load(open(sys.argv[1]))
    d = realize(o["cell"])
    print(json.dumps(check(d, kmax=int(sys.argv[2]) if len(sys.argv) > 2 else 5), indent=1))
