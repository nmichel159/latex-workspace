"""Simulated annealing over planted instances (checks/zz_design bases, design moves and instance moves of
checks/run_planted) against Conjecture F or E.

Usage: fh_sa_inst.py SEED SECONDS MODE LOG
  State: an instance I with its planted walk P (P2, P valid and shortest by the exact solver).
  Move: one instance move (run_planted.inst_move), or with probability 0.1 a fresh design (random base, a few design moves).
  Objective and frame value as in fh_sa2.py (least of the three modes of the frame and the trivial formula; F = larger of
  the two frames, E = smaller).
Saves LOG.best.inst.json and LOG.recNN.inst.json for each new record value NN >= 9.
"""
import math
import os
import random
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fh_core  # noqa: E402
from fh_core import fe, save_instance, Budget, ClaimFail  # noqa: E402
from fh_sa2 import fval, frame_score, KEYS  # noqa: E402
from zz_design import BASES  # noqa: E402
from run_planted import design_move, inst_move  # noqa: E402

NAMES = ["B", "A", "stair", "ties", "small", "mix", "cross", "allstrict", "kappa", "two", "margin2", "far2"]


def ok(I, P):
    try:
        return fh_core.shortest_ok(I, P)
    except (Budget, ClaimFail):
        return False


def score(I, P, mode):
    _, _, r1, r2 = fe(I, P)
    v1, v2 = fval(r1), fval(r2)
    s1, s2 = frame_score(r1), frame_score(r2)
    if mode == "F":
        return max(s1, s2), max(v1, v2), v1, v2, r1, r2
    return min(s1, s2), min(v1, v2), v1, v2, r1, r2


def fresh(rng, st):
    while True:
        b = rng.choice(NAMES)
        d = BASES[b](rng)
        for _ in range(rng.randint(0, 12)):
            d2 = d.copy()
            try:
                if design_move(d2, rng) == "none":
                    continue
                I, P = d2.build()
            except Exception:  # noqa: BLE001
                continue
            if ok(I, P):
                d = d2
        st["fresh tries"] += 1
        try:
            I, P = d.build()
        except Exception:  # noqa: BLE001
            continue
        if ok(I, P):
            return b, I, list(P)


def main():
    seed, secs, mode, log = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3], sys.argv[4]
    rng = random.Random(seed)
    out = open(log, "w", encoding="utf-8")
    st = Counter()
    t0 = time.time()
    last = t0
    best_obj, best_val = -1, 0
    T0, T1 = float(os.environ.get("FH_T0", "20")), float(os.environ.get("FH_T1", "2"))
    base, I, P = fresh(rng, st)
    cur = score(I, P, mode)[0]
    stall = 0
    it = 0
    while time.time() - t0 < secs:
        it += 1
        T = T0 * (T1 / T0) ** min(1.0, (time.time() - t0) / secs)
        if rng.random() < 0.03:
            b2, J, P2 = fresh(rng, st)
            st["jump"] += 1
        else:
            try:
                kind, J = inst_move(I, P, rng)
            except Exception:  # noqa: BLE001
                st["move error"] += 1
                continue
            if J is None:
                st["move none"] += 1
                continue
            b2, P2 = base, P
            if not ok(J, P2):
                st["rejected"] += 1
                stall += 1
                continue
        try:
            obj2, val, v1, v2, r1, r2 = score(J, P2, mode)
        except Exception as e:  # noqa: BLE001
            st["score error %s" % type(e).__name__] += 1
            continue
        st["valid"] += 1
        st["val=%d" % val] += 1
        if obj2 >= cur or rng.random() < math.exp((obj2 - cur) / T):
            base, I, P, cur = b2, J, P2, obj2
            st["accepted"] += 1
        if obj2 > best_obj:
            best_obj = obj2
            stall = 0
            save_instance(J, P2, log + ".best.inst.json", val=val, vals=[v1, v2], mode=mode, base=b2,
                          primal={k: r1.get(k) for k in KEYS}, dual={k: r2.get(k) for k in KEYS})
            out.write("%.0f s new best obj %d val %d v %s base %s m %d q %d primal %s dual %s\n" % (
                time.time() - t0, obj2, val, [v1, v2], b2, J.m, len(P2) - 1, {k: r1.get(k) for k in KEYS},
                {k: r2.get(k) for k in KEYS}))
            out.flush()
            if val > best_val:
                best_val = val
                if val >= 9:
                    save_instance(J, P2, log + ".rec%02d.inst.json" % val, val=val, vals=[v1, v2], mode=mode, base=b2)
        else:
            stall += 1
        if stall > 600:
            st["restarts"] += 1
            base, I, P = fresh(rng, st)
            cur = score(I, P, mode)[0]
            stall = 0
        if time.time() - last > 60:
            last = time.time()
            out.write("%.0f s it %d cur %d m %d best obj %d best val %d %s\n" % (
                time.time() - t0, it, cur, I.m, best_obj, best_val, sorted(st.items())))
            out.flush()
    out.write("END %.0f s it %d best obj %d best val %d %s\n" % (time.time() - t0, it, best_obj, best_val,
                                                                sorted(st.items())))
    out.close()


if __name__ == "__main__":
    main()
