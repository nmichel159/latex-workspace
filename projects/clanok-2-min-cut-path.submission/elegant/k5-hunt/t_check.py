"""Check kh_core against the saved designs of min-formula: least k over core and over all of Q, timings.
Usage: t_check.py DESIGN.json [DESIGN.json ...]"""
import json
import sys
import time

import kh_core
from gen import Abs


def main():
    for path in sys.argv[1:]:
        d = Abs.from_json(json.load(open(path, encoding="utf-8")))
        t0 = time.time()
        I, P = d.build()
        t1 = time.time()
        T = kh_core.Tester(I)
        t2 = time.time()
        core = list(range(2, 2 + len(d.word)))
        kc, cc = T.least(core, 5)
        t3 = time.time()
        reps = kh_core.all_reps(T)
        ka, ca = T.least(reps, 4)
        t4 = time.time()
        print(path.split("/")[-1], "m", I.m, "front", len(T.front), "needs", len(T.need), "RP", T.R, "states", T.nstates,
              "| core k", kc, "cnt", cc, "| reps", len(reps), "all k", ka, "cnt", ca,
              "| t build %.2f front %.2f core %.2f all %.2f" % (t1 - t0, t2 - t1, t3 - t2, t4 - t3), flush=True)


if __name__ == "__main__":
    main()
