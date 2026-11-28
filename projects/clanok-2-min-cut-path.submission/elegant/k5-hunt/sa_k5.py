"""Annealing for a design that needs 5 distinct elements (all walks, all of Q up to equivalent elements), with the exact frontier test of kh_core.
Measure: k = least size of a working set of representatives of Q (k <= 4 searched), cnt = number of working k-sets (uncapped).
Score (higher is harder) = 1000 k - cnt + small bonus for size.  P need not be shortest (the measure is a property of the instance);
P is a valid walk by construction, P2 is checked.  A design with no working 4-set is saved as LOG.k5.json at once.
Usage: sa_k5.py SEED SECONDS NMIN NMAX LOG START.json|rand[:n[:tiep]] [SHORT=0] [SCORE=count|frac|soft]
soft: 1000 k - cnt - 0.05 n1 - 0.005 n2, n1 (n2) = number of 4-sets that leave one (two) pairs uncovered
frac: score 1000 k - 1000 cnt / C(reps, k), which does not favour small designs.
"""
import json
import math
import random
import sys
import time

import kh_core
from gen import Abs, dump_json, mutate
from sa import structural


def rand_block(rng, n, ptie=0.0, pstrict=0.15):
    d = Abs("F" * n + "E" * n)
    for e in d.E():
        for f in d.F():
            if rng.random() < pstrict:
                d.strict.add((d.cls[f], d.cls[e]))
            elif rng.random() < 0.5:
                d.mA.add((e, f))
            else:
                d.mB.add((f, e))
    for _ in range(int(ptie * n)):
        mutate_tie(d, rng)
    return d


def mutate_tie(d, rng):
    t = rng.choice("EF")
    xs = d.E() if t == "E" else d.F()
    if len(xs) < 2:
        return
    x, y = rng.sample(xs, 2)
    if d.cls[x] == d.cls[y]:
        return
    d.tie(x, y)
    for e in d.E():
        for f in d.F():
            if not d.is_strict(f, e) and (e, f) not in d.mA and (f, e) not in d.mB:
                d.mA.add((e, f)) if rng.random() < 0.5 else d.mB.add((f, e))


def untie(d, rng):
    """Give one core element a class of its own (copy the strict pairs of its old class)."""
    p = rng.randrange(len(d.word))
    c = d.cls[p]
    if d.cls.count(c) < 2:
        return
    nc = 1 + max(list(d.cls) + [x for pr in d.strict for x in pr])
    d.cls[p] = nc
    add = set()
    for x, y in d.strict:
        if x == c:
            add.add((nc, y))
        if y == c:
            add.add((x, nc))
    d.strict |= add


def evaluate(d, short=False, budget=200000, frac=False, soft=False):
    I, P = d.build()
    if not I.p2() or not I.is_valid_walk(P):
        return None
    if short:
        try:
            if I.shortest_walk(bound=len(P) - 1, budget=60000) is not None:
                return None
        except Exception:
            return None
    try:
        T = kh_core.Tester(I, budget=budget)
    except kh_core.Budget:
        return None
    if not T.need:
        return None
    reps = kh_core.all_reps(T)
    k, cnt = T.least(reps, 4)
    nb = len(set(d.cls[p] for p in d.F()))
    na = len(set(d.cls[p] for p in d.E()))
    n1 = n2 = 0
    if soft and k == 4:
        n0, n1, n2 = T.count_soft(reps, 4)
    if frac:
        s = 1000 * k - 1000.0 * cnt / math.comb(len(reps), k) + 0.1 * min(nb, na)
    else:
        s = 1000 * k - cnt + 0.1 * min(nb, na) - 0.05 * n1 - 0.005 * n2
    if min(nb, na) <= k and k <= 4:
        s -= 2000
    return dict(k=k, cnt=cnt, n1=n1, n2=n2, nb=nb, na=na, m=I.m, q=len(P) - 1, nf=len(T.need), reps=len(reps), s=s)


def main():
    seed, secs, nmin, nmax, log, start = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6]
    short = len(sys.argv) > 7 and sys.argv[7] == "1"
    frac = len(sys.argv) > 8 and sys.argv[8] == "frac"
    soft = len(sys.argv) > 8 and sys.argv[8] == "soft"
    rng = random.Random(seed)
    t0 = time.time()
    lg = open(log, "w", encoding="utf-8")
    if start.startswith("rand"):
        parts = start.split(":")
        n = int(parts[1]) if len(parts) > 1 else nmin
        ptie = float(parts[2]) if len(parts) > 2 else 0.0
        while True:
            bestd = rand_block(rng, n, ptie)
            best = evaluate(bestd, short, frac=frac, soft=soft)
            if best is not None:
                break
    else:
        bestd = Abs.from_json(json.load(open(start, encoding="utf-8")))
        best = evaluate(bestd, short, frac=frac, soft=soft)
    print("start", best, file=lg, flush=True)
    hist = {}
    iters = 0
    nval = 0
    while time.time() - t0 < secs:
        cur, curev = bestd.copy(), best
        T = 30.0
        stall = 0
        while time.time() - t0 < secs and stall < 3000:
            iters += 1
            T = max(2.0, T * 0.999)
            r = rng.random()
            if r < 0.10:
                d2 = structural(cur, rng)
                if d2 is None:
                    continue
                nF = len(d2.F())
                nE = len(d2.E())
                if min(nF, nE) < nmin or max(nF, nE) > nmax:
                    continue
            elif r < 0.16:
                d2 = cur.copy()
                mutate_tie(d2, rng)
            elif r < 0.20:
                d2 = cur.copy()
                untie(d2, rng)
            else:
                d2 = cur.copy()
                for _ in range(rng.choice([1, 1, 2, 3])):
                    mutate(d2, rng)
            try:
                ev2 = evaluate(d2, short, frac=frac, soft=soft)
            except Exception as ex:  # keep running, record
                print("error", repr(ex), file=lg, flush=True)
                ev2 = None
            if ev2 is None:
                stall += 1
                continue
            nval += 1
            hist[ev2["k"]] = hist.get(ev2["k"], 0) + 1
            if ev2["k"] >= 5:
                dump_json(d2, log + ".k5-%d.json" % iters, **ev2)
                print("K5 FOUND t %.0f it %d" % (time.time() - t0, iters), ev2, file=lg, flush=True)
            dl = ev2["s"] - curev["s"]
            if dl >= 0 or rng.random() < math.exp(dl / T):
                cur, curev = d2, ev2
            if ev2["s"] > best["s"]:
                best, bestd = ev2, d2.copy()
                stall = 0
                print("t %.0f it %d best" % (time.time() - t0, iters), best, "word", "".join(bestd.word), "classes", len(set(bestd.cls)),
                      file=lg, flush=True)
                dump_json(bestd, log + ".best.json", **best)
            else:
                stall += 1
        print("t %.0f restart it %d valid %d hist %s best %s" % (time.time() - t0, iters, nval, sorted(hist.items()), best), file=lg, flush=True)
    print("end it", iters, "valid", nval, "hist", sorted(hist.items()), "best", best, file=lg, flush=True)


if __name__ == "__main__":
    main()
