"""Simulated annealing over hub-free designs (fh_abs) against Conjecture F or E; frame value includes the trivial formula.

Usage: fh_sa2.py SEED SECONDS MODE LOG RMIN RMAX [START.json]
  frame value v(I, P) = least of column mode (two or three middle rows), row mode, extended row mode and the trivial
  formula (one element per class of A_P, or of B_P); see f-hunt.md, Section 1.
  MODE = F: objective = the larger of v(I, P) and v(I^rev, P);  MODE = E: the smaller.
Every state is a design whose instance satisfies P2, whose planted walk P is valid and shortest (exact solver).
Saves LOG.best.json, LOG.best.inst.json and LOG.recNN.inst.json for each new record value NN >= 9.
"""
import json
import math
import os
import random
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fh_core  # noqa: E402
import fh_abs  # noqa: E402
from fh_core import fe, save_instance  # noqa: E402
from fh_abs import rand_design, build_checked  # noqa: E402
from gen import Abs  # noqa: E402

REQ_TIES = int(os.environ.get("FH_REQ_TIES", "0"))  # if > 0: only frames with that many tie classes in A_P and in B_P
REQ_FAR = int(os.environ.get("FH_REQ_FAR", "0"))  # if 1: only frames with a far pair of middle rows (column mode defined)
KEYS = ("best", "trivial", "k", "row_k", "rowx_best", "col_best", "col3_best", "tiesA", "tiesB", "clA", "clB", "nmiddle")


def modes(r):
    if r.get("mode") == "small":
        return [r["k"]] * 3
    cb = r["col_best"][0] if r.get("col_best") else 30
    if r.get("col3_best") is not None:
        cb = min(cb, r["col3_best"])
    return sorted([min(cb, 30), min(r.get("row_k", 30), 30), min(r.get("rowx_best", 30), 30), min(r["trivial"], 30)])


def fval(r):
    return min(r["best"], r["trivial"])


def frame_score(r):
    m = modes(r)
    return 100 * m[0] + 5 * m[1] + m[2]


def prune(d):
    live = set(d.cls)
    d.strict = {(x, y) for x, y in d.strict if x in live and y in live}


def evaluate(d, mode):
    prune(d)
    b = build_checked(d)
    if b is None:
        return None
    I, P = b
    _, _, r1, r2 = fe(I, P)

    def penalty(r):
        """1000 if the frame is outside the required regime (kept as a state, never a record)."""
        if r.get("mode") == "small":
            return 1000 if (REQ_TIES or REQ_FAR) else 0
        if REQ_TIES and (r["tiesA"] < REQ_TIES or r["tiesB"] < REQ_TIES):
            return 1000
        if REQ_FAR and not r.get("col_best"):
            return 1000
        return 0

    p1, p2 = penalty(r1), penalty(r2)
    v1, v2 = fval(r1), fval(r2)
    s1, s2 = frame_score(r1) - p1, frame_score(r2) - p2
    w1, w2 = (0 if p1 else v1), (0 if p2 else v2)
    if mode == "F":
        obj = max(s1, s2)
        val = max(w1, w2)
    else:
        obj = min(s1, s2)
        val = min(w1, w2)
    return obj, val, v1, v2, I, P, r1, r2


def move(d, rng, rmin, rmax):
    x = rng.random()
    if x < 0.55:
        e = d.copy()
        k = fh_abs.mutate(e, rng)
        return k, (None if k == "none" else e)
    if x < 0.65:
        e = d.copy()
        k = fh_abs.untie(e, rng)
        return k, (None if k == "none" else e)
    if x < 0.78:
        e = d.copy()
        k = fh_abs.retie(e, rng)
        return k, (None if k == "none" else e)
    if x < 0.89:
        return "insert", fh_abs.insert(d, rng, rmax=rmax)
    return "delete", fh_abs.delete(d, rng, rmin=rmin)


def main():
    seed, secs, mode, log = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3], sys.argv[4]
    rmin, rmax = int(sys.argv[5]), int(sys.argv[6])
    start = sys.argv[7] if len(sys.argv) > 7 else None
    rng = random.Random(seed)
    out = open(log, "w", encoding="utf-8")
    st = Counter()
    t0 = time.time()
    last = t0
    best_obj = -1
    best_val = 0
    T0, T1 = float(os.environ.get("FH_T0", "20")), float(os.environ.get("FH_T1", "2"))

    def fresh():
        while True:
            if start:
                o = json.load(open(start, encoding="utf-8"))
                d = Abs.from_json(o["design"])
            else:
                d = rand_design(rng, r=rng.randint(rmin, rmax), nties=rng.randint(3, 8))
            ev = evaluate(d, mode)
            st["fresh tries"] += 1
            if ev is not None:
                return d, ev

    d, ev = fresh()
    cur = ev[0]
    stall = 0
    it = 0
    while time.time() - t0 < secs:
        it += 1
        frac = min(1.0, (time.time() - t0) / secs)
        T = T0 * (T1 / T0) ** frac
        kind, d2 = move(d, rng, rmin, rmax)
        if d2 is None:
            st["move none"] += 1
            continue
        ev2 = evaluate(d2, mode)
        if ev2 is None:
            st["rejected"] += 1
            stall += 1
            continue
        obj2, val, v1, v2, I, P, r1, r2 = ev2
        st["valid"] += 1
        st["val=%d" % val] += 1
        if obj2 >= cur or rng.random() < math.exp((obj2 - cur) / T):
            d, ev, cur = d2, ev2, obj2
            st["accepted"] += 1
        if obj2 > best_obj:
            best_obj = obj2
            stall = 0
            rec = dict(design=d2.to_json(), val=val, vals=[v1, v2], obj=obj2, mode=mode, seed=seed, t=round(time.time() - t0),
                       primal={k: r1.get(k) for k in KEYS}, dual={k: r2.get(k) for k in KEYS})
            json.dump(rec, open(log + ".best.json", "w", encoding="utf-8"), default=str)
            save_instance(I, P, log + ".best.inst.json", val=val, vals=[v1, v2], mode=mode, design=d2.to_json())
            out.write("%.0f s new best obj %d val %d v %s r %d m %d q %d primal %s dual %s\n" % (
                time.time() - t0, obj2, val, [v1, v2], len(d2.word), I.m, len(P) - 1, rec["primal"], rec["dual"]))
            out.flush()
            if val > best_val:
                best_val = val
                if val >= 9:
                    save_instance(I, P, log + ".rec%02d.inst.json" % val, val=val, vals=[v1, v2], mode=mode,
                                  design=d2.to_json())
        else:
            stall += 1
        if stall > 4000:
            st["restarts"] += 1
            d, ev = fresh()
            cur = ev[0]
            stall = 0
        if time.time() - last > 60:
            last = time.time()
            out.write("%.0f s it %d cur %d r %d best obj %d best val %d %s\n" % (
                time.time() - t0, it, cur, len(d.word), best_obj, best_val, sorted(st.items())))
            out.flush()
    out.write("END %.0f s it %d best obj %d best val %d %s\n" % (time.time() - t0, it, best_obj, best_val,
                                                                sorted(st.items())))
    out.close()


if __name__ == "__main__":
    main()
