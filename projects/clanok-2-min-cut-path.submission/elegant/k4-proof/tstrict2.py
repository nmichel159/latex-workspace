"""Adversarial non-pure block matrices: block every Lemma-4 shortcut by a strict cross cell (or by deleting a contact),
then test exact shortness and the peeling with reduced contacts (see tstrict.py).

Usage: tstrict2.py SEED SECONDS NMIN NMAX LOG [PFIX_STRICT=0.7] [PS0=0.05] [MAXR=4]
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
from rect import Rect  # noqa: E402
from tchain import peel  # noqa: E402
from tstrict import reduced  # noqa: E402
from guar import cover_number  # noqa: E402


def repair(cell, rows, cols, rng, pfix, maxr, maxit=400):
    n, m = len(cell), len(cell[0])
    for _ in range(maxit):
        v = chain_violation(rows, cols, cell, maxr)
        if v is None:
            return True
        _, b, b2, a, a2 = v[:5]
        inner_r = [h for h in range(n) if rows[b] < rows[h] < rows[b2]]
        inner_c = [y for y in range(m) if cols[a] < cols[y] < cols[a2]]
        if rng.random() < pfix:
            h, y = rng.choice(inner_r), rng.choice(inner_c)
            if os.environ.get("TARGET") == "1" and v[0] == "strict":
                # targeted block: a column of the chain and a row with a B-contact to a or a2
                y = rng.choice(list(v[5]))
                hb = [x for x in inner_r if "B" in cell[x][a] or "B" in cell[x][a2]]
                h = rng.choice(hb or inner_r)
            if os.environ.get("MATCH") == "1":
                # keep the strict graph an induced matching: only rows and columns without strict cells
                fr = [x for x in inner_r if not any("s" in c for c in cell[x])]
                fc = [x for x in (list(v[5]) if v[0] == "strict" else inner_c)
                      if not any("s" in cell[r][x] for r in range(n))]
                if not fr or not fc:
                    continue_flag = True
                else:
                    continue_flag = False
                    h, y = rng.choice(fr), rng.choice(fc)
                if continue_flag:
                    pfix_fail = True  # fall through to contact deletion below
                    side = rng.randrange(4)
                    if side < 2:
                        i = b if side == 0 else b2
                        y = rng.choice(inner_c)
                        c = cell[i][y]
                        cell[i][y] = c.replace("A", "") if ("A" in c and "B" in c) else (c.replace("A", "B") if "A" in c else c)
                    else:
                        j = a if side == 2 else a2
                        h = rng.choice(inner_r)
                        c = cell[h][j]
                        cell[h][j] = c.replace("B", "") if ("A" in c and "B" in c) else (c.replace("B", "A") if "B" in c else c)
                    continue
            if "s" not in cell[h][y]:
                cell[h][y] = "s" + cell[h][y]
        else:
            # delete one contact of the four boundary lines (keep at least one of A/B)
            side = rng.randrange(4)
            if side < 2:
                i = b if side == 0 else b2
                y = rng.choice(inner_c)
                c = cell[i][y]
                if "A" in c and "B" in c:
                    cell[i][y] = c.replace("A", "")
                elif "A" in c:
                    cell[i][y] = c.replace("A", "B")
            else:
                j = a if side == 2 else a2
                h = rng.choice(inner_r)
                c = cell[h][j]
                if "A" in c and "B" in c:
                    cell[h][j] = c.replace("B", "")
                elif "B" in c:
                    cell[h][j] = c.replace("B", "A")
    return False


def main():
    seed, secs, nmin, nmax, log = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    pfix = float(sys.argv[6]) if len(sys.argv) > 6 else 0.7
    ps0 = float(sys.argv[7]) if len(sys.argv) > 7 else 0.05
    maxr = int(sys.argv[8]) if len(sys.argv) > 8 else 4
    rng = random.Random(seed)
    f = open(log, "w", encoding="utf-8")
    stats = {}
    t0 = time.time()
    while time.time() - t0 < secs:
        n = rng.randint(nmin, nmax)
        m = rng.randint(nmin, nmax)
        pa = rng.uniform(0.2, 0.8)
        cell = []
        for i in range(n):
            row = []
            for j in range(m):
                x = rng.random()
                c = "AB" if x < 0.1 else ("A" if x < 0.1 + 0.9 * pa else "B")
                if rng.random() < ps0:
                    c = "s" + c
                row.append(c)
            cell.append(row)
        rows = [2 * i + 2 for i in range(n)]
        cols = [2 * n + 3 + 2 * j for j in range(m)]
        if not repair(cell, rows, cols, rng, pfix, maxr):
            stats["norepair"] = stats.get("norepair", 0) + 1
            continue
        d = realize(cell)
        I, P = d.build()
        if not I.p2():
            stats["nop2"] = stats.get("nop2", 0) + 1
            continue
        R = Rect(I, P)
        if len(R.B) != n or len(R.A) != m:
            stats["shape"] = stats.get("shape", 0) + 1
            continue
        rows = [R.W.pos[b] for b in R.B]
        cols = [R.W.pos[a] for a in R.A]
        W = I.shortest_walk(bound=len(P) - 1, budget=300000)
        if W is not None:
            stats["notshort"] = stats.get("notshort", 0) + 1
            if stats["notshort"] <= 3:
                print("other shortcut", n, m, json.dumps(cell), " ".join(I.name(x) for x in W), file=f, flush=True)
            continue
        stats["short"] = stats.get("short", 0) + 1
        nstrict = sum("s" in c for r in cell for c in r)
        stats["strictcells"] = stats.get("strictcells", 0) + nstrict
        if os.environ.get("GK") == "1" and stats.get("gk_done", 0) < 60:
            stats["gk_done"] = stats.get("gk_done", 0) + 1
            k, _ = cover_number(rows, cols, cell, kmax=7)
            stats["gk%s" % k] = stats.get("gk%s" % k, 0) + 1
        X, mode = peel(rows, cols, reduced(cell))
        if X is None:
            print("PEEL FAIL", n, m, json.dumps(cell), mode, file=f, flush=True)
            stats["peelfail"] = stats.get("peelfail", 0) + 1
            continue
        els = [R.B[i] if t == "f" else R.A[i] for t, i in X]
        ok = R.separates(els)
        stats["peel_" + mode] = stats.get("peel_" + mode, 0) + 1
        if not ok:
            print("PEEL COVER WRONG", json.dumps(cell), X, file=f, flush=True)
            stats["peelwrong"] = stats.get("peelwrong", 0) + 1
    print("%.0f s stats %s" % (time.time() - t0, sorted(stats.items())), file=f, flush=True)


if __name__ == "__main__":
    main()
