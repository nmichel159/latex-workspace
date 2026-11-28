"""Steepest descent with plateau moves and a tabu list over the full one-move neighbourhood of nbhd.py (cells, ties).
Objective: (k desc, cnt asc) with k = least size of a working set over all of Q (k <= 4 searched).  Saves the best design and any k >= 5.
Usage: descent.py SEED SECONDS START.json LOG"""
import itertools
import json
import random
import sys
import time

import kh_core  # noqa: F401  (sets the import path)
from gen import Abs, dump_json
from nbhd import cell_moves, ev, tie_moves


def key(d):
    return json.dumps(d.to_json(), sort_keys=True)


def main():
    seed, secs, start, log = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3], sys.argv[4]
    rng = random.Random(seed)
    t0 = time.time()
    lg = open(log, "w", encoding="utf-8")
    cur = Abs.from_json(json.load(open(start, encoding="utf-8")))
    curv = ev(cur)
    best, bestv = cur.copy(), curv
    tabu = {key(cur)}
    step = 0
    print("start", curv, file=lg, flush=True)
    while time.time() - t0 < secs:
        step += 1
        cands = []
        for mv, d2 in itertools.chain(cell_moves(cur), tie_moves(cur)):
            if key(d2) in tabu:
                continue
            r = ev(d2)
            if r is None:
                continue
            if r[0] >= 5:
                dump_json(d2, log + ".k5.json", k=r[0])
                print("K5 FOUND", mv, file=lg, flush=True)
            cands.append(((-r[0], r[1]), mv, d2, r))
            if time.time() - t0 > secs:
                break
        if not cands:
            break
        cands.sort(key=lambda t: t[0])
        top = [c for c in cands if c[0] == cands[0][0]]
        sc, mv, d2, r = rng.choice(top)
        cur, curv = d2, r
        tabu.add(key(cur))
        if (-r[0], r[1]) < (-bestv[0], bestv[1]):
            best, bestv = cur.copy(), r
            dump_json(best, log + ".best.json", k=r[0], cnt=r[1])
        print("t %.0f step %d move %s now %s best %s ties %d" % (time.time() - t0, step, mv, r, bestv, len(cur.cls) - len(set(cur.cls))),
              file=lg, flush=True)
    print("end", bestv, file=lg, flush=True)


if __name__ == "__main__":
    main()
