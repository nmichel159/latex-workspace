"""Spoiler padding of a planted design (min-formula/gen.py) to break the non-guaranteed rectangles of single-element atoms.

z-spoiler z(f', f) for core lows f' != f:  [u] < z < f' (up z = {z} cup up f'); z meets f above and every core high above
(private witnesses tied with v), and meets every other incomparable element below (private witnesses tied with u).
It removes f' from EP(f), ER(f, f), ER(e, e'), ER(f, e) whenever z is the witness of the failure.
g-spoiler g(a', a) for core highs a' != a (dual, option 'dual'):  a' < g < [v]; g meets a below and every core low below,
every other incomparable element above.
Usage: pad.py DESIGN.json MODE [K]   MODE = z | zg ; K = largest set size for the separation test over core elements.
"""
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rect import Rect, Abs  # noqa: E402
from zz_core import Inst, bits  # noqa: E402


def pad(d, mode="z", pairs=None):
    I0, P = d.build()
    m0 = I0.m
    kind = list(I0.kind)
    names = list(I0.names)
    core = list(range(2, 2 + len(d.word)))
    lows = [x for x in core if d.word[x - 2] == "F"]
    highs = [x for x in core if d.word[x - 2] == "E"]
    # spoilers
    spec = []  # (name, type, anchor, target)
    if "z" in mode:
        for fp in lows:
            for f in lows:
                if f != fp and (pairs is None or (fp, f) in pairs):
                    spec.append(("z%s_%s" % (names[fp], names[f]), "z", fp, f))
    if "g" in mode:
        for ap in highs:
            for a in highs:
                if a != ap and (pairs is None or (ap, a) in pairs):
                    spec.append(("g%s_%s" % (names[ap], names[a]), "g", ap, a))
    nsp = len(spec)
    sp = list(range(m0, m0 + nsp))
    for nm, t, x, y in spec:
        names.append(nm)
        kind.append(t)
    m1 = m0 + nsp
    # order among old + spoilers (masks over m1 bits); T-witnesses added later get included via TOP
    up = [I0.UP[x] for x in range(m0)] + [0] * nsp
    for i, (nm, t, x, y) in enumerate(spec):
        s = m0 + i
        if t == "z":
            up[s] = (1 << s) | I0.UP[x]
            for b in range(m0):
                if kind[b] == "B":
                    up[b] |= 1 << s
        else:
            up[s] = (1 << s)
            for w in range(m0):
                if kind[w] == "T":
                    up[s] |= 1 << w
            for w in range(m0):
                if I0.UP[w] >> x & 1:
                    up[w] |= 1 << s
        # z below f': things below z are only bottom elements (already handled); things above g: top elements
    # z < g whenever z <= anchor(z) <= anchor(g)
    for i, (nm, t, x, y) in enumerate(spec):
        if t != "z":
            continue
        for j, (nm2, t2, x2, y2) in enumerate(spec):
            if t2 == "g" and I0.UP[x] >> x2 & 1:
                up[m0 + i] |= 1 << (m0 + j)
    for b in range(m0):
        if kind[b] == "B":
            up[b] = (1 << m1) - 1
    # witnesses
    edges = set(I0.edges)
    extra_kind = []
    extra_names = []
    nxt = [m1]

    def new(nm, kd):
        k = nxt[0]
        nxt[0] += 1
        extra_kind.append(kd)
        extra_names.append(nm)
        return k

    def leq(x, y):
        return bool(up[x] >> y & 1)

    meets = []
    for i, (nm, t, x, y) in enumerate(spec):
        s = m0 + i
        for o in list(range(m1)):
            if o == s or leq(o, s) or leq(s, o):
                continue
            if o >= m0 and o < s:
                continue  # pair handled from the other side
            if t == "z" and os.environ.get("ZHIGHS", "above") == "below":
                above = (o == y)
            elif t == "z":
                above = (o == y) or (o in highs)
            elif os.environ.get("GLOWS", "below") == "above":
                above = not (o == y)
            else:
                above = not ((o == y) or (o in lows))
            if o >= m0 and spec[o - m0][1] != t:
                # z versus g (incomparable): z meets g above (z low-like, g high-like): choose 'above'
                above = True
            meets.append((s, o, above))
    for s, o, above in meets:
        if above:
            w = new("w%s|%s" % (names[s], names[o]), "T")
            edges.add((s, w))
            edges.add((o, w))
        else:
            z = new("t%s|%s" % (names[s], names[o]), "B")
            edges.add((z, s))
            edges.add((z, o))
    m = nxt[0]
    ALL = (1 << m) - 1
    kind += extra_kind
    names += extra_names
    Tm = sum(1 << x for x in range(m) if kind[x] == "T")
    UP = []
    for x in range(m):
        if kind[x] == "B":
            UP.append(ALL)
        elif kind[x] == "T":
            UP.append(Tm)
        else:
            UP.append(up[x] | Tm)
    I = Inst(m, UP, edges, I0.u, I0.v, names)
    I.kind = kind
    return I, P, core, sp


def separating_sets(I, P, elts, K):
    R = Rect(I, P)
    for k in range(1, K + 1):
        good = [X for X in itertools.combinations(elts, k) if R.separates(X)]
        if good:
            return k, good
    return None, []


def main():
    d = Abs.from_json(json.load(open(sys.argv[1], encoding="utf-8")))
    mode = sys.argv[2]
    K = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    I, P, core, sp = pad(d, mode)
    print("m", I.m, "spoilers", len(sp), "q", len(P) - 1)
    try:
        I.validate()
        print("validate ok")
    except Exception as ex:
        print("validate FAILS", ex)
        return
    print("p2", I.p2())
    W = I.shortest_walk(bound=len(P) - 1, budget=400000)
    print("shortest", W is None, "" if W is None else " ".join(I.name(x) for x in W))
    if W is not None:
        return
    k, good = separating_sets(I, P, core, K)
    print("core elements: least k", k, "sets", len(good), [" ".join(I.name(x) for x in X) for X in good[:15]])


if __name__ == "__main__":
    main()
