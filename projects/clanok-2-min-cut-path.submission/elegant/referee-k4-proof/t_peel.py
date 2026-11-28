"""Tests of Lemma 6 (peeling) and Theorem 7 (8-element formula) of k4-proof.md on pure tie-free block walks.

Designs: word F^n E^m in min-formula/gen.py (hub-free planted model), cells A (f in C(e)), B (e in C'(f)) or AB, drawn from a
monotone staircase with noise.  A design is used only if the planted walk P is valid, has pairwise distinct elements, B_P = core lows,
A_P = core highs, is pure, tie-free and block, and P is shortest (exact solver of checks/zz_core.py with a length bound).
On each such design:
  - Lemma 6: for every i' - i >= 6, j' - j >= 6 one of (S), (T), (S'), (T') holds (contacts read from the instance, not the matrix);
  - Theorem 7 (statement, not the proof): some far pair e_y, e_y' (positions >= 6 apart) has at most 6 rows of B_P outside
    FR(e_y, e_y'), or dually some far pair of rows has at most 6 columns inside ER; then the set D of the theorem is built and checked:
    D is a down-set, contains B_P, misses A_P, and u, v are connected in G_D;
  - the peeling of the proof is run and its D is checked the same way.
Usage: t_peel.py SEED SECONDS NMIN NMAX LOG
"""
import itertools
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rk_core import WalkInfo, valid_walk, lab  # noqa: E402
from gen import Abs  # noqa: E402

STATS = {}
FAIL = []


def bump(k, n=1):
    STATS[k] = STATS.get(k, 0) + n


def draw(rng, n, m):
    g = sorted([rng.randint(-1, n) for _ in range(m)], reverse=True)   # nonincreasing
    noise = rng.choice([0.0, 0.05, 0.1, 0.2, 0.3, 0.4])
    cell = {}
    for i in range(n):
        for j in range(m):
            c = "A" if i <= g[j] else "B"
            if rng.random() < noise:
                c = rng.choice(["A", "B", "AB"])
            cell[(i, j)] = c
    return cell


def realise(n, m, cell):
    d = Abs("F" * n + "E" * m)
    Fs, Es = d.F(), d.E()
    for (i, j), c in cell.items():
        f, e = Fs[i], Es[j]
        if "A" in c:
            d.mA.add((e, f))
        if "B" in c:
            d.mB.add((f, e))
    return d.build()


def lemma6_check(I, WI, rows, cols):
    """rows, cols: element lists by position.  Returns number of quadruples checked; records failures."""
    n, m = len(rows), len(cols)
    inC = lambda f, e: bool(I.MA[e] >> f & 1)    # f in C(e), both on P (f in B_P)
    inCp = lambda e, f: bool(I.MB[f] >> e & 1)   # e in C'(f)
    cnt = 0
    for i in range(n):
        for i2 in range(i + 6, n):
            for j in range(m):
                for j2 in range(j + 6, m):
                    cnt += 1
                    S = not any(inC(rows[i], cols[y]) for y in range(j + 1, j2))
                    T = not any(inC(rows[i2], cols[y]) for y in range(j + 1, j2))
                    S2 = not any(inCp(cols[j], rows[h]) for h in range(i + 1, i2))
                    T2 = not any(inCp(cols[j2], rows[h]) for h in range(i + 1, i2))
                    if not (S or T or S2 or T2):
                        FAIL.append(("lemma6", i, i2, j, j2))
    return cnt


def check_D(I, WI, D, tag):
    ok = I.is_downset(D) and (D & WI.Bm) == WI.Bm and (D & WI.Am) == 0 and I.connected_in_GD(D)
    bump(tag + (":ok" if ok else ":FAIL"))
    if not ok:
        FAIL.append((tag,))


