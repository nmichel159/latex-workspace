"""Two-move neighbourhood (two cell moves of nbhd.py on different cells) of a design; histogram of (k, cnt), best moves, saves k >= 5.
Usage: nbhd2.py DESIGN.json OUT_PREFIX"""
import json
import sys
import time

import kh_core  # noqa: F401  (sets the import path)
from gen import Abs, dump_json
from nbhd import cell_moves, ev


def main():
    d = Abs.from_json(json.load(open(sys.argv[1], encoding="utf-8")))
    out = sys.argv[2]
    t0 = time.time()
    first = list(cell_moves(d))
    hist = {}
    best = []
    n = 0
    for i, (m1, d1) in enumerate(first):
        for m2, d2 in cell_moves(d1):
            if (m2[1], m2[2]) <= (m1[1], m1[2]):
                continue
            r = ev(d2)
            if r is None:
                continue
            n += 1
            hist[r] = hist.get(r, 0) + 1
            if r[0] >= 5:
                dump_json(d2, "%s-k5-%d.json" % (out, n), k=r[0])
                print("K5", m1, m2, flush=True)
            best.append((-r[0], r[1], m1, m2))
    best.sort()
    print("evaluated", n, "t %.0f" % (time.time() - t0))
    print("hist", sorted(hist.items(), key=lambda t: (-t[0][0], t[0][1]))[:10])
    for b in best[:8]:
        print(" ", (-b[0], b[1]), b[2], b[3])


if __name__ == "__main__":
    main()
