"""Is the set S of good down-sets (u, v connected in G_D) of a tiny P2 instance closed under union, intersection, majority?

Usage: poly_test.py SEED SECONDS LOG
A failure is saved (instance and the down-sets) to LOG.<op>.json, the first one for each operation.
"""
import json
import random
import sys
import time
from collections import Counter

from wd import Inst, bits
from q3_tiny import gen_big

sys.path.insert(0, ".")
import run_tiny  # noqa: E402  (from checks/)


def good_sets(I):
    return {D for D in I.downsets() if I.connected_in_GD(D)}


def maj(a, b, c):
    return (a & b) | (a & c) | (b & c)


def main():
    seed, secs, logf = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
    rng = random.Random(seed)
    st = Counter()
    saved = set()
    t0 = time.time()
    while time.time() - t0 < secs:
        I = run_tiny.random_instance(rng) if rng.random() < 0.3 else gen_big(rng, 9)
        if I is None or not I.p2() or I.m > 13:
            continue
        S = good_sets(I)
        st["inst"] += 1
        if len(S) < 2:
            continue
        st["inst |S|>=2"] += 1
        L = list(S)
        fails = Counter()
        wit = {}
        for i in range(len(L)):
            for j in range(i + 1, len(L)):
                a, b = L[i], L[j]
                if (a | b) not in S:
                    fails["union"] += 1
                    wit.setdefault("union", (a, b))
                if (a & b) not in S:
                    fails["inter"] += 1
                    wit.setdefault("inter", (a, b))
        if len(L) <= 60:
            for i in range(len(L)):
                for j in range(i + 1, len(L)):
                    for k in range(j + 1, len(L)):
                        if maj(L[i], L[j], L[k]) not in S:
                            fails["maj"] += 1
                            wit.setdefault("maj", (L[i], L[j], L[k]))
        for op in fails:
            st["fail " + op] += 1
            if op not in saved:
                saved.add(op)
                d = {"m": I.m, "up": [hex(x) for x in I.UP], "edges": sorted(I.edges), "u": I.u, "v": I.v,
                     "witness": [hex(x) for x in wit[op]]}
                json.dump(d, open(logf + "." + op + ".json", "w"))
    with open(logf, "w") as f:
        f.write("time %.0f %s\n" % (time.time() - t0, dict(st)))
    print(dict(st))


if __name__ == "__main__":
    main()
