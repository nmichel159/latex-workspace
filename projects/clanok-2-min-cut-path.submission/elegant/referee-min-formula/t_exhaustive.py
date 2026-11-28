"""Exhaustive small instances: every preorder on m elements with u = 0 below all and v = 1 above all and u < v (one representative per
isomorphism class of the order, permuting the other elements), every set R of strict pairs; P2 asserted; for every yes-instance every
shortest valid walk (up to CAP of them, both directions) is checked by rcheck.check.
Usage: t_exhaustive.py MMAX LOG [CAP=30]
"""
import itertools
import sys
import time
from collections import Counter

import rcheck
from rcheck import Inst, Fail


def preorders(m):
    """Labeled preorders as lists of up-masks, one per isomorphism class of the middle elements."""
    mid = list(range(2, m))
    free = []
    for x in mid:
        for y in mid:
            if x != y:
                free.append((x, y))
        free.append((x, 0))
        free.append((1, x))
    seen = set()
    out = []
    for bitsv in range(1 << len(free)):
        up = [1 << x for x in range(m)]
        for x in range(m):
            up[0] |= 1 << x
            up[x] |= 1 << 1
        for i, (x, y) in enumerate(free):
            if bitsv >> i & 1:
                up[x] |= 1 << y
        ok = True
        for x in range(m):
            for y in range(m):
                if up[x] >> y & 1 and up[y] & ~up[x]:
                    ok = False
                    break
            if not ok:
                break
        if not ok or up[1] >> 0 & 1:
            continue
        rel = frozenset((x, y) for x in range(m) for y in range(m) if up[x] >> y & 1)
        if rel in seen:
            continue
        for perm in itertools.permutations(mid):
            mp = {0: 0, 1: 1}
            mp.update(dict(zip(mid, perm)))
            seen.add(frozenset((mp[x], mp[y]) for x, y in rel))
        out.append(up)
    return out


def main():
    mmax, logf = int(sys.argv[1]), sys.argv[2]
    cap = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    st = Counter()
    t0 = time.time()
    for m in range(3, mmax + 1):
        pos_ = preorders(m)
        st["m=%d preorders (up to iso)" % m] = len(pos_)
        for up in pos_:
            strict = [(x, y) for x in range(m) for y in range(m) if up[x] >> y & 1 and not up[y] >> x & 1]
            for es in range(1 << len(strict)):
                edges = [strict[i] for i in range(len(strict)) if es >> i & 1]
                I = Inst(m, up, edges, 0, 1)
                if not I.p2():
                    continue
                st["m=%d instances with P2" % m] += 1
                W = I.shortest_walk()
                if W is None:
                    continue
                st["m=%d yes-instances" % m] += 1
                walks = I.all_shortest(len(W) - 1, cap=cap)
                if W not in walks:
                    walks.append(W)
                for P in walks:
                    for PP in (P, P[::-1]):
                        try:
                            rcheck.check(I, PP, st, "m=%d " % m)
                        except Fail as e:
                            st["FAIL"] += 1
                            print("FAIL", m, up, edges, PP, e)
                            raise
        with open(logf, "w", encoding="utf-8") as lg:
            print("time", round(time.time() - t0, 1), file=lg)
            for k in sorted(st):
                print(k, st[k], file=lg)
    with open(logf, "w", encoding="utf-8") as lg:
        print("done, time", round(time.time() - t0, 1), file=lg)
        for k in sorted(st):
            print(k, st[k], file=lg)


if __name__ == "__main__":
    main()
