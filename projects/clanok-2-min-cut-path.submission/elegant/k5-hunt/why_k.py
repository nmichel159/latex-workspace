"""Explain the least k of a design: frontier walks (maximal lows, minimal highs), the matrix of the planted walk, and for the first few
working sets of least size the walk they cover and which atoms separate which pairs.
Usage: why_k.py DESIGN.json [NSETS=3]   or   why_k.py rand SEED N PTIE"""
import itertools
import json
import random
import sys

import kh_core
from gen import Abs
from sa_k5 import rand_block

NAMES1 = ["dn", "nup", "S", "T", "EP", "FR", "ER"]


def show(d, nsets=3):
    I, P = d.build()
    T = kh_core.Tester(I)
    nm = I.name
    print("word", "".join(d.word), "cls", d.cls, "m", I.m, "p2", I.p2())
    Es, Fs = d.E(), d.F()
    print("matrix rows F, columns E (A: meet above, B: meet below, s: strict)")
    print("      " + " ".join("%4s" % ("E%d" % e) for e in Es))
    for f in Fs:
        row = []
        for e in Es:
            c = ""
            if d.is_strict(f, e):
                c += "s"
            if (e, f) in d.mA:
                c += "A"
            if (f, e) in d.mB:
                c += "B"
            row.append("%4s" % c)
        print("%5s " % ("F%d" % f) + " ".join(row))
    print("frontier walks", len(T.front), "needs", len(T.need))
    for B, A in T.fp:
        print("  maxlows", [nm(x) for x in B], "minhighs", [nm(x) for x in A])
    reps = kh_core.all_reps(T)
    k, cnt = T.least(reps, 4)
    print("least k over reps of Q", k, "count", cnt, "reps", [nm(x) for x in reps])
    if k > 4:
        return
    shown = 0
    for X in itertools.combinations(reps, k):
        wi = T.witness(X)
        if wi is None:
            continue
        print(" set", [nm(x) for x in X], "covers need", wi)
        need = T.need[wi]
        inv = {i: lh for lh, i in T.rp.items()}
        for x in X:
            for name, g in zip(NAMES1, T.single_atoms(x)):
                s = T.sep(g) & need
                if s:
                    print("   %s(%s)" % (name, nm(x)), sorted((nm(inv[i][0]), nm(inv[i][1])) for i in kh_core.bits(s)))
        for x, y in itertools.combinations(X, 2):
            s = T.c2(x, y) & need
            if s:
                print("   pair(%s,%s)" % (nm(x), nm(y)), sorted((nm(inv[i][0]), nm(inv[i][1])) for i in kh_core.bits(s)))
        shown += 1
        if shown >= nsets:
            break


def main():
    if sys.argv[1] == "rand":
        rng = random.Random(int(sys.argv[2]))
        d = rand_block(rng, int(sys.argv[3]), float(sys.argv[4]))
        show(d, 2)
    else:
        d = Abs.from_json(json.load(open(sys.argv[1], encoding="utf-8")))
        show(d, int(sys.argv[2]) if len(sys.argv) > 2 else 3)


if __name__ == "__main__":
    main()
