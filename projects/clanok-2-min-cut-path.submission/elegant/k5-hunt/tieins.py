"""Tied copies: insert a copy of a core element (same class, same contacts as the original) at every position of the word; evaluate
(least k over all of Q, number of working k-sets); then run a short steepest descent (cells and ties, tabu) from the best ones.
Usage: tieins.py DESIGN.json SECONDS LOG"""
import itertools
import json
import random
import sys
import time

import kh_core  # noqa: F401  (sets the import path)
from gen import Abs, dump_json
from nbhd import cell_moves, ev, tie_moves


def insert_copy(d, src, p):
    """Copy of core element src inserted before position p."""
    mp = lambda x: x + 1 if x >= p else x
    nd = Abs(d.word[:p] + [d.word[src]] + d.word[p:])
    nd.cls = d.cls[:p] + [d.cls[src]] + d.cls[p:]
    nd.strict = set(d.strict)
    nd.mA = {(mp(x), mp(y)) for x, y in d.mA}
    nd.mB = {(mp(x), mp(y)) for x, y in d.mB}
    s2 = mp(src)
    if d.word[src] == "E":
        nd.mA |= {(p, f) for (e, f) in nd.mA if e == s2}
        nd.mB |= {(f, p) for (f, e) in nd.mB if e == s2}
    else:
        nd.mA |= {(e, p) for (e, f) in nd.mA if f == s2}
        nd.mB |= {(p, e) for (f, e) in nd.mB if f == s2}
    return nd


def key(d):
    return json.dumps(d.to_json(), sort_keys=True)


def main():
    d = Abs.from_json(json.load(open(sys.argv[1], encoding="utf-8")))
    secs, log = float(sys.argv[2]), sys.argv[3]
    lg = open(log, "w", encoding="utf-8")
    t0 = time.time()
    res = []
    r = len(d.word)
    for src in range(r):
        for p in range(r + 1):
            if p in (src, src + 1):
                continue
            nd = insert_copy(d, src, p)
            if any(nd.cls[i] == nd.cls[i + 1] for i in range(len(nd.cls) - 1)):
                continue
            v = ev(nd)
            if v is None:
                continue
            res.append((-v[0], v[1], src, p, nd))
            if v[0] >= 5:
                dump_json(nd, log + ".k5-ins-%d-%d.json" % (src, p), k=v[0])
                print("K5 insertion", src, p, file=lg, flush=True)
    res.sort(key=lambda t: (t[0], t[1]))
    hist = {}
    for t in res:
        hist[(-t[0], t[1])] = hist.get((-t[0], t[1]), 0) + 1
    print("insertions", len(res), "hist", sorted(hist.items(), key=lambda t: (-t[0][0], t[0][1]))[:10], file=lg, flush=True)
    rng = random.Random(1)
    gbest = None
    for t in res[:6]:
        cur, curv = t[4], (-t[0], t[1])
        best, bestv = cur, curv
        tabu = {key(cur)}
        print("descent from insertion src %d pos %d value %s" % (t[2], t[3], curv), file=lg, flush=True)
        t1 = time.time()
        while time.time() - t1 < (secs - (time.time() - t0)) / 3 and time.time() - t0 < secs:
            cands = []
            for mv, d2 in itertools.chain(cell_moves(cur), tie_moves(cur)):
                if key(d2) in tabu:
                    continue
                v = ev(d2)
                if v is None:
                    continue
                if v[0] >= 5:
                    dump_json(d2, log + ".k5.json", k=v[0])
                    print("K5 FOUND", mv, file=lg, flush=True)
                cands.append(((-v[0], v[1]), mv, d2, v))
            if not cands:
                break
            cands.sort(key=lambda c: c[0])
            top = [c for c in cands if c[0] == cands[0][0]]
            sc, mv, cur, curv = rng.choice(top)
            tabu.add(key(cur))
            if (-curv[0], curv[1]) < (-bestv[0], bestv[1]):
                best, bestv = cur, curv
            print("  t %.0f move %s now %s best %s classes %d positions %d" % (time.time() - t0, mv, curv, bestv, len(set(cur.cls)), len(cur.cls)),
                  file=lg, flush=True)
        if gbest is None or (-bestv[0], bestv[1]) < (-gbest[1][0], gbest[1][1]):
            gbest = (best, bestv)
            dump_json(best, log + ".best.json", k=bestv[0], cnt=bestv[1])
        if time.time() - t0 > secs:
            break
    print("end best", gbest[1] if gbest else None, file=lg, flush=True)


if __name__ == "__main__":
    main()
