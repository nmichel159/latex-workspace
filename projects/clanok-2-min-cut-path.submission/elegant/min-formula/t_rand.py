"""Block designs F^n E^n with a random matrix: every pair (f, e) strict with probability ps, otherwise meet above (f in C(e)) or
meet below (e in C'(f)) with probability 1/2 each.  For each design that is valid (P2, P shortest): least formula for P
(Measure.free) and, when that is >= 4, the least over all walks (allwalk.py, subprocess).
Usage: t_rand.py SEED N_MIN N_MAX PS TRIALS LOG
"""
import os
import random
import subprocess
import sys

from gen import Abs, dump_json
from sa import evaluate

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    seed, nmin, nmax, ps, trials, log = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
    rng = random.Random(seed)
    lg = open(log, "w", encoding="utf-8")
    hist = {}
    for t in range(trials):
        n = rng.randint(nmin, nmax)
        d = Abs("F" * n + "E" * n)
        for e in d.E():
            for f in d.F():
                x = rng.random()
                if x < ps:
                    d.strict.add((d.cls[f], d.cls[e]))
                elif rng.random() < 0.5:
                    d.mA.add((e, f))
                else:
                    d.mB.add((f, e))
        ev = evaluate(d, maxcost=8, cap=2000)
        if ev is None:
            print("trial", t, "n", n, "invalid", file=lg, flush=True)
            continue
        hist[ev["cost"]] = hist.get(ev["cost"], 0) + 1
        line = "trial %d n %d cost %s exact %s tree %s" % (t, n, ev["cost"], ev["exact"], ev["tree"])
        if ev["cost"] >= 4:
            path = os.path.join(os.path.dirname(os.path.abspath(log)), "rand-s%d-t%d.json" % (seed, t))
            dump_json(d, path, **{k: ev[k] for k in ev})
            out = subprocess.run([sys.executable, os.path.join(HERE, "allwalk.py"), path, str(min(ev["cost"], 4)), "120"],
                                 capture_output=True, text=True, cwd=HERE).stdout.strip().splitlines()
            line += " | allwalk: " + (out[-1] if out else "?") + " | " + path
        print(line, file=lg, flush=True)
    print("hist", sorted(hist.items()), file=lg, flush=True)


if __name__ == "__main__":
    main()
