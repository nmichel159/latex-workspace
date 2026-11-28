"""Peeling with exceptional lines on adversarial non-pure block matrices (generation as in tstrict2.py, TARGET mode).

Reduced contacts (strict cells are non-contacts).  State: block [i, i2] x [j, j2], exceptional columns Ec, rows Er.
Rule: remove a boundary row whose reduced contacts with inner columns all lie in Ec (dually for columns and Er).
If no rule applies (the plain peeling would fail), take the boundary line with the fewest non-exceptional inner reduced
contacts, put those contacts into Ec (or Er) and remove the line.  At the end (one range of 6 lines), rows mode needs a
pair of inner columns of the final block outside Ec at position distance >= 6 (dually columns mode).
The set X = pair + the 6 lines is checked with the real atoms (Rect.separates).
Usage: texc.py SEED SECONDS NMIN NMAX LOG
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
from tstrict import reduced  # noqa: E402
from tstrict2 import repair  # noqa: E402


def peel_exc(rows, cols, cell, L=7):
    n, m = len(rows), len(cols)
    i, i2, j, j2 = 0, n - 1, 0, m - 1
    Ec, Er = set(), set()
    nexc = 0
    while i2 - i + 1 >= L and j2 - j + 1 >= L:
        inner_c = [y for y in range(j + 1, j2)]
        inner_r = [h for h in range(i + 1, i2)]
        cand = [
            ("r", i, [y for y in inner_c if "A" in cell[i][y] and y not in Ec]),
            ("r", i2, [y for y in inner_c if "A" in cell[i2][y] and y not in Ec]),
            ("c", j, [h for h in inner_r if "B" in cell[h][j] and h not in Er]),
            ("c", j2, [h for h in inner_r if "B" in cell[h][j2] and h not in Er]),
        ]
        cand.sort(key=lambda t: len(t[2]))
        kind, line, contacts = cand[0]
        if contacts:
            nexc += 1
            (Ec if kind == "r" else Er).update(contacts)
        if kind == "r":
            if line == i:
                i += 1
            else:
                i2 -= 1
        else:
            if line == j:
                j += 1
            else:
                j2 -= 1
    if j2 - j + 1 >= L:
        good = [y for y in range(j + 1, j2) if y not in Ec]
        pairs = [(y, y2) for y in good for y2 in good if y < y2 and cols[y2] - cols[y] >= 6]
        if not pairs:
            return None, ("rows-nopair", i, i2, j, j2, sorted(Ec), nexc)
        y, y2 = pairs[0]
        return [("e", y), ("e", y2)] + [("f", h) for h in range(i, i2 + 1)], ("rows", len(Ec), nexc)
    if i2 - i + 1 >= L:
        good = [h for h in range(i + 1, i2) if h not in Er]
        pairs = [(h, h2) for h in good for h2 in good if h < h2 and rows[h2] - rows[h] >= 6]
        if not pairs:
            return None, ("cols-nopair", i, i2, j, j2, sorted(Er), nexc)
        h, h2 = pairs[0]
        return [("f", h), ("f", h2)] + [("e", y) for y in range(j, j2 + 1)], ("cols", len(Er), nexc)
    if n <= m:
        return [("f", h) for h in range(n)], ("trivial", 0, 0)
    return [("e", y) for y in range(m)], ("trivial", 0, 0)


def main():
    seed, secs, nmin, nmax, log = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    rng = random.Random(seed)
    f = open(log, "w", encoding="utf-8")
    st = {}
    t0 = time.time()
    while time.time() - t0 < secs:
        n = rng.randint(nmin, nmax)
        m = rng.randint(nmin, nmax)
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
        R = Rect(I, P)
        if len(R.B) != n or len(R.A) != m:
            continue
        if I.shortest_walk(bound=len(P) - 1, budget=300000) is not None:
            st["notshort"] = st.get("notshort", 0) + 1
            continue
        X, info = peel_exc(rows, cols, reduced(cell))
        if X is None:
            st[info[0]] = st.get(info[0], 0) + 1
            print("EXC FAIL", n, m, json.dumps(cell), info, file=f, flush=True)
            continue
        ok = R.separates([R.B[i] if t == "f" else R.A[i] for t, i in X])
        k = info[0] + ("" if info[0] == "trivial" else "/exc%d" % min(info[2], 3))
        st[k] = st.get(k, 0) + 1
        if not ok:
            st["WRONG"] = st.get("WRONG", 0) + 1
            print("COVER WRONG", json.dumps(cell), X, info, file=f, flush=True)
    print("%.0f s stats %s" % (time.time() - t0, sorted(st.items())), file=f, flush=True)


if __name__ == "__main__":
    main()
