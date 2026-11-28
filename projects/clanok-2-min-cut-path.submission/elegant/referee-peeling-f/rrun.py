"""Runner for rc16.run (referee of peeling-f).

  rrun.py files LOG F1.json ...           saved instances (keys m, UP, edges, u, v, P)
  rrun.py planted SEED SECONDS MOVES LOG  planted families of checks/zz_design.py, moves of checks/run_planted.py
  rrun.py tiny LOG                        exhaustive: every instance with u, v and three more elements, every shortest walk
  rrun.py rand SEED SECONDS LOG           random instances with 6..9 elements, every shortest walk (at most 30)
Frames per instance: (I, P), (I, P with flipped positions), (reversed I, reversed P); TRIES random tie-breakings each.
Every mutant of rc16 is also run once per frame; its failures are counted, not reported as failures of the proof.
"""
import itertools
import json
import os
import random
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rc16  # noqa: E402  (puts checks/ on sys.path)
from zz_core import Budget, Inst  # noqa: E402

TRIES = 3
MUTS = ["noSig", "noRstar", "noRev", "kap3", "noUpK", "r2"]


def frames(I, P):
    return ((I, list(P), False, "P"), (I, list(P), True, "flip"), (I.reversed_instance(), list(P)[::-1], False, "dual"))


def dump(I, P):
    return json.dumps({"m": I.m, "UP": [hex(x) for x in I.UP], "edges": sorted(list(e) for e in I.edges), "u": I.u,
                       "v": I.v, "P": list(P)})


def test(I, P, tag, rng, st, out, muts=True):
    for J, Q, fl, fr in frames(I, P):
        for _ in range(TRIES):
            s = {}
            try:
                rc16.run(J, Q, rng, need_shortest=False, stats=s, flip=fl)
            except rc16.Fail as e:
                st["FAIL " + str(e)[:70]] += 1
                if st["dumped"] < 5:
                    st["dumped"] += 1
                    out.write("FAIL %s %s %s %s\n" % (tag, fr, e, dump(J, Q)))
                    out.flush()
                continue
            for k, v in s.items():
                st[k] += v
        if muts:
            for mu in MUTS:
                try:
                    rc16.run(J, Q, rng, mut=(mu,), need_shortest=False, flip=fl)
                    st["mut %s pass" % mu] += 1
                except rc16.Fail as e:
                    st["mut %s fail: %s" % (mu, str(e)[:50])] += 1
    st["instances"] += 1


def load(p):
    o = json.load(open(p))
    if "m" not in o:
        o = o.get("inst", o)
    UP = [int(x, 16) if isinstance(x, str) else x for x in o["UP"]]
    P = list(o["P"])
    u = o["u"] if isinstance(o.get("u"), int) else P[0]
    v = o["v"] if isinstance(o.get("v"), int) else P[-1]
    if P[0] != u:
        P = P[::-1]
    I = Inst(o["m"], UP, [tuple(e) for e in o["edges"]], u, v, None)
    return I, P


def run_files(log, paths):
    rng = random.Random(7)
    st = Counter()
    out = open(log, "w", encoding="utf-8")
    for p in paths:
        I, P = load(p)
        I.validate()
        if not I.p2():
            st["not P2"] += 1
            continue
        try:
            if I.shortest_walk(bound=len(P) - 1, budget=2 * 10 ** 6) is not None:
                st["not shortest"] += 1
                continue
        except Budget:
            st["budget"] += 1
            continue
        test(I, P, os.path.basename(p), rng, st, out)
        out.write("%s done %s\n" % (os.path.basename(p), sorted((k, v) for k, v in st.items() if k.startswith(("branch", "k=1")))))
        out.flush()
    out.write("END %s\n" % sorted(st.items()))
    out.close()
    print(sorted(st.items()))


