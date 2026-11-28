"""Peeling with reduced contacts on random NON-pure block matrices realised in gen.py.

Reduced contacts: C*(e) = C(e) minus {f : f < e}, C'*(f) = C'(f) minus {e : f < e} (a strict cell is a non-contact,
because S(e) covers row f and T(f) covers column e with the same elements).
For each random matrix (cells A, B, AB, each strict with probability PS): realise, decide shortness exactly; on shortest
instances run the peeling of Section 7 on the reduced matrix and check the resulting set with the real atoms (Rect).
Usage: tstrict.py SEED SECONDS NMIN NMAX LOG [PS=0.3] [PAB=0.1]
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


def reduced(cell):
    return [["" if "s" in c else c for c in row] for row in cell]


def main():
    seed, secs, nmin, nmax, log = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    ps = float(sys.argv[6]) if len(sys.argv) > 6 else 0.3
    pab = float(sys.argv[7]) if len(sys.argv) > 7 else 0.1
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
                c = "AB" if x < pab else ("A" if x < pab + (1 - pab) * pa else "B")
                if rng.random() < ps:
                    c = "s" + c
                row.append(c)
            cell.append(row)
        d = realize(cell)
        I, P = d.build()
        if not I.p2():
            stats["nop2"] = stats.get("nop2", 0) + 1
            continue
        W = I.shortest_walk(bound=len(P) - 1, budget=300000)
        R = Rect(I, P)
        if len(R.B) != n or len(R.A) != m:
            stats["shape"] = stats.get("shape", 0) + 1
            continue
        rows = [R.W.pos[b] for b in R.B]
        cols = [R.W.pos[a] for a in R.A]
        viol = chain_violation(rows, cols, cell, 3)
        key = ("viol" if viol else "noviol") + "/" + ("short" if W is None else "notshort")
        stats[key] = stats.get(key, 0) + 1
        if viol and W is None:
            print("LEMMA 4 REFUTED?", json.dumps(cell), viol, file=f, flush=True)
        if W is None:
            X, mode = peel(rows, cols, reduced(cell))
            if X is None:
                print("PEEL FAIL", n, m, json.dumps(cell), mode, file=f, flush=True)
                stats["peelfail"] = stats.get("peelfail", 0) + 1
            else:
                els = [R.B[i] if t == "f" else R.A[i] for t, i in X]
                ok = R.separates(els)
                stats["peel_" + mode] = stats.get("peel_" + mode, 0) + 1
                if mode != "trivial":
                    stats["nontriv_min%d" % min(n, m)] = stats.get("nontriv_min%d" % min(n, m), 0) + 1
                if not ok:
                    print("PEEL COVER WRONG", json.dumps(cell), X, file=f, flush=True)
                    stats["peelwrong"] = stats.get("peelwrong", 0) + 1
    print("%.0f s stats %s" % (time.time() - t0, sorted(stats.items())), file=f, flush=True)


if __name__ == "__main__":
    main()
