"""Simulated annealing over hub-free designs (fh_abs) against Conjecture F or E.

Usage: fh_sa.py SEED SECONDS MODE LOG [START.json]
  MODE = F: objective = the larger of the two frames (primal (I, P) and dual (I^rev, P)), refined by the modes of that frame;
  MODE = E: objective = the smaller of the two frames.
Every state is a design whose instance satisfies P2, whose planted walk P is valid and shortest (exact solver).
Frame score: 100 * best + 5 * (second smallest mode) + (largest mode), modes capped at 30.
Saves LOG.best.json (design and instance of the best state) and LOG.recNN.json for each new record value NN >= 9.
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
from fh_core import fe, save_instance, least_k  # noqa: E402
from fh_abs import rand_design, move, build_checked  # noqa: E402
from gen import Abs  # noqa: E402


def frame_score(r):
    if r.get("mode") == "small":
        return 100 * r["k"]
    cb = r["col_best"][0] if r.get("col_best") else 30
    if r.get("col3_best") is not None:
        cb = min(cb, r["col3_best"])
    modes = sorted([min(cb, 30), min(r.get("row_k", 30), 30), min(r.get("rowx_best", 30), 30)])
    return 100 * r["best"] + 5 * modes[1] + modes[2]


def evaluate(d, mode):
    b = build_checked(d)
    if b is None:
        return None
    I, P = b
    Fv, Ev, r1, r2 = fe(I, P)
    s1, s2 = frame_score(r1), frame_score(r2)
    obj = max(s1, s2) if mode == "F" else min(s1, s2)
    return obj, Fv, Ev, I, P, r1, r2


def main():
    seed, secs, mode, log = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3], sys.argv[4]
    start = sys.argv[5] if len(sys.argv) > 5 else None
    rng = random.Random(seed)
    out = open(log, "w", encoding="utf-8")
    st = Counter()
    t0 = time.time()
    last = t0
    best_obj = -1
    best_val = 0
    T0, T1 = 60.0, 3.0

    def fresh():
        while True:
            if start:
                d = Abs.from_json(json.load(open(start, encoding="utf-8"))["design"])
            else:
                d = rand_design(rng, nties=rng.randint(2, 5))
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
        kind, d2 = move(d, rng)
        if d2 is None:
            st["move none"] += 1
            continue
        ev2 = evaluate(d2, mode)
        if ev2 is None:
            st["rejected (P2 / not shortest)"] += 1
            stall += 1
        else:
            obj2, Fv, Ev, I, P, r1, r2 = ev2
            st["valid states"] += 1
            st["F=%d" % Fv] += 1
            st["E=%d" % Ev] += 1
            val = Fv if mode == "F" else Ev
            if obj2 >= cur or rng.random() < math.exp((obj2 - cur) / T):
                d, ev, cur = d2, ev2, obj2
                st["accepted"] += 1
            if obj2 > best_obj:
                best_obj = obj2
                stall = 0
                rec = dict(design=d2.to_json(), F=Fv, E=Ev, obj=obj2, mode=mode, seed=seed, t=round(time.time() - t0),
                           primal={k: r1.get(k) for k in ("best", "k", "row_k", "rowx_best", "col_best", "col3_best",
                                                           "tiesA", "tiesB", "clA", "clB", "nmiddle")},
                           dual={k: r2.get(k) for k in ("best", "k", "row_k", "rowx_best", "col_best", "col3_best",
                                                         "tiesA", "tiesB", "clA", "clB", "nmiddle")})
                json.dump(rec, open(log + ".best.json", "w", encoding="utf-8"), default=str)
                save_instance(I, P, log + ".best.inst.json", F=Fv, E=Ev, design=d2.to_json())
                out.write("%.0f s new best obj %d F %d E %d primal %s dual %s r %d\n" % (
                    time.time() - t0, obj2, Fv, Ev, rec["primal"], rec["dual"], len(d2.word)))
                out.flush()
                if val > best_val:
                    best_val = val
                    if val >= 9:
                        save_instance(I, P, log + ".rec%02d.inst.json" % val, F=Fv, E=Ev, design=d2.to_json())
            else:
                stall += 1
        if stall > 3000:
            st["restarts"] += 1
            d, ev = fresh()
            cur = ev[0]
            stall = 0
        if time.time() - last > 30:
            last = time.time()
            out.write("%.0f s it %d cur %d best obj %d best val %d %s\n" % (time.time() - t0, it, cur, best_obj, best_val,
                                                                           sorted(st.items())))
            out.flush()
    out.write("END %.0f s it %d best obj %d best val %d %s\n" % (time.time() - t0, it, best_obj, best_val,
                                                                sorted(st.items())))
    out.close()


if __name__ == "__main__":
    main()
