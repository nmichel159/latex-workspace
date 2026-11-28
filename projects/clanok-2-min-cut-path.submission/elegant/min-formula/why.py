"""Why are random block matrices invalid?  For random F^n E^n designs without strict pairs, print the shorter walk found by
the exact solver (names: F<p>, E<p> core; s*, t* fillers and witnesses).  Usage: why.py SEED N TRIALS"""
import random
import sys

from gen import Abs

seed, n, trials = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
rng = random.Random(seed)
for t in range(trials):
    d = Abs("F" * n + "E" * n)
    for e in d.E():
        for f in d.F():
            if rng.random() < 0.5:
                d.mA.add((e, f))
            else:
                d.mB.add((f, e))
    I, P = d.build()
    if not I.p2():
        print(t, "P2 fails")
        continue
    W = I.shortest_walk(bound=len(P) - 1, budget=200000)
    if W is None:
        print(t, "valid, |P| =", len(P) - 1)
        continue
    print(t, "|P| =", len(P) - 1, "shorter walk of length", len(W) - 1, ":", " ".join(I.name(x) for x in W))
    print("   P:", " ".join(I.name(x) for x in P))
