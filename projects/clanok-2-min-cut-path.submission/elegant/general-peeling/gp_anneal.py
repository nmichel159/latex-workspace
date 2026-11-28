"""Adversarial search against the construction of Section 1 with ties on both sides.

State: an instance I with its planted walk P (P2 holds, P shortest by the exact solver).  Start: planted families of
checks/zz_design.py (bases with ties); moves: the design moves and instance moves of checks/run_planted.py, plus extra
tie moves.  Objective: min(k primal, k dual) of gp_core.analyse (elements of the constructed formula; the construction
removes every uncovered class adaptively, so the formula is always correct and k measures the method).
Usage: gp_anneal.py SEED SECONDS LOG
Instances with objective > 12 are saved next to LOG as LOG.kNN.json (m, UP, edges, u, v, P).
"""
import json
import os
import random
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gp_core  # noqa: E402,F401
from gp_core import analyse  # noqa: E402
from zz_core import Budget, ClaimFail  # noqa: E402
from zz_design import BASES  # noqa: E402
from run_planted import design_move, inst_move  # noqa: E402

BUDGET = 60_000


def objective(I, P):
    r1 = analyse(I, P)
    r2 = analyse(I.reversed_instance(), P)
    if not r1.get("k_ok", True) or not r2.get("k_ok", True):
        raise ClaimFail("wrong down-set")
    return min(r1.get("k", 0), r2.get("k", 0)), r1, r2


def shortest_ok(I, P):
    if not I.p2():
        return False
    try:
        return I.shortest_walk(bound=len(P) - 1, budget=BUDGET) is None
    except Budget:
        return False


def save(I, P, path):
    json.dump(dict(m=I.m, UP=I.UP, edges=sorted(I.edges), u=I.u, v=I.v, P=list(P), names=I.names), open(path, "w"))


def main():
    seed, secs, log = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
    rng = random.Random(seed)
    out = open(log, "w", encoding="utf-8")
    st = Counter()
    t0 = time.time()
    best_all = 0
    last = t0
    while time.time() - t0 < secs:
        b = rng.choice(["ties", "ties", "mix", "cross", "kappa", "two", "stair", "B", "A"])
        d = BASES[b](rng)
        I, P = d.build()
        if not shortest_ok(I, P):
            continue
        try:
            cur, r1, r2 = objective(I, P)
        except ClaimFail as e:
            out.write("FAIL %s\n" % e)
            continue
        st["starts " + b] += 1
        stall = 0
        while stall < 150 and time.time() - t0 < secs:
            stall += 1
            if rng.random() < 0.5:
                d2 = d.copy()
                if design_move(d2, rng) == "none":
                    continue
                I2, P2 = d2.build()
            else:
                try:
                    kind, I2 = inst_move(I, P, rng)
                except ClaimFail:
                    continue
                if I2 is None:
                    continue
                d2, P2 = None, P
            if not shortest_ok(I2, P2):
                continue
            try:
                val, q1, q2 = objective(I2, P2)
            except ClaimFail as e:
                out.write("FAIL %s\n" % e)
                continue
            st["accepted moves"] += 1
            if val >= cur or rng.random() < 0.1:
                if d2 is not None:
                    d = d2
                else:
                    d = None
                I, P, cur = I2, P2, val
                if val > best_all:
                    best_all = val
                    out.write("%.0f s new best %d (primal %s, dual %s, tiesA %d tiesB %d, nA %d nB %d)\n" % (
                        time.time() - t0, val, q1.get("k"), q2.get("k"), q1["tiesA"], q1["tiesB"], q1["nA"], q1["nB"]))
                    out.flush()
                    if val > 12:
                        save(I, P, log + ".k%02d.json" % val)
                    stall = 0
            if d is None:
                # continue with instance moves only
                break_design = True
                while stall < 150 and time.time() - t0 < secs:
                    stall += 1
                    try:
                        kind, I2 = inst_move(I, P, rng)
                    except ClaimFail:
                        continue
                    if I2 is None or not shortest_ok(I2, P):
                        continue
                    try:
                        val, q1, q2 = objective(I2, P)
                    except ClaimFail as e:
                        out.write("FAIL %s\n" % e)
                        continue
                    st["accepted moves"] += 1
                    if val >= cur or rng.random() < 0.1:
                        I, cur = I2, val
                        if val > best_all:
                            best_all = val
                            out.write("%.0f s new best %d (primal %s, dual %s, tiesA %d tiesB %d, nA %d nB %d)\n" % (
                                time.time() - t0, val, q1.get("k"), q2.get("k"), q1["tiesA"], q1["tiesB"], q1["nA"],
                                q1["nB"]))
                            out.flush()
                            if val > 12:
                                save(I, P, log + ".k%02d.json" % val)
                            stall = 0
                break
        st["final obj %d" % cur] += 1
        if time.time() - last > 30:
            last = time.time()
            out.write("%.0f s %s best %d\n" % (time.time() - t0, sorted(st.items()), best_all))
            out.flush()
    out.write("END %.0f s %s best %d\n" % (time.time() - t0, sorted(st.items()), best_all))
    out.close()


if __name__ == "__main__":
    main()
