"""Tests of the construction of gp_core.analyse.

  gp_run.py files F1.json ...                      saved designs (gen.Abs JSON); P is the planted walk, claimed shortest
  gp_run.py planted SEED SECONDS MOVES LOG [BASE]  planted families of checks/zz_design.py with the design and instance moves
                                                   of checks/run_planted.py; P verified shortest by the exact solver
  gp_run.py rand SEED SECONDS LOG                  random gen.rand_abs designs (mixed words, strict cells, ties); kept only if
                                                   P2 holds and P is shortest
For every instance it records: the mode, the number k of distinct elements, whether the down-set is correct, the claim
maximum (non-strict regular B-contacts of a middle row), ties.  A wrong down-set, or k > 12 in a tie-free instance, or a
claim maximum > 2 in a tie-free instance, is printed in full ("FAIL").
"""
import json
import os
import random
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gp_core  # noqa: E402,F401  (sets sys.path)
from gp_core import analyse  # noqa: E402
from zz_core import Budget, ClaimFail  # noqa: E402

BUDGET = 60_000
NTIES = 0  # rand mode: if > 0, 1..NTIES ties among the highs and 1..NTIES among the lows


def judge(res, st, out, tag):
    # Theorem D needs only: no two elements of A_P tied (ties in B_P allowed); the dual run passes the reversed instance
    tiefree = res["tiesA"] == 0
    key = "Atiefree" if tiefree else "Aties"
    if res["tiesB"]:
        key += "/Bties"
    st[key + " instances"] += 1
    st[key + " mode " + res["mode"]] += 1
    if res["mode"] == "small":
        return
    st[key + " k=%d" % res["k"]] += 1
    bad = []
    if not res.get("k_ok", True):
        bad.append("wrong down-set")
    if not res.get("row_ok", True) and res["mode"] == "row":
        bad.append("row down-set wrong")
    if not res.get("thr_ok", True):
        bad.append("threshold FR wrong")
    if tiefree and res["k"] > 12:
        bad.append("k > 12")
    if tiefree and res.get("claim_max", 0) > 2:
        bad.append("claim > 2")
    # Proposition prop:pa-one-side with ties: at most 12 + w elements, w = classes of A_P with two or more elements
    if res["mode"] in ("column", "row") and res["k"] > 12 + res["tiesA"]:
        bad.append("k > 12 + w")
    st["k - w <= %d" % (res["k"] - res["tiesA"])] += 1
    if tiefree and res.get("reg_inside", 0) > 0 and res["r*"] - res["l*"] > 4:
        bad.append("regular column inside the middle")
    st[key + " claim_max=%d" % res.get("claim_max", 0)] += 1
    if "primal_best" in res:
        st[key + " primal_best=%d" % res["primal_best"]] += 1
    st[key + " claim_cls=%d" % res.get("claim_max_cls", 0)] += 1
    if bad:
        st[key + " FAIL"] += 1
        out.write("FAIL %s %s %s\n" % (tag, bad, json.dumps({k: v for k, v in res.items()}, default=str)))
        out.flush()


def run_files(paths):
    from rect import load
    st = Counter()
    for p in paths:
        d, I, P = load(p)
        res = analyse(I, P)
        judge(res, st, sys.stdout, p)
        print(os.path.basename(p), {k: res[k] for k in res if k in ("nA", "nB", "clA", "clB", "mode", "k", "k_ok", "row_k",
                                                                    "claim_max", "claim_max_cls", "nmiddle", "l*", "r*",
                                                                    "col_best", "nirreg")})
    print(sorted(st.items()))


