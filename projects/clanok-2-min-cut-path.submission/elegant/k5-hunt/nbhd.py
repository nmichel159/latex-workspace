"""Exhaustive neighbourhood of a design: every cell set to A, B or AB (non-strict) or made strict, every tie of two core elements of one
type, every insertion of one core element at every place with every row/column pattern in {A, B} (only for small designs: off by default).
Evaluates (least k over all of Q, number of working k-sets) and prints the best moves; saves any design with k >= 5.
Usage: nbhd.py DESIGN.json OUT_PREFIX [DEPTH=1]"""
import itertools
import json
import sys

import kh_core
from gen import Abs, dump_json


def ev(d):
    I, P = d.build()
    if not I.p2() or not I.is_valid_walk(P):
        return None
    try:
        T = kh_core.Tester(I, budget=200000)
    except kh_core.Budget:
        return None
    if not T.need:
        return None
    reps = kh_core.all_reps(T)
    k, cnt = T.least(reps, 4)
    return k, cnt


def cell_moves(d):
    for e in d.E():
        for f in d.F():
            for t in ("A", "B", "AB", "s"):
                d2 = d.copy()
                d2.mA.discard((e, f))
                d2.mB.discard((f, e))
                key = (d2.cls[f], d2.cls[e])
                if t == "s":
                    d2.strict.add(key)
                else:
                    d2.strict.discard(key)
                    if "A" in t:
                        d2.mA.add((e, f))
                    if "B" in t:
                        d2.mB.add((f, e))
                    # other cells of the same class pair lose strictness: give them a contact if they have none
                    for x in d2.F():
                        for y in d2.E():
                            if d2.cls[x] == key[0] and d2.cls[y] == key[1] and (y, x) not in d2.mA and (x, y) not in d2.mB:
                                d2.mA.add((y, x))
                yield ("cell", f, e, t), d2


def tie_moves(d):
    for typ in "EF":
        xs = d.E() if typ == "E" else d.F()
        for x, y in itertools.combinations(xs, 2):
            if d.cls[x] == d.cls[y]:
                continue
            d2 = d.copy()
            d2.tie(x, y)
            for e in d2.E():
                for f in d2.F():
                    if not d2.is_strict(f, e) and (e, f) not in d2.mA and (f, e) not in d2.mB:
                        d2.mA.add((e, f))
            yield ("tie", x, y), d2


def main():
    d = Abs.from_json(json.load(open(sys.argv[1], encoding="utf-8")))
    out = sys.argv[2]
    base = ev(d)
    print("base", base, flush=True)
    res = []
    for mv, d2 in itertools.chain(cell_moves(d), tie_moves(d)):
        r = ev(d2)
        if r is None:
            continue
        res.append((r, mv))
        if r[0] >= 5:
            dump_json(d2, "%s-k5-%s.json" % (out, "-".join(map(str, mv))), k=r[0])
            print("K5", mv, flush=True)
    res.sort(key=lambda t: (-t[0][0], t[0][1]))
    hist = {}
    for r, mv in res:
        hist[r] = hist.get(r, 0) + 1
    print("moves", len(res), "hist (k, cnt) -> number", sorted(hist.items(), key=lambda t: (-t[0][0], t[0][1]))[:12], flush=True)
    for r, mv in res[:10]:
        print(" ", r, mv)


if __name__ == "__main__":
    main()
