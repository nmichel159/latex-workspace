"""Annealing for the DISTINCT-element measure (core elements only, all walks, lattice closure as in distinct.py).
k = least number of distinct core elements whose atom lattice holds a connecting down-set; cnt = number of k-sets that work.
Score = 1000 k + 100 (9 - min(9, cnt)) + min(nb, na).  Restarts from the best design.  Designs with k >= 4 are saved.
Usage: sa3.py SEED SECONDS RMAX LOG START.json
"""
import itertools
import json
import math
import random
import sys
import time

from gen import Abs, dump_json, mutate
from sa import structural


def dist_k(I, nb_core, kmax=5, cap=20000):
    m, ALL, u, v = I.m, I.ALL, I.u, I.v
    elts = list(range(2, 2 + nb_core))
    one = {x: [I.DN[x], ALL & ~I.UP[x], I.DSTR[x], ALL & ~I.USTR[x], I.EP(x), I.FR(x, x), I.ER(x, x)] for x in elts}
    cache = {}

    def conn(val):
        r = cache.get(val)
        if r is None:
            r = bool(val >> u & 1) and not (val >> v & 1) and I.connected_in_GD(val)
            cache[val] = r
        return r

    for k in range(1, kmax + 1):
        cnt = 0
        for X in itertools.combinations(elts, k):
            V = set()
            for x in X:
                V.update(one[x])
            for x, y in itertools.combinations(X, 2):
                V.add(I.FR(x, y))
                V.add(I.ER(x, y))
            frontier = list(V)
            while frontier and len(V) < cap:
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
                cnt += 1
                if cnt >= 9:
                    break
        if cnt:
            return k, cnt
    return kmax + 1, 0


def evaluate3(d, budget=60000):
    I, P = d.build()
    if not I.p2():
        return None
    try:
        if I.shortest_walk(bound=len(P) - 1, budget=budget) is not None:
            return None
    except Exception:
        return None
    k, cnt = dist_k(I, len(d.word))
    nb = sum(1 for c in d.word if c == "F")
    na = len(d.word) - nb
    s = 1000 * k + 100 * (9 - min(9, cnt)) + min(nb, na)
    if min(nb, na) <= k:          # k is then the trivial bound min(|B_P|, |A_P|): no interest
        s -= 1500
    return dict(k=k, cnt=cnt, nb=nb, na=na, m=I.m, q=len(P) - 1, s=s)


def main():
    seed, secs, rmax, log, start = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]
    rng = random.Random(seed)
    t0 = time.time()
    bestd = Abs.from_json(json.load(open(start, encoding="utf-8")))
    best = evaluate3(bestd)
    lg = open(log, "w", encoding="utf-8")
    print("start", best, file=lg, flush=True)
    hist = {}
    iters = 0
    while time.time() - t0 < secs:
        cur, curev = bestd.copy(), best
        T = 150.0
        stall = 0
        while time.time() - t0 < secs and stall < 1500:
            iters += 1
            T = max(10.0, T * 0.998)
            if rng.random() < 0.15:
                d2 = structural(cur, rng)
                if d2 is None or len(d2.word) > rmax:
                    continue
            else:
                d2 = cur.copy()
                for _ in range(rng.choice([1, 1, 2, 3])):
                    mutate(d2, rng)
            ev2 = evaluate3(d2)
            if ev2 is None:
                stall += 1
                continue
            hist[ev2["k"]] = hist.get(ev2["k"], 0) + 1
            dl = ev2["s"] - curev["s"]
            if dl >= 0 or rng.random() < math.exp(dl / T):
                cur, curev = d2, ev2
            if ev2["s"] > best["s"]:
                best, bestd = ev2, d2.copy()
                stall = 0
                print("t %.0f it %d best" % (time.time() - t0, iters), best, "word", "".join(bestd.word), "classes", len(set(bestd.cls)),
                      file=lg, flush=True)
                dump_json(bestd, log + ".best.json", **best)
                if best["k"] >= 4:
                    dump_json(bestd, log + ".k%d.json" % best["k"], **best)
            else:
                stall += 1
        print("t %.0f restart it %d hist %s" % (time.time() - t0, iters, sorted(hist.items())), file=lg, flush=True)
    print("end it", iters, "hist", sorted(hist.items()), file=lg, flush=True)


if __name__ == "__main__":
    main()