def run_planted(seed, secs, moves, log, base):
    from zz_design import BASES
    from run_planted import design_move, inst_move
    rng = random.Random(seed)
    st = Counter()
    out = open(log, "w", encoding="utf-8")
    t0 = time.time()

    def test(I, P, tag):
        try:
            res = analyse(I, P)
        except ClaimFail as e:
            st["claimfail " + str(e)[:40]] += 1
            return
        judge(res, st, out, tag)
        # also the reversed walk, and the dual (reversed instance, same walk)
        res2 = analyse(I, list(P)[::-1])
        judge(res2, st, out, tag + "/rev")
        res3 = analyse(I.reversed_instance(), P)
        judge(res3, st, out, tag + "/dual")
        st["min(primal, dual) k=%d" % min(res.get("k", 99), res3.get("k", 99))] += 1

    last = t0
    while time.time() - t0 < secs:
        b = base or rng.choice(["B", "A", "stair", "ties", "small", "mix", "cross", "allstrict", "kappa", "two", "margin2", "far2"])
        d = BASES[b](rng)
        I, P = d.build()
        if not I.p2():
            continue
        try:
            if I.shortest_walk(bound=len(P) - 1, budget=BUDGET) is not None:
                continue
        except Budget:
            continue
        test(I, P, "base-" + b)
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
            test(I, P, "dmove-" + b)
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
            test(I, P, "imove-" + b)
        if time.time() - last > 20:
            last = time.time()
            out.write("%.0f s %s\n" % (time.time() - t0, sorted(st.items())))
            out.flush()
    out.write("END %.0f s %s\n" % (time.time() - t0, sorted(st.items())))
    out.close()


def run_rand(seed, secs, log):
    from gen import rand_abs
    rng = random.Random(seed)
    st = Counter()
    out = open(log, "w", encoding="utf-8")
    t0 = time.time()
    last = t0
    while time.time() - t0 < secs:
        d = rand_abs(rng, r=rng.randint(8, 14), pstrict=rng.uniform(0, 0.4), pA=rng.uniform(0.3, 0.7))
        if NTIES > 0:
            # ties on both sides
            Es, Fs = d.E(), d.F()
            for grp in (Es, Fs):
                for _ in range(rng.randint(1, NTIES)):
                    if len(grp) >= 2:
                        p, q = rng.sample(grp, 2)
                        d.tie(p, q)
        elif rng.random() < 0.4:
            Es, Fs = d.E(), d.F()
            for _ in range(rng.randint(1, 3)):
                grp = Es if rng.random() < 0.5 else Fs
                if len(grp) >= 2:
                    p, q = rng.sample(grp, 2)
                    d.tie(p, q)
        try:
            I, P = d.build()
            if not I.p2() or not I.is_valid_walk(P, I.label_of(P)):
                continue
            if I.shortest_walk(bound=len(P) - 1, budget=BUDGET) is not None:
                st["not shortest"] += 1
                continue
        except Budget:
            continue
        except ClaimFail:
            continue
        res = analyse(I, P)
        judge(res, st, out, "rand " + json.dumps(d.to_json()))
        res3 = analyse(I.reversed_instance(), P)
        judge(res3, st, out, "rand-dual " + json.dumps(d.to_json()))
        st["min(primal, dual) k=%d" % min(res.get("k", 99), res3.get("k", 99))] += 1
        if res.get("claim_max", 0) > 2:
            out.write("CLAIM3 %s %s\n" % (json.dumps(d.to_json()), json.dumps(res, default=str)))
        if time.time() - last > 20:
            last = time.time()
            out.write("%.0f s %s\n" % (time.time() - t0, sorted(st.items())))
            out.flush()
    out.write("END %.0f s %s\n" % (time.time() - t0, sorted(st.items())))
    out.close()


if __name__ == "__main__":
    if sys.argv[1] == "files":
        run_files(sys.argv[2:])
    elif sys.argv[1] == "planted":
        run_planted(int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), sys.argv[5],
                    sys.argv[6] if len(sys.argv) > 6 else None)
    else:
        NTIES = int(sys.argv[5]) if len(sys.argv) > 5 else 0
        run_rand(int(sys.argv[2]), float(sys.argv[3]), sys.argv[4])
