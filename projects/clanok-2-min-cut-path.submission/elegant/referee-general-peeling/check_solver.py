"""Cross-check of the exact solver of checks/zz_core.py on small random instances with an own BFS without dominance.

Usage: check_solver.py SEED N
State: (element, label, up-closure of the highs, down-closure of the lows).  A new high y needs y outside the down-closure of
the lows; a new low z needs z outside the up-closure of the highs; this is exactly validity of the walk built so far.
"""
import os
import random
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "checks")))
from zz_core import Inst, bits  # noqa: E402


def own_shortest(m, UP, edges, u, v):
    DN = [0] * m
    for x in range(m):
        for y in bits(UP[x]):
            DN[y] |= 1 << x
    hi = [0] * m
    lo = [0] * m
    for a, b in edges:
        hi[a] |= 1 << b
        lo[b] |= 1 << a
    start = (u, 0, 0, DN[u])
    seen = {start}
    cur = [start]
    k = 0
    while cur:
        for (x, h, U, L) in cur:
            if x == v and h == 1:
                return k
        k += 1
        nxt = []
        for (x, h, U, L) in cur:
            if h == 0:
                for y in bits(hi[x]):
                    if L >> y & 1:
                        continue
                    s = (y, 1, U | UP[y], L)
                    if s not in seen:
                        seen.add(s)
                        nxt.append(s)
            else:
                for z in bits(lo[x]):
                    if U >> z & 1:
                        continue
                    s = (z, 0, U, L | DN[z])
                    if s not in seen:
                        seen.add(s)
                        nxt.append(s)
        cur = nxt
    return None


def rand_inst(rng, m):
    u, v = 0, m - 1
    rel = set()
    mids = list(range(1, m - 1))
    for x in mids:
        for y in mids:
            if x != y and rng.random() < 0.15:
                rel.add((x, y))
    changed = True
    while changed:
        changed = False
        for (x, y) in list(rel):
            for (y2, z) in list(rel):
                if y == y2 and x != z and (x, z) not in rel:
                    rel.add((x, z))
                    changed = True
    UP = [0] * m
    UP[u] = (1 << m) - 1
    UP[v] = 1 << v
    for x in mids:
        UP[x] = (1 << x) | (1 << v) | sum(1 << y for y in mids if (x, y) in rel)
    I0 = Inst(m, UP, [], u, v)
    pairs = [(a, b) for a in range(m) for b in range(m) if I0.lt(a, b)]
    p = rng.random() * 0.5
    E = [pr for pr in pairs if rng.random() < p]
    return Inst(m, UP, E, u, v)


def main():
    seed, n = int(sys.argv[1]), int(sys.argv[2])
    rng = random.Random(seed)
    st = Counter()
    for _ in range(n):
        I = rand_inst(rng, rng.randint(5, 10))
        S = I.shortest_walk()
        a = None if S is None else len(S) - 1
        b = own_shortest(I.m, I.UP, I.edges, I.u, I.v)
        st["P2 %s" % I.p2()] += 1
        st["length %s" % a] += 1
        if a != b:
            st["MISMATCH"] += 1
    for k in sorted(st, key=str):
        print(k, st[k])


if __name__ == "__main__":
    main()
