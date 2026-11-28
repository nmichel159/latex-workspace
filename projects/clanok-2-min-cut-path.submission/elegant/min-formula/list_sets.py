"""List every k-set of core elements whose atom lattice holds a connecting down-set.  Usage: list_sets.py DESIGN.json K"""
import itertools
import json
import sys

from gen import Abs

d = Abs.from_json(json.load(open(sys.argv[1], encoding="utf-8")))
k = int(sys.argv[2])
I, P = d.build()
ALL, u, v = I.ALL, I.u, I.v
elts = list(range(2, 2 + len(d.word)))
one = {x: [I.DN[x], ALL & ~I.UP[x], I.DSTR[x], ALL & ~I.USTR[x], I.EP(x), I.FR(x, x), I.ER(x, x)] for x in elts}
cache = {}


def conn(val):
    r = cache.get(val)
    if r is None:
        r = bool(val >> u & 1) and not (val >> v & 1) and I.connected_in_GD(val)
        cache[val] = r
    return r


for X in itertools.combinations(elts, k):
    V = set()
    for x in X:
        V.update(one[x])
    for x, y in itertools.combinations(X, 2):
        V.add(I.FR(x, y))
        V.add(I.ER(x, y))
    frontier = list(V)
    while frontier:
        new = []
        Vl = list(V)
        for a in frontier:
            for b in Vl:
                for c in (a | b, a & b):
                    if c not in V:
                        V.add(c)
                        new.append(c)
        frontier = new
    if any(conn(val) for val in V):
        print(" ".join(I.name(x) for x in X))
