"""Least formula cost over ALL walks: the smallest c such that some formula of cost <= c over the atoms of mf_core
(dn, nup, S, T, EP, FR, ER; FR(x, y), ER(x, y) cost 2 for x != y) gives a down-set D with u, v connected in G_D.
Brute force over distinct values (masks over Q), cost by cost; values with u notin D or v in D are dropped only at the test,
not in the combination (a subformula may contain v).  Usage: allwalk.py DESIGN.json [MAXCOST=3] [SECONDS=600]
"""
import json
import sys
import time

from gen import Abs


def main():
    d = Abs.from_json(json.load(open(sys.argv[1], encoding="utf-8")))
    maxc = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    secs = float(sys.argv[3]) if len(sys.argv) > 3 else 600
    I, P = d.build()
    m, ALL = I.m, I.ALL
    u, v = I.u, I.v
    t0 = time.time()
    lev = {1: {}, 2: {}}
    for x in range(m):
        for nm, val in (("dn", I.DN[x]), ("nup", ALL & ~I.UP[x]), ("S", I.DSTR[x]), ("T", ALL & ~I.USTR[x]),
                        ("EP", I.EP(x)), ("FR", I.FR(x, x)), ("ER", I.ER(x, x))):
            lev[1].setdefault(val, "%s(%d)" % (nm, x))
    for x in range(m):
        for y in range(x + 1, m):
            lev[2].setdefault(I.FR(x, y), "FR(%d,%d)" % (x, y))
            lev[2].setdefault(I.ER(x, y), "ER(%d,%d)" % (x, y))
    seen = {}
    tested = 0

    def test(val, descr, c):
        nonlocal tested
        if val in seen:
            return False
        seen[val] = c
        if not (val >> u & 1) or (val >> v & 1):
            return False
        tested += 1
        if I.connected_in_GD(val):
            print("cost", c, "connecting", descr, "tested", tested, "t %.1f" % (time.time() - t0), flush=True)
            return True
        return False

    for val, ds in lev[1].items():
        if test(val, ds, 1):
            return
    print("no cost 1; distinct atoms", len(lev[1]), "pair atoms", len(lev[2]), flush=True)
    if maxc < 2:
        return
    L1 = list(lev[1].items())
    for val, ds in list(lev[2].items()):
        if test(val, ds, 2):
            return
    for i in range(len(L1)):
        for j in range(i + 1, len(L1)):
            a, da = L1[i]
            b, db = L1[j]
            lev[2].setdefault(a | b, "(%s | %s)" % (da, db))
            lev[2].setdefault(a & b, "(%s & %s)" % (da, db))
    for val, ds in list(lev[2].items()):
        if test(val, ds, 2):
            return
    print("no cost 2; distinct cost-2 values", len(lev[2]), "t %.1f" % (time.time() - t0), flush=True)
    if maxc < 3:
        return
    L2 = list(lev[2].items())
    for a, da in L1:
        if time.time() - t0 > secs:
            print("TIMEOUT in cost 3, tested", tested, flush=True)
            return
        for b, db in L2:
            if test(a | b, "(%s | %s)" % (da, db), 3):
                return
            if test(a & b, "(%s & %s)" % (da, db), 3):
                return
    # three one-element atoms are covered: (x op y) is in L2, then op z
    print("no cost 3; tested", tested, "t %.1f" % (time.time() - t0), flush=True)
    if maxc < 4:
        return
    L3 = {}
    for a, da in L1:
        for b, db in L2:
            L3.setdefault(a | b, "(%s | %s)" % (da, db))
            L3.setdefault(a & b, "(%s & %s)" % (da, db))
    print("distinct cost-3 values", len(L3), flush=True)
    for a, da in L1:
        for b, db in L3.items():
            if time.time() - t0 > secs:
                print("TIMEOUT in cost 4, tested", tested, flush=True)
                return
            if test(a | b, "(%s | %s)" % (da, db), 4) or test(a & b, "(%s & %s)" % (da, db), 4):
                return
    for i in range(len(L2)):
        for j in range(i, len(L2)):
            a, da = L2[i]
            b, db = L2[j]
            if test(a | b, "(%s | %s)" % (da, db), 4) or test(a & b, "(%s & %s)" % (da, db), 4):
                return
    print("no cost 4; tested", tested, "t %.1f" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
