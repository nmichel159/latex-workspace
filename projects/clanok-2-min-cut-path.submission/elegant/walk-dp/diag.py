"""Why does CL2 pass a no-instance?  For each saved instance: alive nodes after CL2, a shortest alive path, its conflicts (positions, distance),
and the 'conflict-free reach': the longest prefix of BFS layers reachable without any conflict among nodes forced so far is not computed; instead
we count how many distinct conflicts the shortest alive paths of increasing length carry (CEGAR-style: forbid one node of a conflict and retry).

Usage: diag.py FILE IDX [IDX ...]
"""
import json
import sys

from wd import Inst, bits
from closure import Graph, bfs_walk
from closure2 import CL2


def load(d):
    return Inst(d["m"], [int(x, 16) for x in d["up"]], [tuple(e) for e in d["edges"]], d["u"], d["v"])


def conflicts_on(I, w):
    lows = [(i, x) for i, x in enumerate(w) if i % 2 == 0]
    highs = [(i, x) for i, x in enumerate(w) if i % 2 == 1]
    out = []
    for i, h in highs:
        for j, l in lows:
            if I.UP[h] >> l & 1:
                out.append((abs(i - j), i, h, j, l))
    return sorted(out)


def main():
    data = json.load(open(sys.argv[1]))
    for idx in map(int, sys.argv[2:]):
        d = data[idx]
        I = load(d)
        c = CL2(I)
        AL, AH = c.fixpoint()
        G = Graph(I)
        w = bfs_walk(G, AL, AH)
        print("instance", idx, d["fam"], "m", I.m, "alive lows", bin(AL).count("1"), "alive highs", bin(AH).count("1"),
              "shortest alive path length", len(w) - 1)
        cf = conflicts_on(I, w)
        print("  conflicts on it (dist, pos high, high, pos low, low):", cf[:12], "... total", len(cf))
        # distribution of conflict distances over 30 random alive paths: forbid a random conflicting node and retry
        import random
        rng = random.Random(idx)
        dists = []
        for _ in range(30):
            L, H = AL, AH
            w = bfs_walk(G, L, H)
            for _k in range(40):
                if w is None:
                    break
                cf = conflicts_on(I, w)
                if not cf:
                    print("  CONFLICT-FREE ALIVE PATH FOUND (bug: instance is yes?)", w)
                    break
                dmin = cf[0][0]
                dists.append(dmin)
                _, i, h, j, l = rng.choice(cf)
                if rng.random() < 0.5:
                    H &= ~(1 << h)
                else:
                    L &= ~(1 << l)
                w = bfs_walk(G, L, H)
        from collections import Counter
        print("  min conflict distance on sampled alive paths:", sorted(Counter(dists).items()))


if __name__ == "__main__":
    main()
