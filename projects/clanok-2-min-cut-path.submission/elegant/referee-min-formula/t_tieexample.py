"""A small instance showing that Lemma 3.3 needs the tie-free hypothesis: alternating word E F E F ..., all low-high pairs strict,
contacts F_i, F_j in C(E_k) on opposite sides at distance >= 6, and E_k tied with a high outside the interval.  Built with
zz_design.Design; P2 asserted, P verified shortest by the exact solver; the same instance without the tie must reject P.
Usage: t_tieexample.py
"""
import sys

import rcheck
sys.path.insert(0, rcheck.CHECKS)
from zz_design import Design  # noqa: E402
from collections import Counter  # noqa: E402


def build(n, a, b, b2, tie_with):
    d = Design()
    pos = []
    for i in range(1, n + 1):
        pos.append(d.add("E" if i % 2 == 1 else "F"))
    for x in pos:
        for y in pos:
            if d.word[x - 1] == "F" and d.word[y - 1] == "E":
                d.set_strict(x, y)
    d.S[a] |= {b, b2}
    if tie_with:
        d.tie(a, tie_with)
    return d


def main():
    for n, a, b, b2, t in ((9, 5, 2, 8, 9), (9, 5, 2, 8, 1), (11, 5, 2, 8, 11), (11, 7, 2, 10, 1), (13, 7, 2, 12, 13)):
        for tie in (t, None):
            d = build(n, a, b, b2, tie)
            I, P = d.build()
            I.validate()
            p2 = I.p2()
            W = I.shortest_walk()
            shortest = W is not None and len(W) == len(P)
            st = Counter()
            ex = []
            res = ""
            if p2 and shortest:
                r = rcheck.check(I, P, st, "", ex)
                res = "tie-free" if r["tiefree"] else "ties"
            print("n=%d a=E%d contacts F%d,F%d tie with %s: P2 %s, |P| = %d, shortest walk length %s, P shortest %s, %s, fails-without-hyp %d"
                  % (n, a, b, b2, ("E%d" % tie) if tie else "none", p2, len(P) - 1, (len(W) - 1) if W else None, shortest, res,
                     st["L3.3 C(a) conclusion fails without hypothesis"]))
            if p2 and shortest and ex:
                print("   example:", ex[0])
                print("   walk:", [I.name(x) for x in P])


if __name__ == "__main__":
    main()
