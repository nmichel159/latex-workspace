"""Tests of pf_core.construct (peeling-f.md, Section 1).

  pf_run.py planted SEED SECONDS MOVES LOG    planted families of checks/zz_design.py with the design and instance moves of
                                             checks/run_planted.py (imported read only); P verified shortest
  pf_run.py files LOG F1.json ...            saved instances (keys m, UP, edges, u, v, P)
Every instance is analysed on (I, P), (I, reversed P) and (reversed I, P), for every variant, with TRIES random
tie-breakings.  A failed claim is written in full with the instance ("FAIL"); counts of branches and of k per variant.
"""
import json
import os
import random
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pf_core  # noqa: E402  (sets sys.path)
from pf_core import MUTANTS, VARIANTS, construct  # noqa: E402
from zz_core import Budget, ClaimFail, Inst  # noqa: E402

BUDGET = 60_000
TRIES = 3
VARS = list(VARIANTS)
if os.environ.get("PF_MUT"):
    VARS = list(MUTANTS)
if os.environ.get("PF_VARS"):
    VARS = os.environ["PF_VARS"].split(",")


def dump(I, P):
    return json.dumps({"m": I.m, "UP": list(I.UP), "edges": [list(e) for e in I.edges], "u": I.u, "v": I.v,
                       "P": list(P)})


def test(I, P, tag, rng, st, out):
    frames = ((I, list(P), "P"), (I, list(P)[::-1], "revP"), (I.reversed_instance(), list(P), "dual"))
    for J, Q, fr in frames:
        for var in VARS:
            for _ in range(TRIES):
                try:
                    res = construct(J, Q, var, rng)
                except ClaimFail as e:
                    st[var + " FAIL " + str(e)[:60]] += 1
                    out.write("FAIL %s %s %s %s %s\n" % (var, tag, fr, e, dump(J, Q)))
                    out.flush()
                    continue
                st[var + " " + res["branch"]] += 1
                st[var + " k=%02d" % res["k"]] += 1
                if res.get("C1 classes without tau-element"):
                    st[var + " C1 classes without tau-element>0"] += 1
    st["instances"] += 1


def run_planted(seed, secs, moves, log):
    from zz_design import BASES
    from run_planted import design_move, inst_move
    rng = random.Random(seed)
    st = Counter()
    out = open(log, "w", encoding="utf-8")
    t0 = time.time()
    last = t0
    names = sorted(BASES)
    while time.time() - t0 < secs:
        b = rng.choice(names)
        d = BASES[b](rng)
        I, P = d.build()
        if not I.p2():
            continue
        try:
            if I.shortest_walk(bound=len(P) - 1, budget=BUDGET) is not None:
                continue
        except Budget:
            continue
        test(I, P, "base-" + b, rng, st, out)
        for _ in range(moves):
            if time.time() - t0 > secs:
                break
            d2 = d.copy()
            if design_move(d2, rng) == "none":
                continue
            I2, P2 = d2.build()
            if not I2.p2():
                continue
            try:
                if I2.shortest_walk(bound=len(P2) - 1, budget=BUDGET) is not None:
                    continue
            except Budget:
                continue
            d, I, P = d2, I2, P2
            test(I, P, "dmove-" + b, rng, st, out)
        for _ in range(moves):
            if time.time() - t0 > secs:
                break
            try:
                kind, J = inst_move(I, P, rng)
            except ClaimFail:
                continue
            if J is None:
                continue
            try:
                if J.shortest_walk(bound=len(P) - 1, budget=BUDGET) is not None:
                    continue
            except Budget:
                continue
            I = J
            test(I, P, "imove-" + b, rng, st, out)
        if time.time() - last > 30:
            last = time.time()
            out.write("%.0f s %s\n" % (time.time() - t0, sorted(st.items())))
            out.flush()
    out.write("END %.0f s %s\n" % (time.time() - t0, sorted(st.items())))
    out.close()


def run_files(log, paths):
    rng = random.Random(1)
    st = Counter()
    out = open(log, "w", encoding="utf-8")
    for p in paths:
        o = json.load(open(p))
        if "m" not in o:
            o = o.get("inst", o)
        UP = [int(x, 16) if isinstance(x, str) else x for x in o["UP"]]
        P = o["P"]
        u = o["u"] if isinstance(o["u"], int) else P[0]
        v = o["v"] if isinstance(o["v"], int) else P[-1]
        I = Inst(o["m"], UP, [tuple(e) for e in o["edges"]], u, v, None)
        I.validate()
        if not I.p2():
            st["not P2"] += 1
            continue
        try:
            if I.shortest_walk(bound=len(P) - 1, budget=10 ** 6) is not None:
                st["not shortest"] += 1
                continue
        except Budget:
            st["budget"] += 1
            continue
        test(I, P, os.path.basename(p), rng, st, out)
    out.write("END %s\n" % sorted(st.items()))
    out.close()
    print(sorted(st.items()))


if __name__ == "__main__":
    if sys.argv[1] == "planted":
        run_planted(int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
    else:
        run_files(sys.argv[2], sys.argv[3:])
