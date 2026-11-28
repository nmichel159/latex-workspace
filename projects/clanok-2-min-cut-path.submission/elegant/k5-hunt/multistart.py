"""Multistart steepest descent (cells and ties, plateau moves, tabu) from random n x n block designs.
Records, per start, the best (k, cnt) reached; saves designs with k >= 5 and the overall best.
Usage: multistart.py SEED SECONDS N STEPS LOG"""
import itertools
import json
import random
import sys
import time

import kh_core  # noqa: F401  (sets the import path)
from gen import dump_json
from nbhd import cell_moves, ev, tie_moves
from sa_k5 import rand_block


def key(d):
    return json.dumps(d.to_json(), sort_keys=True)


def main():
    seed, secs, n, steps, log = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    rng = random.Random(seed)
    lg = open(log, "w", encoding="utf-8")
    t0 = time.time()
    finals = {}
    gbest = None
    start_no = 0
    while time.time() - t0 < secs:
        start_no += 1
        cur = rand_block(rng, n, 0.0, pstrict=rng.choice([0.0, 0.1, 0.2]))
        curv = ev(cur)
        if curv is None:
            continue
        best, bestv = cur, curv
        tabu = {key(cur)}
        for st in range(steps):
            if time.time() - t0 > secs:
                break
            cands = []
            for mv, d2 in itertools.chain(cell_moves(cur), tie_moves(cur)):
                if key(d2) in tabu:
                    continue
                v = ev(d2)
                if v is None:
                    continue
                if v[0] >= 5:
                    dump_json(d2, log + ".k5-%d.json" % start_no, k=v[0])
                    print("K5 FOUND start", start_no, mv, file=lg, flush=True)
                cands.append(((-v[0], v[1]), d2, v))
            if not cands:
                break
            cands.sort(key=lambda c: c[0])
            top = [c for c in cands if c[0] == cands[0][0]]
            sc, cur, curv = rng.choice(top)
            tabu.add(key(cur))
            if (-curv[0], curv[1]) < (-bestv[0], bestv[1]):
                best, bestv = cur, curv
        finals[bestv] = finals.get(bestv, 0) + 1
        if gbest is None or (-bestv[0], bestv[1]) < (-gbest[0], gbest[1]):
            gbest = bestv
            dump_json(best, log + ".best.json", k=bestv[0], cnt=bestv[1])
        print("t %.0f start %d best %s overall %s finals %s" % (time.time() - t0, start_no, bestv, gbest,
                                                              sorted(finals.items(), key=lambda t: (-t[0][0], t[0][1]))[:8]), file=lg, flush=True)


if __name__ == "__main__":
    main()
