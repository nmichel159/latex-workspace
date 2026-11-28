"""Random tied block designs: c classes per side, each class at r positions (layout 'rep' = X1..Xc X1..Xc ..., or 'rand' = random order),
random contacts (A with probability pA, else B), strict pairs with probability ps.  Prints the histogram of the least k (all of Q, kh_core)
and saves designs with k >= 4.  Usage: t_tied.py SEED N C R LAYOUT PA PS OUTPREFIX"""
import json
import random
import sys
import time

import kh_core
from gen import Abs, dump_json


def rand_tied(rng, c, r, layout, pA, ps):
    seqF = [i for _ in range(r) for i in range(c)]
    seqE = [i for _ in range(r) for i in range(c)]
    if layout == "rand":
        rng.shuffle(seqF)
        rng.shuffle(seqE)
    word = "F" * len(seqF) + "E" * len(seqE)
    d = Abs(word)
    d.cls = [x for x in seqF] + [c + x for x in seqE]
    # adjacent equal classes would make a walk step x -> x: avoid
    for i in range(len(d.cls) - 1):
        if d.cls[i] == d.cls[i + 1]:
            return None
    for f in range(c):
        for e in range(c, 2 * c):
            if rng.random() < ps:
                d.strict.add((f, e))
    for e in d.E():
        for f in d.F():
            if d.is_strict(f, e):
                continue
            if rng.random() < pA:
                d.mA.add((e, f))
            else:
                d.mB.add((f, e))
    return d


def main():
    seed, N, c, r, layout, pA, ps, out = (int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5],
                                          float(sys.argv[6]), float(sys.argv[7]), sys.argv[8])
    rng = random.Random(seed)
    hist = {}
    t0 = time.time()
    saved = 0
    for it in range(N):
        d = rand_tied(rng, c, r, layout, pA, ps)
        if d is None:
            continue
        I, P = d.build()
        if not I.p2():
            hist["nop2"] = hist.get("nop2", 0) + 1
            continue
        try:
            T = kh_core.Tester(I, budget=300000)
        except kh_core.Budget:
            hist["budget"] = hist.get("budget", 0) + 1
            continue
        reps = kh_core.all_reps(T)
        k, cnt = T.least(reps, 4)
        hist[k] = hist.get(k, 0) + 1
        if k >= 4:
            saved += 1
            dump_json(d, "%s-%d-k%d.json" % (out, it, k), k=k, cnt=cnt, nf=len(T.need))
            print("it", it, "k", k, "cnt", cnt, "nf", len(T.need), "m", I.m, flush=True)
    print("hist", sorted(hist.items(), key=str), "t %.1f" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
