"""General spoiler padding of a gen.py design, with greedy selection (keep a spoiler only if P stays shortest).

A spoiler is (side, anchor, special):
  side 'L': [u] < s < anchor (a core low); s meets the elements of `special` above and every other incomparable element below.
  side 'H': anchor (a core high) < s < [v]; s meets the elements of `special` below and every other incomparable element above.
Two incomparable spoilers: L-L meet below, H-H meet above, L-H meet above.  All meets by private witnesses.
Families: z(f', f) = ('L', f', {f} + all highs);  g(a', a) = ('H', a', {a} + all lows);
          y(e, e') = ('H', anchor far from e, e', {e, e'}) for highs at distance <= 4;  x(f, f') dual.
Usage: pad2.py DESIGN.json K OUT.json [families=zgyx]
"""
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rect import Rect, Abs  # noqa: E402
from zz_core import Inst  # noqa: E402


def build(d, spoilers):
    I0, P = d.build()
    m0 = I0.m
    kind = list(I0.kind)
    names = list(I0.names)
    ns = len(spoilers)
    m1 = m0 + ns
    up = [I0.UP[x] for x in range(m0)] + [0] * ns
    for i, (nm, side, anc, special) in enumerate(spoilers):
        s = m0 + i
        names.append(nm)
        kind.append(side)
        if side == "L":
            up[s] = (1 << s) | I0.UP[anc]
        else:
            up[s] = 1 << s
            for w in range(m0):
                if I0.UP[w] >> anc & 1:
                    up[w] |= 1 << s
    # bottom elements lie below every spoiler, every spoiler lies below the top elements (fixed 11:10; before this,
    # 'H' spoilers were treated as incomparable with [v] and [u] as incomparable with spoilers, which made invalid edges)
    topold = sum(1 << w for w in range(m0) if kind[w] == "T")
    for b in range(m0):
        if kind[b] == "B":
            up[b] = (1 << m1) - 1
    for i, (nm, side, anc, special) in enumerate(spoilers):
        up[m0 + i] |= topold
    for i, (nm, side, anc, special) in enumerate(spoilers):
        if side != "L":
            continue
        for j, (nm2, side2, anc2, sp2) in enumerate(spoilers):
            if side2 == "H" and I0.UP[anc] >> anc2 & 1:
                up[m0 + i] |= 1 << (m0 + j)
    edges = set(I0.edges)
    ek, en = [], []
    nxt = [m1]

    def new(nm, kd):
        k = nxt[0]
        nxt[0] += 1
        ek.append(kd)
        en.append(nm)
        return k

    for i, (nm, side, anc, special) in enumerate(spoilers):
        s = m0 + i
        for o in range(m1):
            if o == s or up[o] >> s & 1 or up[s] >> o & 1:
                continue
            if m0 <= o < s:
                continue
            if o >= m0:
                side2 = spoilers[o - m0][1]
                above = not (side == "L" and side2 == "L")
            elif side == "L":
                above = o in special
            else:
                above = o not in special
            if above:
                w = new("w", "T")
                edges.add((s, w))
                edges.add((o, w))
            else:
                t = new("t", "B")
                edges.add((t, s))
                edges.add((t, o))
    m = nxt[0]
    kind += ek
    names += en
    ALL = (1 << m) - 1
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
    return I, P


def candidates(d, fams):
    I0, P = d.build()
    core = list(range(2, 2 + len(d.word)))
    pos = {x: i for i, x in enumerate(P)}
    lows = [x for x in core if d.word[x - 2] == "F"]
    highs = [x for x in core if d.word[x - 2] == "E"]
    nm = I0.name
    out = []
    if "z" in fams:
        out += [("z%s_%s" % (nm(fp), nm(f)), "L", fp, frozenset([f] + highs)) for fp in lows for f in lows if f != fp]
    if "g" in fams:
        out += [("g%s_%s" % (nm(ap), nm(a)), "H", ap, frozenset([a] + lows)) for ap in highs for a in highs if a != ap]
    if "y" in fams:
        for e, e2 in itertools.combinations(highs, 2):
            if abs(pos[e] - pos[e2]) <= 4:
                for anc in highs:
                    if anc not in (e, e2):
                        out.append(("y%s_%s^%s" % (nm(e), nm(e2), nm(anc)), "H", anc, frozenset([e, e2])))
    if "x" in fams:
        for f, f2 in itertools.combinations(lows, 2):
            if abs(pos[f] - pos[f2]) <= 4:
                for anc in lows:
                    if anc not in (f, f2):
                        out.append(("x%s_%s^%s" % (nm(f), nm(f2), nm(anc)), "L", anc, frozenset([f, f2])))
    return out


def ok(d, sp):
    I, P = build(d, sp)
    I.validate()  # raises on an invalid instance
    return I.p2() and I.shortest_walk(bound=len(P) - 1, budget=400000) is None


def main():
    d = Abs.from_json(json.load(open(sys.argv[1], encoding="utf-8")))
    K = int(sys.argv[2])
    fams = sys.argv[4] if len(sys.argv) > 4 else "zgyx"
    keep = []
    for c in candidates(d, fams):
        if ok(d, keep + [c]):
            keep.append(c)
            print("kept", c[0], flush=True)
        else:
            print("rejected", c[0], flush=True)
    I, P = build(d, keep)
    R = Rect(I, P)
    core = list(range(2, 2 + len(d.word)))
    print("final m", I.m, "spoilers", len(keep), flush=True)
    res = None
    for k in range(1, K + 1):
        good = [X for X in itertools.combinations(core, k) if R.separates(X)]
        print("k", k, "core separating sets", len(good), [" ".join(I.name(x) for x in X) for X in good[:20]], flush=True)
        if good:
            res = k
            break
    json.dump(dict(design=sys.argv[1], keep=[[c[0], c[1], c[2], sorted(c[3])] for c in keep], k=res), open(sys.argv[3], "w"))


if __name__ == "__main__":
    main()
