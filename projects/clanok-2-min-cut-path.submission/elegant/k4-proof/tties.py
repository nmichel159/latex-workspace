"""Sanity test of Theorem 10 (pure block walks with ties of span <= w) of k4-proof.md, Section 15.

Pure random block matrix, Lemma-4 shortcuts removed by deleting contacts (tstrict2.repair with pfix = 0), then ties
between rows (or columns) at index distance <= w, realised in gen.py; on designs with P2 and P shortest (exact solver)
the peeling of Lemma 9 is run and its set is checked with the real atoms (Rect.separates).
Usage: tties.py SEED SECONDS NMIN NMAX W LOG
"""
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from real import realize  # noqa: E402
from rect import Rect  # noqa: E402
from tstrict2 import repair  # noqa: E402


def peel_ties(rows, cols, cell, w):
    n, m = len(rows), len(cols)
    wp = max(w, 1)
    L = 2 * w + 3 * wp + 4
    if min(n, m) <= L + 1:
        return None, "trivial"
    i, i2, j, j2 = 0, n - 1, 0, m - 1
    while i2 - i + 1 >= L and j2 - j + 1 >= L:
        Y = range(j + w + 1, j2 - w)
        H = range(i + w + 1, i2 - w)
        if not any("A" in cell[i][y] for y in Y):
            i += 1
        elif not any("A" in cell[i2][y] for y in Y):
            i2 -= 1
        elif not any("B" in cell[h][j] for h in H):
            j += 1
        elif not any("B" in cell[h][j2] for h in H):
            j2 -= 1
        else:
            return None, "FAIL"
    if i2 - i + 1 == L - 1:
        y = j + w + 1
        return [("e", y), ("e", y + 3)] + [("f", h) for h in range(i, i2 + 1)], "rows"
    h = i + w + 1
    return [("f", h), ("f", h + 3)] + [("e", y) for y in range(j, j2 + 1)], "cols"


def main():
    seed, secs, nmin, nmax, w, log = (int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]),
                                      int(sys.argv[5]), sys.argv[6])
    rng = random.Random(seed)
    f = open(log, "w", encoding="utf-8")
    st = {}
    t0 = time.time()
    while time.time() - t0 < secs:
        n, m = rng.randint(nmin, nmax), rng.randint(nmin, nmax)
        pa = rng.uniform(0.3, 0.7)
        cell = [[("AB" if x < 0.1 else ("A" if x < 0.1 + 0.9 * pa else "B")) for x in [rng.random() for _ in range(m)]]
                for _ in range(n)]
        rows = [2 * i + 2 for i in range(n)]
        cols = [2 * n + 3 + 2 * j for j in range(m)]
        if not repair(cell, rows, cols, rng, 0.0, 3, maxit=800):
            st["norepair"] = st.get("norepair", 0) + 1
            continue
        d = realize(cell)
        nt = 0
        for _ in range(rng.randint(1, 4)):
            if rng.random() < 0.5:
                p = rng.randrange(n - w)
                q = p + rng.randint(1, w) if w else p
                if q != p:
                    d.tie(p, q)
                    nt += 1
            else:
                p = rng.randrange(m - w)
                q = p + rng.randint(1, w) if w else p
                if q != p:
                    d.tie(n + p, n + q)
                    nt += 1
        I, P = d.build()
        if not I.p2():
            st["nop2"] = st.get("nop2", 0) + 1
            continue
        R = Rect(I, P)
        if len(R.B) != n or len(R.A) != m:
            st["shape"] = st.get("shape", 0) + 1
            continue
        if I.shortest_walk(bound=len(P) - 1, budget=300000) is not None:
            st["notshort"] = st.get("notshort", 0) + 1
            continue
        X, mode = peel_ties([R.W.pos[b] for b in R.B], [R.W.pos[a] for a in R.A], cell, w)
        st[mode] = st.get(mode, 0) + 1
        if X is None:
            if mode == "FAIL":
                print("PEEL FAIL", json.dumps(d.to_json()), file=f, flush=True)
            continue
        ok = R.separates([R.B[i] if t == "f" else R.A[i] for t, i in X])
        st["ok" if ok else "WRONG"] = st.get("ok" if ok else "WRONG", 0) + 1
        st["ties%d" % min(nt, 4)] = st.get("ties%d" % min(nt, 4), 0) + 1
        if not ok:
            print("COVER WRONG", json.dumps(d.to_json()), X, file=f, flush=True)
    print("%.0f s stats %s" % (time.time() - t0, sorted(st.items())), file=f, flush=True)


if __name__ == "__main__":
    main()
