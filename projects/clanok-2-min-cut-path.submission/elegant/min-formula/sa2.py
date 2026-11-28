"""Annealing that climbs: every restart begins from the best design so far, and the score rewards growth of min(|B_P|, |A_P|)
(the trivial bound on the least formula).  Score = 1000 * free cost + 10 * min(nb, na) + pureF + pureE.
Usage: sa2.py SEED SECONDS RMAX LOG START.json
"""
import json
import math
import random
import sys
import time

from gen import Abs, dump_json, mutate
from sa import evaluate, structural


def score(ev):
    return 1000 * ev["cost"] + 10 * min(ev["nb"], ev["na"]) + ev["pf"] + ev["pe"]


def main():
    seed, secs, rmax, log, start = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]
    rng = random.Random(seed)
    t0 = time.time()
    bestd = Abs.from_json(json.load(open(start, encoding="utf-8")))
    best = evaluate(bestd)
    best["s2"] = score(best)
    lg = open(log, "w", encoding="utf-8")
    print("start", {k: best[k] for k in best}, file=lg, flush=True)
    hist = {}
    iters = 0
    while time.time() - t0 < secs:
        cur, curev = bestd.copy(), best
        T = 20.0
        stall = 0
        while time.time() - t0 < secs and stall < 2000:
            iters += 1
            T = max(2.0, T * 0.999)
            if rng.random() < 0.15:
                d2 = structural(cur, rng)
                if d2 is None or len(d2.word) > rmax:
                    continue
            else:
                d2 = cur.copy()
                for _ in range(rng.choice([1, 1, 2, 3])):
                    mutate(d2, rng)
            ev2 = evaluate(d2, maxcost=8)
            if ev2 is None:
                stall += 1
                continue
            ev2["s2"] = score(ev2)
            hist[ev2["cost"]] = hist.get(ev2["cost"], 0) + 1
            dl = ev2["s2"] - curev["s2"]
            if dl >= 0 or rng.random() < math.exp(dl / T):
                cur, curev = d2, ev2
            if ev2["s2"] > best["s2"]:
                best, bestd = ev2, d2.copy()
                stall = 0
                print("t %.0f it %d best" % (time.time() - t0, iters), {k: best[k] for k in best}, "word", "".join(bestd.word),
                      "classes", len(set(bestd.cls)), file=lg, flush=True)
                dump_json(bestd, log + ".best.json", **{k: best[k] for k in best})
                if best["cost"] >= 5:
                    dump_json(bestd, log + ".cost%d.json" % best["cost"], **{k: best[k] for k in best})
            else:
                stall += 1
        print("t %.0f restart it %d hist %s" % (time.time() - t0, iters, sorted(hist.items())), file=lg, flush=True)
    print("end it", iters, "hist", sorted(hist.items()), file=lg, flush=True)


if __name__ == "__main__":
    main()