def run_planted(seed, secs, moves, log):
    from zz_design import BASES
    from run_planted import design_move, inst_move
    rng = random.Random(seed)
    st = Counter()
    out = open(log, "w", encoding="utf-8")
    t0 = last = time.time()
    names = sorted(BASES)
    BUD = 60000

    def good(I, P):
        if not I.p2():
            return False
        try:
            return I.shortest_walk(bound=len(P) - 1, budget=BUD) is None
        except Budget:
            return False

    while time.time() - t0 < secs:
        b = rng.choice(names)
        d = BASES[b](rng)
        I, P = d.build()
        if not good(I, P):
            continue
        test(I, P, "base-" + b, rng, st, out, muts=rng.random() < 0.3)
        for _ in range(moves):
            if time.time() - t0 > secs:
                break
            d2 = d.copy()
            if design_move(d2, rng) == "none":
                continue
            I2, P2 = d2.build()
            if not good(I2, P2):
                continue
            d, I, P = d2, I2, P2
            test(I, P, "dmove-" + b, rng, st, out, muts=rng.random() < 0.3)
        for _ in range(moves):
            if time.time() - t0 > secs:
                break
            try:
                kind, J = inst_move(I, P, rng)
            except Exception:
                continue
            if J is None or not good(J, P):
                continue
            I = J
            test(I, P, "imove-" + b, rng, st, out, muts=rng.random() < 0.3)
        if time.time() - last > 60:
            last = time.time()
            out.write("%.0f s %s\n" % (time.time() - t0, sorted(st.items())))
            out.flush()
    out.write("END %.0f s %s\n" % (time.time() - t0, sorted(st.items())))
    out.close()


def closure(up):
    m = len(up)
    ch = True
    while ch:
        ch = False
        for i in range(m):
            for j in range(m):
                if up[i] >> j & 1 and up[j] & ~up[i]:
                    up[i] |= up[j]
                    ch = True
    return up


def walks_of(I, cap=30):
    try:
        W = I.shortest_walk(budget=10 ** 5)
    except Budget:
        return []
    if W is None:
        return []
    return I.all_shortest(len(W) - 1, cap=cap)


def run_tiny(log):
    """u = 0, v = 1, middle 2, 3, 4: every preorder (u bottom, v top) and every set R of strict pairs."""
    rng = random.Random(3)
    st = Counter()
    out = open(log, "w", encoding="utf-8")
    mids = [2, 3, 4]
    pairs = [(i, j) for i in mids for j in mids if i != j]
    seen = set()
    for mask in range(1 << len(pairs)):
        up = [1 << i for i in range(5)]
        up[0] = 0b11111
        for i in mids:
            up[i] |= 1 << 1
        for k, (i, j) in enumerate(pairs):
            if mask >> k & 1:
                up[i] |= 1 << j
        up = closure(up)
        key = tuple(up)
        if key in seen:
            continue
        seen.add(key)
        I0 = Inst(5, up, [], 0, 1)
        strict = [(a, b) for a in range(5) for b in range(5) if I0.lt(a, b)]
        st["preorders"] += 1
        for em in range(1 << len(strict)):
            E = [strict[k] for k in range(len(strict)) if em >> k & 1]
            I = Inst(5, up, E, 0, 1)
            if not I.p2():
                continue
            st["instances P2"] += 1
            for W in walks_of(I):
                test(I, W, "tiny", rng, st, out, muts=False)
    out.write("END %s\n" % sorted(st.items()))
    out.close()
    print(sorted(st.items()))


def run_rand(seed, secs, log):
    rng = random.Random(seed)
    st = Counter()
    out = open(log, "w", encoding="utf-8")
    t0 = time.time()
    while time.time() - t0 < secs:
        m = rng.randint(6, 9)
        up = [1 << i for i in range(m)]
        up[0] = (1 << m) - 1
        p = rng.uniform(0.05, 0.5)
        for i in range(2, m):
            up[i] |= 1 << 1
            for j in range(2, m):
                if i != j and rng.random() < p:
                    up[i] |= 1 << j
        up = closure(up)
        I0 = Inst(m, up, [], 0, 1)
        strict = [(a, b) for a in range(m) for b in range(m) if I0.lt(a, b)]
        pe = rng.uniform(0.1, 0.6)
        E = [e for e in strict if rng.random() < pe]
        I = Inst(m, up, E, 0, 1)
        if not I.p2():
            st["not P2"] += 1
            continue
        for W in walks_of(I):
            test(I, W, "rand", rng, st, out, muts=False)
    out.write("END %s\n" % sorted(st.items()))
    out.close()
    print(sorted(st.items()))


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "files":
        run_files(a[2], a[3:])
    elif a[1] == "planted":
        run_planted(int(a[2]), float(a[3]), int(a[4]), a[5])
    elif a[1] == "tiny":
        run_tiny(a[2])
    else:
        run_rand(int(a[2]), float(a[3]), a[4])
