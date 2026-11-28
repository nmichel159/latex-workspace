"""Do the identity conflicts alone explain the saved no-instances?  On the CL2-alive double cover, search for an s-t path that never uses
both labels of one element (a simple zigzag path), ignoring the conflicts between distinct elements.  DFS with a step budget, neighbours
ordered by distance to t.  Found: the conflicts between distinct elements on it are printed.  Exhausted: no such path (identity alone suffices).

Usage: ident.py FILE STEPS IDX [IDX ...]
"""
import json
import sys

from wd import Inst, bits
from closure2 import CL2

sys.setrecursionlimit(100000)


def load(d):
    return Inst(d["m"], [int(x, 16) for x in d["up"]], [tuple(e) for e in d["edges"]], d["u"], d["v"])


def nbrs(I, n, AL, AH):
    x = n >> 1
    if n & 1:
        return [2 * y for y in bits(I.LO[x] & AL)]
    return [2 * y + 1 for y in bits(I.HI[x] & AH)]


def dist_to_t(I, AL, AH, t):
    d = {t: 0}
    cur = [t]
    k = 0
    while cur:
        k += 1
        nxt = []
        for n in cur:
            for p in nbrs(I, n, AL, AH):
                if p not in d:
                    d[p] = k
                    nxt.append(p)
        cur = nxt
    return d


def search(I, AL, AH, steps):
    s, t = 2 * I.u, 2 * I.v + 1
    dist = dist_to_t(I, AL, AH, t)
    used = set()
    path = []
    cnt = [0]

    def rec(n):
        cnt[0] += 1
        if cnt[0] > steps:
            raise TimeoutError()
        if n == t:
            return True
        for p in sorted(nbrs(I, n, AL, AH), key=lambda q: dist.get(q, 10 ** 9)):
            if p not in dist or (p >> 1) in used:
                continue
            used.add(p >> 1)
            path.append(p)
            if rec(p):
                return True
            path.pop()
            used.discard(p >> 1)
        return False

    used.add(I.u)
    path.append(s)
    ok = rec(s)
    return ok, [q >> 1 for q in path], cnt[0]


def main():
    data = json.load(open(sys.argv[1]))
    steps = int(sys.argv[2])
    for idx in map(int, sys.argv[3:]):
        d = data[idx]
        I = load(d)
        AL, AH = CL2(I).fixpoint()
        try:
            ok, w, c = search(I, AL, AH, steps)
        except TimeoutError:
            print(idx, d["fam"], "budget exhausted", flush=True)
            continue
        if not ok:
            print(idx, d["fam"], "NO simple zigzag path in the alive part (identity conflicts alone suffice), steps", c, flush=True)
            continue
        cf = []
        for i in range(1, len(w), 2):
            for j in range(0, len(w), 2):
                if I.UP[w[i]] >> w[j] & 1:
                    cf.append((abs(i - j), i, w[i], j, w[j]))
        cf.sort()
        print(idx, d["fam"], "simple zigzag path, length", len(w) - 1, "steps", c, "conflicts (dist, i, high, j, low):", cf[:8], "total", len(cf), flush=True)


if __name__ == "__main__":
    main()
