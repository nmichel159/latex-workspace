"""CL3: CL2 plus pair probes.  For alive nodes n, p (not in conflict): closure with both assumed; refuted -> conflict (n, p).
Then CL2 again with the new conflicts; repeat until nothing changes.  Sound for simple valid walks, like CL2.

Usage: cl3.py FILE SECONDS   (runs on the saved no-instances, smallest first)
"""
import json
import sys
import time

from wd import Inst, bits
from closure import Refuted
from closure2 import CL2


def node_alive(n, AL, AH):
    x = n >> 1
    return (AH if n & 1 else AL) >> x & 1


def in_conflict(c, n, p):
    y = p >> 1
    return ((c.NGH[n] if p & 1 else c.NGL[n]) >> y) & 1


def cl3(I, deadline):
    c = CL2(I)
    AL, AH = c.fixpoint(deadline=deadline)
    while True:
        new = 0
        nodes = [2 * x for x in bits(AL)] + [2 * x + 1 for x in bits(AH)]
        for i, n in enumerate(nodes):
            if not node_alive(n, AL, AH):
                continue
            try:
                L1, H1, _ = c.closure(AL, AH, (n,))
            except Refuted:
                continue  # the next CL2 fixpoint kills n
            for p in nodes[i + 1:]:
                if not node_alive(p, L1, H1) or in_conflict(c, n, p):
                    continue
                c.stats["pair probes"] += 1
                try:
                    c.closure(L1, H1, (n, p))
                except Refuted:
                    if c.add_conflict(n, p):
                        new += 1
                        c.stats["pair conflicts"] += 1
                if time.time() > deadline:
                    raise TimeoutError()
        if not new:
            return AL, AH, c
        AL, AH = c.fixpoint(AL, AH, deadline=deadline)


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
        t0 = time.time()
        stats = {}
        try:
            _, _, c = cl3(I, t0 + sec)
            s = "pass"
            stats = dict(c.stats)
        except Refuted:
            s = "REF"
        except TimeoutError:
            s = "TIME"
        tot[s] += 1
        print(i, d.get("fam"), "m", I.m, "e", len(d["edges"]), "cl3", s, stats, "t=%.1f" % (time.time() - t0), flush=True)
    print("TOTAL", tot, flush=True)


if __name__ == "__main__":
    main()
