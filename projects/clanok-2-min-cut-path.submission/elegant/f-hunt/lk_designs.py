"""Least number of distinct elements over all atoms, article atoms versus the larger set of k5-hunt, on saved designs.

Usage: lk_designs.py FILE.json [FILE.json ...]   (a design JSON of min-formula/k5-hunt, or a record JSON with key "design")
Prints for each: r, m, P shortest, least k with article atoms (dn x, Q - up x, dn x - [x], FR, ER) and with k5 atoms
(adds Q - (up x - [x]) and EP), and the frame values of f-hunt.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fh_core  # noqa: E402
from fh_core import fe, least_k, shortest_ok  # noqa: E402
from gen import Abs  # noqa: E402


def main():
    for path in sys.argv[1:]:
        o = json.load(open(path, encoding="utf-8"))
        if "design" in o:
            o = o["design"]
        d = Abs.from_json(o)
        if not d.repair():
            print(path, "repair failed")
            continue
        I, P = d.build()
        try:
            sh = shortest_ok(I, P)
        except Exception as e:  # noqa: BLE001
            sh = repr(e)
        ka = least_k(I, 6, "article")
        kk = least_k(I, 6, "k5")
        F, E, r1, r2 = fe(I, P)
        v1 = min(r1["best"], r1["trivial"])
        v2 = min(r2["best"], r2["trivial"])
        print("%s r %d m %d q %d shortest %s | least k article %d (reps %d, front %d) k5 %d | frames raw %d %d, with trivial %d %d"
              % (os.path.basename(path), len(d.word), I.m, len(P) - 1, sh, ka[0], ka[1], ka[2], kk[0], r1["best"],
                 r2["best"], v1, v2), flush=True)


if __name__ == "__main__":
    main()
