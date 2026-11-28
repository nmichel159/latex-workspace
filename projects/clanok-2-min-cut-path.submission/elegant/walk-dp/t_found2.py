"""Run CL2 (closure2.py) on the saved P2 no-instances on which SAC passes, smallest first, with a deadline per instance.
Usage: t_found2.py FILE SECONDS
Each line: family, size, exact verdict, CL2 verdict (pass = not refuted, REF = refuted, TIME = deadline), stats.
"""
import json
import sys
import time

from wd import Inst
from closure2 import CL2
from closure import Refuted


def load(d):
    return Inst(d["m"], [int(x, 16) for x in d["up"]], [tuple(e) for e in d["edges"]], d["u"], d["v"])


def main():
    data = json.load(open(sys.argv[1]))
    sec = float(sys.argv[2])
    order = sorted(range(len(data)), key=lambda i: (data[i]["m"], len(data[i]["edges"])))
    tot = {"pass": 0, "REF": 0, "TIME": 0}
    for i in order:
        d = data[i]
        I = load(d)
        ex = I.shortest_walk(budget=300000)
        c = CL2(I)
        t0 = time.time()
        try:
            c.fixpoint(deadline=t0 + sec)
            s = "pass"
        except Refuted:
            s = "REF"
        except TimeoutError:
            s = "TIME"
        tot[s] += 1
        print(i, d.get("fam"), "m", I.m, "e", len(d["edges"]), "p2", I.p2(), "exact_yes", ex is not None, "cl2", s,
              dict(c.stats), "t=%.1f" % (time.time() - t0), flush=True)
    print("TOTAL", tot, flush=True)


if __name__ == "__main__":
    main()
