"""Exhaustive over a structured family: alternating word E1 F2 E3 ... of length n (all low-high pairs strict, built with zz_design.Design),
one core element x (a high or a low), every subset of the opposite core elements as its contacts (S[x] for a high, T[x] for a low),
and x untied or tied with each other element of its type.  For every design with P2 and P shortest, rcheck.check runs on P and on the
reversed instance; the counts say how often P stayed shortest with two-sided contacts at distance >= 6 (only possible with a tie).
Usage: t_struct.py NMAX LOG
"""
import itertools
import sys
from collections import Counter

import rcheck
sys.path.insert(0, rcheck.CHECKS)
from zz_design import Design  # noqa: E402


def base(n):
    d = Design()
    pos = [d.add("E" if i % 2 == 1 else "F") for i in range(1, n + 1)]
    for x in pos:
        for y in pos:
            if d.word[x - 1] == "F" and d.word[y - 1] == "E":
                d.set_strict(x, y)
    return d, pos


def main():
    nmax, logf = int(sys.argv[1]), sys.argv[2]
    st = Counter()
    ex = []
    for n in range(5, nmax + 1, 2):
        d0, pos = base(n)
        for x in pos:
            typ = d0.word[x - 1]
            opp = [p for p in pos if d0.word[p - 1] != typ]
            same = [p for p in pos if d0.word[p - 1] == typ and p != x]
            for k in range(len(opp) + 1):
                for sub in itertools.combinations(opp, k):
                    for tie in [None] + same:
                        d = d0.copy()
                        if typ == "E":
                            d.S[x] |= set(sub)
                        else:
                            d.T[x] |= set(sub)
                        if tie:
                            d.tie(x, tie)
                        I, P = d.build()
                        I.validate()
                        if not I.p2():
                            st["P2 fails"] += 1
                            continue
                        W = I.shortest_walk()
                        if W is None or len(W) != len(P):
                            st["P not shortest"] += 1
                            continue
                        st["n=%d designs with P shortest" % n] += 1
                        L = [p for p in sub if p < x]
                        R = [p for p in sub if p > x]
                        far = bool(L and R and max(R) - min(L) >= 6)   # word positions = walk positions here
                        if far:
                            st["P shortest with two-sided far contacts, tie %s" % ("yes" if tie else "NO")] += 1
                        rcheck.check(I, P, st, "", ex)
                        rcheck.check(I.reversed_instance(), P, st, "", ex)
    with open(logf, "w", encoding="utf-8") as lg:
        for k in sorted(st):
            print(k, st[k], file=lg)
        print("FAILURES: none (a failure raises)", file=lg)


if __name__ == "__main__":
    main()
