"""Timing of the measures on planted bases and on the saved survivor chains.  Usage: t_time.py SEED N"""
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fh_core  # noqa: E402
from fh_core import fe, least_k, shortest_ok, load_instance, Budget  # noqa: E402
from zz_design import BASES  # noqa: E402

seed, n = int(sys.argv[1]), int(sys.argv[2])
rng = random.Random(seed)
GPL = os.path.join(fh_core.GP, "logs")
for i in range(1, 5):
    p = os.path.join(GPL, "inspect-6.txt.%d.json" % i)
    I, P, o = load_instance(p)
    t0 = time.time()
    F, E, r1, r2 = fe(I, P)
    t1 = time.time()
    try:
        k, nr, nf = least_k(I, 5)
    except Exception as e:  # noqa: BLE001
        k, nr, nf = repr(e), 0, 0
    t2 = time.time()
    print("inspect-6.%d m %d q %d F %d E %d (%.2fs) least_k %s reps %d front %d (%.2fs)" % (
        i, I.m, len(P) - 1, F, E, t1 - t0, k, nr, nf, t2 - t1), flush=True)
for _ in range(n):
    b = rng.choice(list(k for k in BASES if k != "all"))
    d = BASES[b](rng)
    I, P = d.build()
    t0 = time.time()
    try:
        ok = shortest_ok(I, P)
    except Budget:
        ok = "budget"
    t1 = time.time()
    if ok is not True:
        print(b, "m", I.m, "shortest", ok, "%.2fs" % (t1 - t0))
        continue
    F, E, r1, r2 = fe(I, P)
    t2 = time.time()
    try:
        k, nr, nf = least_k(I, 5)
    except Exception as e:  # noqa: BLE001
        k, nr, nf = repr(e), 0, 0
    t3 = time.time()
    print(b, "m %d q %d short %.2fs F %d E %d (%.2fs) least_k %s reps %d front %d (%.2fs)" % (
        I.m, len(P) - 1, t1 - t0, F, E, t2 - t1, k, nr, nf, t3 - t2), flush=True)
