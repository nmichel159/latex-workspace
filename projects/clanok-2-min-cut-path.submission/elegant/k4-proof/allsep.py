"""Least k such that some k elements separate B_P from A_P (Lemma 3: their atoms cover every cell), over the core elements
and all spoilers of a padded design (pad2.py output).  Elements tied with u or v (fillers, witnesses) add no cell: for such s,
FR(x, s) = FR(x, x) or the empty set, ER(x, s) = ER(x, x) or Q, and the single atoms on s contain A_P or miss B_P
(checked here for every such element by computing their single atoms).
Usage: allsep.py PADDED.json KMAX
"""
import itertools
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rect import Rect, Abs, atoms_of  # noqa: E402
from pad2 import build  # noqa: E402


def main():
    o = json.load(open(sys.argv[1]))
    kmax = int(sys.argv[2])
    d = Abs.from_json(json.load(open(os.path.join(HERE, o["design"]), encoding="utf-8")))
    keep = [(c[0], c[1], c[2], frozenset(c[3])) for c in o["keep"]]
    I, P = build(d, keep)
    print("m", I.m, "spoilers", len(keep), "validate", I.validate() is None, "p2", I.p2(), flush=True)
    W = I.shortest_walk(bound=len(P) - 1, budget=400000)
    print("P shortest", W is None, flush=True)
    R = Rect(I, P)
    n0 = 2 + len(d.word)
    m0 = I.m - 0
    core = list(range(2, n0))
    # spoilers are the elements right after the original instance; find them by name
    sp = [x for x in range(I.m) if I.name(x)[:1] in "zgyx" and I.name(x)[1:2] in "EF"]
    # check that tied-to-u/v elements give no cell with their single atoms
    useless = 0
    for x in range(I.m):
        if x in core or x in sp:
            continue
        if any(R.cells(G) for nm, G in atoms_of(I, x)):
            print("element with a useful single atom outside core and spoilers:", I.name(x), flush=True)
        else:
            useless += 1
    print("other elements with no cell from single atoms:", useless, flush=True)
    E = core + sp
    one = {x: 0 for x in E}
    for x in E:
        for nm, G in atoms_of(I, x):
            one[x] |= R.cells(G)
    two = {}
    for x, y in itertools.combinations(E, 2):
        c = 0
        for nm, G in atoms_of(I, x, y):
            c |= R.cells(G)
        two[(x, y)] = c
    full = R.full
    t0 = time.time()
    for k in range(1, kmax + 1):
        cnt = 0
        found = []
        for X in itertools.combinations(E, k):
            c = 0
            for x in X:
                c |= one[x]
            for p in itertools.combinations(X, 2):
                c |= two[p]
            if c == full:
                cnt += 1
                if len(found) < 15:
                    found.append(" ".join(I.name(x) for x in X))
        print("k", k, "separating sets over core+spoilers:", cnt, found, "t %.0f" % (time.time() - t0), flush=True)
        if cnt:
            break


if __name__ == "__main__":
    main()
