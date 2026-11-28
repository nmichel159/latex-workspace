"""Test of Theorem 11 (k4-proof.md, Section 17): peeling with blocker deletions for non-pure tie-free block walks.

Active rows/columns, a window of index ranges.  While the window has >= 7 active rows and >= 7 active columns:
peel a boundary line without reduced inner contacts; otherwise find a blocker: chains as in Lemma 6 (y_S, y_T, y_M and
h_S, h_T, h_M) with a strict cross cell (h < y); put f_h, e_y into X0, deactivate every row < e_y and every column > f_h.
Final pair: inner active columns (rows) of the last iteration's start state, 1st and 4th.
The set X0 + pair + final lines is checked with the real atoms (Rect.separates); t = number of blockers.
Usage: tblock.py SEED SECONDS NMIN NMAX LOG
"""
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("TARGET", "1")
from real import realize  # noqa: E402
from rect import Rect  # noqa: E402
from tstrict2 import repair  # noqa: E402


def has(c, x):
    return x in c and "s" not in c


def chains(ys, yt, inner):
    """Lemma 6 chains: list of candidate chains (tuples of indices into the active list 'inner')."""
    out = []
    for a in ys:
        for b in yt:
            if a == b:
                out.append((a,))
            elif abs(inner.index(a) - inner.index(b)) >= 2:
                out.append((a, b))
            else:
                for c in inner:
                    if abs(inner.index(c) - inner.index(a)) >= 2 and abs(inner.index(c) - inner.index(b)) >= 2:
                        out.append((a, c, b))
    return out


def run(cell):
    n, m = len(cell), len(cell[0])
    strict = lambda h, y: "s" in cell[h][y]
    ar, ac = list(range(n)), list(range(m))
    lo_r, hi_r, lo_c, hi_c = 0, n - 1, 0, m - 1  # window in original indices
    X0 = []
    last = None
    while True:
        R = [h for h in ar if lo_r <= h <= hi_r]
        C = [y for y in ac if lo_c <= y <= hi_c]
        if len(R) < 7 or len(C) < 7:
            break
        last = (R, C)
        i, i2, j, j2 = R[0], R[-1], C[0], C[-1]
        ic, ir = C[1:-1], R[1:-1]
        ys = [y for y in ic if has(cell[i][y], "A")]
        yt = [y for y in ic if has(cell[i2][y], "A")]
        hs = [h for h in ir if has(cell[h][j], "B")]
        ht = [h for h in ir if has(cell[h][j2], "B")]
        if not ys:
            lo_r = i + 1
        elif not yt:
            hi_r = i2 - 1
        elif not hs:
            lo_c = j + 1
        elif not ht:
            hi_c = j2 - 1
        else:
            blk = None
            for cy in chains(ys, yt, ic):
                for ch in chains(hs, ht, ir):
                    cross = [(h, y) for h in ch for y in cy if strict(h, y)]
                    if not cross:
                        return None, ("LEMMA6-NOBLOCKER", R, C, cy, ch)
                    blk = blk or cross[0]
            h, y = blk
            X0 += [("f", h), ("e", y)]
            ar = [x for x in ar if not strict(x, y)]
            ac = [x for x in ac if not strict(h, x)]
    if last is None:
        if n <= m:
            return [("f", x) for x in range(n)], ("trivial", 0)
        return [("e", x) for x in range(m)], ("trivial", 0)
    R, C = last
    Rf = [h for h in ar if lo_r <= h <= hi_r]
    Cf = [y for y in ac if lo_c <= y <= hi_c]
    t = len(X0) // 2
    if len(Rf) < 7:
        ic = C[1:-1]
        return X0 + [("e", ic[0]), ("e", ic[3])] + [("f", x) for x in Rf], ("rows", t)
    ir = R[1:-1]
    return X0 + [("f", ir[0]), ("f", ir[3])] + [("e", x) for x in Cf], ("cols", t)


def main():
    seed, secs, nmin, nmax, log = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    rng = random.Random(seed)
    f = open(log, "w", encoding="utf-8")
    st = {}
    t0 = time.time()
    while time.time() - t0 < secs:
        n, m = rng.randint(nmin, nmax), rng.randint(nmin, nmax)
        pa = rng.uniform(0.2, 0.8)
        cell = [[("AB" if x < 0.1 else ("A" if x < 0.1 + 0.9 * pa else "B")) for x in [rng.random() for _ in range(m)]]
                for _ in range(n)]
        rows = [2 * i + 2 for i in range(n)]
        cols = [2 * n + 3 + 2 * j for j in range(m)]
        if not repair(cell, rows, cols, rng, 0.85, 4):
            continue
        d = realize(cell)
        I, P = d.build()
        if not I.p2():
            continue
        Rc = Rect(I, P)
        if len(Rc.B) != n or len(Rc.A) != m:
            continue
        if I.shortest_walk(bound=len(P) - 1, budget=300000) is not None:
            st["notshort"] = st.get("notshort", 0) + 1
            continue
        X, info = run(cell)
        if X is None:
            st["NOBLOCKER"] = st.get("NOBLOCKER", 0) + 1
            print("NO BLOCKER", json.dumps(cell), info, file=f, flush=True)
            continue
        els = sorted(set(Rc.B[i] if t == "f" else Rc.A[i] for t, i in X))
        ok = Rc.separates(els)
        ns = sum("s" in c for r in cell for c in r)
        key = "%s/t%d/size%d" % (info[0], info[1], len(els))
        if os.environ.get("MATCH") == "1":
            key += "/ns%d" % min(ns, 6)
        if info[1] >= 2:
            print("T>=2", json.dumps(cell), X, info, file=f, flush=True)
        st[key] = st.get(key, 0) + 1
        if not ok:
            st["WRONG"] = st.get("WRONG", 0) + 1
            print("COVER WRONG", json.dumps(cell), X, info, file=f, flush=True)
    print("%.0f s stats %s" % (time.time() - t0, sorted(st.items())), file=f, flush=True)


if __name__ == "__main__":
    main()
