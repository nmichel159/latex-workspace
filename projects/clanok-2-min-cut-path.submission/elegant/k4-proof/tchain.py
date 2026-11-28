"""Tests of Lemma 4 (two chains) and of the peeling cover on random pure block matrices realised in gen.py.

For each random matrix: realise (real.realize), decide shortness of P exactly, compute chain_violation (Lemma 4 with the
forced meets of Lemma 5).  Soundness: a violation must imply 'not shortest'.  On shortest instances: guaranteed cover number
and the peeling construction (k4-proof.md Section 7), whose cover is verified cell by cell.
Usage: tchain.py SEED SECONDS NMIN NMAX LOG [PAB=0.1]
"""
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from real import realize  # noqa: E402
from chain import chain_violation  # noqa: E402
from guar import cover_number  # noqa: E402
from rect import Rect  # noqa: E402


def peel(rows, cols, cell, L=7):
    """Peeling of Section 7; returns (X, mode) with X a list of ('f', i)/('e', j) or None if a block has no empty side."""
    n, m = len(rows), len(cols)
    i, i2, j, j2 = 0, n - 1, 0, m - 1
    while i2 - i + 1 >= L and j2 - j + 1 >= L:
        inner_c = range(j + 1, j2)
        inner_r = range(i + 1, i2)
        if not any("A" in cell[i][y] for y in inner_c):
            i += 1
        elif not any("A" in cell[i2][y] for y in inner_c):
            i2 -= 1
        elif not any("B" in cell[h][j] for h in inner_r):
            j += 1
        elif not any("B" in cell[h][j2] for h in inner_r):
            j2 -= 1
        else:
            return None, (i, i2, j, j2)
    if j2 - j + 1 >= L:
        # rows: FR pair of inner columns at distance >= 6, dn of the block rows
        cand = [(y, y2) for y in range(j + 1, j2) for y2 in range(y + 1, j2) if cols[y2] - cols[y] >= 6]
        y, y2 = cand[0]
        return [("e", y), ("e", y2)] + [("f", h) for h in range(i, i2 + 1)], "rows"
    if i2 - i + 1 >= L:
        cand = [(h, h2) for h in range(i + 1, i2) for h2 in range(h + 1, i2) if rows[h2] - rows[h] >= 6]
        h, h2 = cand[0]
        return [("f", h), ("f", h2)] + [("e", y) for y in range(j, j2 + 1)], "cols"
    # matrix smaller than L in some dimension from the start: trivial bound
    if n <= m:
        return [("f", h) for h in range(n)], "trivial"
    return [("e", y) for y in range(m)], "trivial"


def covers(rows, cols, cell, X):
    n, m = len(rows), len(cols)
    rowc, colc = set(), set()
    fs = [i for t, i in X if t == "f"]
    es = [j for t, j in X if t == "e"]
    rowc.update(fs)
    colc.update(es)
    for y in es:
        for y2 in es:
            if y < y2 and cols[y2] - cols[y] >= 6:
                rowc.update(f for f in range(n) if "A" not in cell[f][y] and "A" not in cell[f][y2])
    for h in fs:
        for h2 in fs:
            if h < h2 and rows[h2] - rows[h] >= 6:
                colc.update(e for e in range(m) if "B" not in cell[h][e] and "B" not in cell[h2][e])
    return len(rowc) == n or len(colc) == m


def main():
    seed, secs, nmin, nmax, log = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    pab = float(sys.argv[6]) if len(sys.argv) > 6 else 0.1
    rng = random.Random(seed)
    f = open(log, "w", encoding="utf-8")
    stats = {}
    t0 = time.time()
    while time.time() - t0 < secs:
        n = rng.randint(nmin, nmax)
        m = rng.randint(nmin, nmax)
        # bias: rows with few A's and columns with few B's survive shortness more often
        pa = rng.uniform(0.2, 0.8)
        cell = []
        for i in range(n):
            row = []
            for j in range(m):
                x = rng.random()
                row.append("AB" if x < pab else ("A" if x < pab + (1 - pab) * pa else "B"))
            cell.append(row)
        d = realize(cell)
        I, P = d.build()
        if not I.p2():
            continue
        W = I.shortest_walk(bound=len(P) - 1, budget=300000)
        R = Rect(I, P)
        rows = [R.W.pos[b] for b in R.B]
        cols = [R.W.pos[a] for a in R.A]
        viol = chain_violation(rows, cols, cell, 3)
        key = ("viol" if viol else "noviol") + "/" + ("short" if W is None else "notshort")
        stats[key] = stats.get(key, 0) + 1
        if viol and W is None:
            print("LEMMA 4 REFUTED?", json.dumps(cell), viol, file=f, flush=True)
        if W is None:
            X, mode = peel(rows, cols, cell)
            if X is None:
                print("PEEL FAIL", n, m, json.dumps(cell), mode, file=f, flush=True)
                stats["peelfail"] = stats.get("peelfail", 0) + 1
            else:
                ok = covers(rows, cols, cell, X)
                stats["peel_" + mode] = stats.get("peel_" + mode, 0) + 1
                if not ok:
                    print("PEEL COVER WRONG", json.dumps(cell), X, file=f, flush=True)
                    stats["peelwrong"] = stats.get("peelwrong", 0) + 1
            if min(n, m) <= 7:
                k, _ = cover_number(rows, cols, cell, kmax=min(n, m))
                stats["gk%d_min%d" % (k or 0, min(n, m))] = stats.get("gk%d_min%d" % (k or 0, min(n, m)), 0) + 1
        if not viol and W is not None and stats.get("example_other", 0) < 3:
            stats["example_other"] = stats.get("example_other", 0) + 1
            print("other shortcut", n, m, json.dumps(cell), " ".join(I.name(x) for x in W), file=f, flush=True)
    print("%.0f s stats %s" % (time.time() - t0, sorted(stats.items())), file=f, flush=True)


if __name__ == "__main__":
    main()
