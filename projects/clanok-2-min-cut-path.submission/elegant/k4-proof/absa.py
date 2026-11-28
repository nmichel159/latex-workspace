"""Abstract block model: annealing that maximises the guaranteed cover number (guar.cover_number) over block matrices
that satisfy the mirrored two-detour constraint (M2).

Rows f_0..f_{n-1} (B_P) at positions g*i, columns e_0..e_{m-1} (A_P) at positions g*n + 1 + g*j (g = spacing >= 2).
Cell values: 'A' (f in C(e)), 'B' (e in C'(f)), 'AB', 's' (f < e).
(M2): for a non-strict cell (h, a): if min C(a) < h < max C(a) and min C'(h) < a < max C'(h) (positions), then
      (max C(a) - min C(a)) + (max C'(h) - min C'(h)) <= 8.
Usage: absa.py SEED SECONDS N M G PSTRICT OUT [KMAX=7]
"""
import json
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from guar import cover_number  # noqa: E402
from chain import chain_violation  # noqa: E402


CHAIN = int(os.environ.get("CHAIN", "3"))


def positions(n, m, g):
    return [g * i for i in range(n)], [g * n + 1 + g * j for j in range(m)]


def m2_ok(rows, cols, cell):
    if CHAIN and chain_violation(rows, cols, cell, CHAIN) is not None:
        return False
    n, m = len(rows), len(cols)
    CA = [[i for i in range(n) if "A" in cell[i][j]] for j in range(m)]
    CB = [[j for j in range(m) if "B" in cell[i][j]] for i in range(n)]
    for h in range(n):
        for a in range(m):
            if "s" in cell[h][a]:
                continue
            ca, cb = CA[a], CB[h]
            if not ca or not cb:
                continue
            if rows[ca[0]] < rows[h] < rows[ca[-1]] and cols[cb[0]] < cols[a] < cols[cb[-1]]:
                if (rows[ca[-1]] - rows[ca[0]]) + (cols[cb[-1]] - cols[cb[0]]) > 8:
                    return False
    return True


def score(rows, cols, cell, kmax):
    k, sets = cover_number(rows, cols, cell, kmax=kmax, want_sets=True)
    if k is None:
        k = kmax + 1
        sets = []
    return 1000 * k - min(len(sets), 999), k, len(sets)


def main():
    seed, secs, n, m, g, ps, out = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), float(sys.argv[6]), sys.argv[7]
    kmax = int(sys.argv[8]) if len(sys.argv) > 8 else 7
    rng = random.Random(seed)
    rows, cols = positions(n, m, g)
    vals = ["A", "B", "AB", "s"]
    wts = [(1 - ps) * 0.45, (1 - ps) * 0.45, (1 - ps) * 0.1, ps]

    def rand_val():
        return rng.choices(vals, wts)[0]

    # start: all 'AB' satisfies (M2)? no: start from a random matrix repaired by rejection
    cell = [["A" for j in range(m)] for i in range(n)]  # satisfies every constraint (no C' contacts)
    sc, k, cnt = score(rows, cols, cell, kmax)
    best = (sc, k, cnt, [r[:] for r in cell])
    t0 = time.time()
    it = 0
    T = 300.0
    hist = {}
    f = open(out, "w", encoding="utf-8")
    while time.time() - t0 < secs:
        it += 1
        new = [r[:] for r in cell]
        for _ in range(rng.choice([1, 1, 2, 3])):
            i, j = rng.randrange(n), rng.randrange(m)
            new[i][j] = rand_val()
        if not m2_ok(rows, cols, new):
            continue
        s2, k2, c2 = score(rows, cols, new, kmax)
        hist[k2] = hist.get(k2, 0) + 1
        if s2 >= sc or rng.random() < math.exp((s2 - sc) / T):
            cell, sc, k, cnt = new, s2, k2, c2
            if sc > best[0]:
                best = (sc, k, cnt, [r[:] for r in cell])
                print("%.1f it %d best k %d sets %d" % (time.time() - t0, it, k, cnt), file=f, flush=True)
                json.dump(dict(n=n, m=m, g=g, rows=rows, cols=cols, cell=cell, k=k, sets=cnt), open(out + ".best.json", "w"))
        T = max(20.0, T * 0.9995)
    print("done it %d hist %s best k %d sets %d" % (it, sorted(hist.items()), best[1], best[2]), file=f, flush=True)
    for r in best[3]:
        print(" ".join("%2s" % c for c in r), file=f, flush=True)
    f.close()


if __name__ == "__main__":
    main()
