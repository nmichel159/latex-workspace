"""Distribution of the modes of the frame on random hub-free designs that pass (P2, P shortest).

Usage: sample_modes.py SEED SECONDS RMIN RMAX [block|mixed|any]
Prints counters of (row mode, extended row mode, column mode, trivial) for the primal frame and the joint maxima.
"""
import os
import random
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fh_core  # noqa: E402
from fh_core import fe  # noqa: E402
from fh_abs import rand_design, build_checked  # noqa: E402


def main():
    seed, secs, rmin, rmax = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    kind = sys.argv[5] if len(sys.argv) > 5 else "any"
    rng = random.Random(seed)
    t0 = time.time()
    st = Counter()
    mx = Counter()
    while time.time() - t0 < secs:
        block = None if kind == "any" else (kind == "block")
        d = rand_design(rng, r=rng.randint(rmin, rmax), nties=rng.randint(int(os.environ.get("FH_TMIN", "2")), int(os.environ.get("FH_TMAX", "10"))), block=block)
        b = build_checked(d)
        st["tried"] += 1
        if b is None:
            continue
        I, P = b
        st["passed"] += 1
        _, _, r1, r2 = fe(I, P)
        for r in (r1, r2):
            if r.get("mode") == "small":
                st["small"] += 1
                continue
            cb = r["col_best"][0] if r.get("col_best") else 99
            if r.get("col3_best") is not None:
                cb = min(cb, r["col3_best"])
            key = (r["row_k"], r["rowx_best"], cb, r["trivial"])
            for name, val in zip(("row", "rowx", "col", "triv"), key):
                mx[name] = max(mx[name], val if val < 99 else 0)
            m2 = min(r["rowx_best"], cb)
            mx["min(rowx,col)"] = max(mx["min(rowx,col)"], m2)
            mx["min(all)"] = max(mx["min(all)"], min(m2, r["row_k"], r["trivial"]))
            st["rowx=%d" % r["rowx_best"]] += 1
            st["col=%s" % (cb if cb < 99 else "-")] += 1
    print(kind, rmin, rmax, sorted(st.items()), "maxima", dict(mx))


if __name__ == "__main__":
    main()