def theorem7(I, WI, rows, cols):
    pos = WI.pos
    best = None
    for y, y2 in itertools.combinations(range(len(cols)), 2):
        if pos[cols[y2]] - pos[cols[y]] < 6:
            continue
        G = I.FR(cols[y], cols[y2])
        out = [f for f in rows if not (G >> f & 1)]
        if best is None or len(out) < best[0]:
            best = (len(out), "F", G, out)
    for x, x2 in itertools.combinations(range(len(rows)), 2):
        if pos[rows[x2]] - pos[rows[x]] < 6:
            continue
        G = I.ER(rows[x], rows[x2])
        inn = [e for e in cols if G >> e & 1]
        if best is None or len(inn) < best[0]:
            best = (len(inn), "E", G, inn)
    if best is None or best[0] > 6:
        bump("thm7:no_formula")
        FAIL.append(("thm7 statement", best[0] if best else None))
        return
    k, kind, G, rest = best
    bump("thm7:least_rest_%d" % k)
    if kind == "F":
        D = G
        for f in rest:
            D |= I.DN[f]
    else:
        D = G
        for e in rest:
            D &= I.ALL & ~I.UP[e]
    check_D(I, WI, D, "thm7")


def peel(I, WI, rows, cols):
    """The peeling of the proof of Theorem 7; contacts read from the instance."""
    inC = lambda f, e: bool(I.MA[e] >> f & 1)
    inCp = lambda e, f: bool(I.MB[f] >> e & 1)
    i, i2, j, j2 = 0, len(rows) - 1, 0, len(cols) - 1
    steps = 0
    while i2 - i + 1 >= 7 and j2 - j + 1 >= 7:
        inner_c = range(j + 1, j2)
        inner_r = range(i + 1, i2)
        if not any(inC(rows[i], cols[y]) for y in inner_c):
            i += 1
        elif not any(inC(rows[i2], cols[y]) for y in inner_c):
            i2 -= 1
        elif not any(inCp(cols[j], rows[h]) for h in inner_r):
            j += 1
        elif not any(inCp(cols[j2], rows[h]) for h in inner_r):
            j2 -= 1
        else:
            FAIL.append(("peel stuck", i, i2, j, j2))
            return
        steps += 1
    bump("peel:steps_%d" % min(steps, 9))
    if i2 - i + 1 == 6:
        y, y2 = j + 1, j + 4
        D = I.FR(cols[y], cols[y2])
        for h in range(i, i2 + 1):
            D |= I.DN[rows[h]]
        check_D(I, WI, D, "peel")
    elif j2 - j + 1 == 6:
        x, x2 = i + 1, i + 4
        D = I.ER(rows[x], rows[x2])
        for y in range(j, j2 + 1):
            D &= I.ALL & ~I.UP[cols[y]]
        check_D(I, WI, D, "peel")
    else:
        FAIL.append(("peel end shape", i, i2, j, j2))


def main():
    seed, secs, nmin, nmax, log = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    rng = random.Random(seed)
    t0 = time.time()
    while time.time() - t0 < secs:
        n, m = rng.randint(nmin, nmax), rng.randint(nmin, nmax)
        cell = draw(rng, n, m)
        I, seq = realise(n, m, cell)
        bump("designs")
        ok, why = valid_walk(I, seq, [lab(p) for p in range(len(seq))])
        if not ok or not I.p2():
            bump("bad_design")
            continue
        WI = WalkInfo(I, seq)
        rows = sorted(WI.B, key=lambda x: WI.pos[x])
        cols = sorted(WI.A, key=lambda x: WI.pos[x])
        if not (WI.distinct and len(rows) == n and len(cols) == m and WI.pure() and WI.tie_free() and WI.block()):
            bump("not_in_class")
            continue
        try:
            S = I.shortest_walk(bound=len(seq) - 1, budget=150000)
        except Exception:  # noqa: BLE001
            bump("budget")
            continue
        if S is not None:
            bump("not_shortest")
            continue
        bump("shortest")
        if min(n, m) >= 7:
            bump("shortest_min7")
            bump("lemma6_quads", lemma6_check(I, WI, rows, cols))
            peel(I, WI, rows, cols)
        if min(n, m) >= 9:
            bump("shortest_min9")
        if min(n, m) >= 7:
            theorem7(I, WI, rows, cols)
    with open(log, "w", encoding="utf-8") as fh:
        fh.write("seed %d secs %.0f n %d..%d\n" % (seed, secs, nmin, nmax))
        for k in sorted(STATS):
            fh.write("%s %d\n" % (k, STATS[k]))
        fh.write("failures %d\n" % len(FAIL))
        for f in FAIL[:20]:
            fh.write(repr(f) + "\n")
    print(open(log).read())


if __name__ == "__main__":
    main()
