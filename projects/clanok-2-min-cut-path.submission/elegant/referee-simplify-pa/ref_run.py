"""Planted families with hill climbing, checked by refcheck.check (the referee's own check of the rewritten proof).

Usage: ref_run.py SEED BASE SECONDS MOVES LOG      BASE as in checks/zz_design.BASES; REF_MUT selects a mutation.
Instances come from checks/zz_design.py and the moves of checks/run_planted.py (imported read-only); every instance is
validated, P2-checked and P verified shortest by the exact solver.  The check runs on P, P reversed, the reversed instance
and both.  Counterexamples (at most 6) are written next to the log.
"""
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import refcheck  # noqa: E402  (puts checks/ on sys.path)
from refcheck import Fail, check  # noqa: E402
from zz_core import Budget, ClaimFail  # noqa: E402
from zz_design import BASES  # noqa: E402
import run_planted  # noqa: E402

BUDGET = 60_000


def test4(I, P, rng, st, fails, tag, logf):
    J = I.reversed_instance()
    for nm, K, Q in (("id", I, P), ("rev", I, P[::-1]), ("op", J, P), ("oprev", J, P[::-1])):
        st["walks"] = st.get("walks", 0) + 1
        try:
            check(K, Q, rng, st)
        except Fail as e:
            fails.append((tag, nm, str(e)))
            if len(fails) <= 6:
                with open(logf + ".ce%d.json" % len(fails), "w", encoding="utf-8") as f:
                    json.dump(dict(m=K.m, up=[hex(x) for x in K.UP], edges=sorted(K.edges), u=K.u, v=K.v, P=Q, fail=str(e)), f)


def save(logf, base, seed, t0, st, fails):
    with open(logf, "w", encoding="utf-8") as lg:
        print("base", base, "seed", seed, "mut", sorted(refcheck.MUT), "time", round(time.time() - t0, 1), file=lg)
        for k in sorted(st):
            print(k, st[k], file=lg)
        print("FAILURES", len(fails), file=lg)
        for fl in fails[:10]:
            print("  ", fl, file=lg)


def main():
    seed, base, secs, moves, logf = int(sys.argv[1]), sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    rng = random.Random(seed)
    st, fails = {}, []
    t0 = time.time()
    while time.time() - t0 < secs:
        d = BASES[base](rng)
        I, P = d.build()
        I.validate()
        if not I.p2():
            continue
        try:
            if I.shortest_walk(bound=len(P) - 1, budget=BUDGET) is not None:
                continue
        except Budget:
            continue
        st["base instances"] = st.get("base instances", 0) + 1
        test4(I, P, rng, st, fails, "base", logf)
        na = 0
        for _ in range(moves):
            if time.time() - t0 > secs:
                break
            d2 = d.copy()
            if run_planted.design_move(d2, rng) == "none":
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
            na += 1
            if na % 6 == 0:
                test4(I, P, rng, st, fails, "dmove", logf)
        test4(I, P, rng, st, fails, "dsat", logf)
        na = 0
        for _ in range(moves):
            if time.time() - t0 > secs:
                break
            try:
                kind, J = run_planted.inst_move(I, P, rng)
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
            na += 1
            if na % 6 == 0:
                test4(I, P, rng, st, fails, "imove", logf)
        test4(I, P, rng, st, fails, "isat", logf)
        try:
            others = I.all_shortest(len(P) - 1, cap=6)
        except RecursionError:
            others = []
        for Q in others:
            if Q != P:
                st["other shortest walks"] = st.get("other shortest walks", 0) + 1
                test4(I, Q, rng, st, fails, "other", logf)
        save(logf, base, seed, t0, st, fails)
    save(logf, base, seed, t0, st, fails)


if __name__ == "__main__":
    main()
