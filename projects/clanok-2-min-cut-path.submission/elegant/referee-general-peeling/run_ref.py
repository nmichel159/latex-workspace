"""Runner of the referee checks (ref_core.py).

Usage:
  run_ref.py planted SEED SECONDS LOG [MOVES]   planted families of checks/zz_design.py with the design and instance moves of
                                                checks/run_planted.py (imported read only; nothing is written there)
  run_ref.py random SEED SECONDS LOG            own random designs (cores, contacts, ties on both sides, strict pairs)
  run_ref.py saved LOG                          saved survivor-chain instances of the solver (data only)
  run_ref.py exhaustive LOG                     all instances with three middle elements (m = 5)

Every analysed walk is a shortest valid walk (checked with the exact solver of checks/zz_core.py); it is analysed on P, on its
reversal, on the reversed instance, and on both.  Walks found not shortest are analysed into a separate counter (sensitivity:
the statements need shortest walks, so failures there show that the checks can fail).
"""
import itertools
import json
import os
import random
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKS = os.path.normpath(os.path.join(HERE, "..", "..", "checks"))
sys.path.insert(0, HERE)
sys.path.insert(1, CHECKS)
from ref_core import check_all  # noqa: E402
from zz_core import Budget, ClaimFail, Inst  # noqa: E402

BUDGET = 60_000


def frames(I, P):
    J = I.reversed_instance()
    return ((I, P), (I, P[::-1]), (J, P), (J, P[::-1]))


CONJ = bool(os.environ.get("REF_CONJ"))


def analyse4(I, P, rng, st, sens=True):
    for K, Q in frames(I, P):
        check_all(K.m, K.UP, K.edges, K.u, K.v, Q, rng, st, sens, conj=CONJ)
        st["frames analysed"] += 1


def save(logf, head, st, ns):
    with open(logf, "w", encoding="utf-8") as f:
        print(head, file=f)
        print("== shortest walks", file=f)
        for k in sorted(st):
            print(k, st[k], file=f)
        print("== FAILURES (shortest):", sum(v for k, v in st.items() if k.startswith("FAIL")), file=f)
        print("== non-shortest valid walks (sensitivity)", file=f)
        for k in sorted(ns):
            print(k, ns[k], file=f)


def shortest_of(I, P):
    """True if P is shortest, False if not, None if the budget is exceeded."""
    try:
        return I.shortest_walk(bound=len(P) - 1, budget=BUDGET) is None
    except Budget:
        return None


def planted(seed, secs, logf, moves=40):
    from zz_design import BASES
    from run_planted import design_move, inst_move
    rng = random.Random(seed)
    st, ns = Counter(), Counter()
    t0 = time.time()
    names = sorted(BASES)
    if os.environ.get("REF_BASES"):
        names = os.environ["REF_BASES"].split(",")
    rounds = 0
    while time.time() - t0 < secs:
        base = names[rounds % len(names)]
        rounds += 1
        d = BASES[base](rng)
        I, P = d.build()
        if not I.p2():
            st["base P2 fails"] += 1
            continue
        s = shortest_of(I, P)
        if not s:
            if s is False:
                analyse4(I, P, rng, ns)
            st["base not shortest or budget"] += 1
            continue
        st["instances " + base] += 1
        analyse4(I, P, rng, st)
        na = 0
        for _ in range(moves):
            if time.time() - t0 > secs:
                break
            d2 = d.copy()
            if design_move(d2, rng) == "none":
                continue
            I2, P2 = d2.build()
            if not I2.p2():
                continue
            s = shortest_of(I2, P2)
            if s is False and rng.random() < 0.3:
                analyse4(I2, P2, rng, ns)
            if not s:
                continue
            d, I, P = d2, I2, P2
            na += 1
            if na % 6 == 0:
                st["instances (design moves)"] += 1
                analyse4(I, P, rng, st)
        st["instances (design saturated)"] += 1
        analyse4(I, P, rng, st)
        na = 0
        for _ in range(moves):
            if time.time() - t0 > secs:
                break
            try:
                kind, J = inst_move(I, P, rng)
            except ClaimFail:
                continue
            if J is None:
                continue
            s = shortest_of(J, P)
            if s is False and rng.random() < 0.3:
                analyse4(J, P, rng, ns)
            if not s:
                continue
            I = J
            na += 1
            if na % 6 == 0:
                st["instances (instance moves)"] += 1
                analyse4(I, P, rng, st)
        st["instances (instance saturated)"] += 1
        analyse4(I, P, rng, st)
        try:
            others = I.all_shortest(len(P) - 1, cap=4)
        except RecursionError:
            others = []
        for Q in others:
            if Q != P:
                st["other shortest walks"] += 1
                analyse4(I, Q, rng, st)
        save(logf, "planted seed %d rounds %d time %.0f" % (seed, rounds, time.time() - t0), st, ns)
    save(logf, "planted seed %d rounds %d time %.0f (end)" % (seed, rounds, time.time() - t0), st, ns)


def random_design(rng):
    from zz_design import Design
    d = Design()
    r = rng.randint(14, 40)
    word = []
    for i in range(r):
        word.append("E" if (i % 2 == 0) != (rng.random() < 0.15) else "F")
    d.fill("F", 1)
    Epos, Fpos = [], []
    for typ in word:
        if rng.random() < 0.15:
            d.fill(typ, 1)
        p = d.add(typ)
        (Epos if typ == "E" else Fpos).append(p)
    d.fill("F", 1)
    # ties on both sides
    for _ in range(rng.randint(0, 4)):
        if len(Epos) >= 2:
            x, y = rng.sample(Epos, 2)
            d.tie(x, y)
    for _ in range(rng.randint(0, 4)):
        if len(Fpos) >= 2:
            x, y = rng.sample(Fpos, 2)
            d.tie(x, y)
    # contacts: local window plus a few far ones; every non-strict core pair gets a contact (P2)
    width = rng.choice([2, 3, 4, 6, 8])
    pst, pS = rng.random() * 0.6, rng.random()
    patt = rng.random() * 0.5
    pfar = rng.choice([0.0, 0.01, 0.03])
    for a in Epos:
        for b in Fpos:
            if d.cls[a - 1] == d.cls[b - 1]:
                continue
            if abs(a - b) > width and rng.random() > pfar:
                d.set_strict(b, a)
                if rng.random() < patt:
                    # strict pair with a contact as well
                    if rng.random() < pS:
                        d.S[a].add(b)
                    else:
                        d.T[b].add(a)
            if (d.cls[b - 1], d.cls[a - 1]) in d.strict:
                continue
            if rng.random() < pst:
                d.set_strict(b, a)
                continue
            if rng.random() < pS:
                d.S[a].add(b)
            else:
                d.T[b].add(a)
    # strict pairs must be consistent with the classes: a strict (low class, high class) pair whose high class contains a
    # member below some low of the low class would break the preorder; the builder takes the strict set as given
    return d


def random_mode(seed, secs, logf):
    rng = random.Random(seed)
    st, ns = Counter(), Counter()
    t0 = time.time()
    n = 0
    while time.time() - t0 < secs:
        n += 1
        d = random_design(rng)
        try:
            I, P = d.build()
            I.validate()
        except ClaimFail:
            st["design invalid"] += 1
            continue
        if not I.p2():
            st["P2 fails"] += 1
            continue
        try:
            S = I.shortest_walk(budget=BUDGET)
        except Budget:
            st["budget"] += 1
            continue
        if S is None:
            st["no valid walk"] += 1
            continue
        st["instances"] += 1
        st["shortest length %s" % ("<10" if len(S) < 11 else "<30" if len(S) < 31 else ">=30")] += 1
        analyse4(I, S, rng, st)
        if len(S) < len(P) and rng.random() < 0.5:
            analyse4(I, P, rng, ns)
        elif len(S) == len(P) and S != P:
            st["planted walk also shortest"] += 1
            analyse4(I, P, rng, st)
        if n % 50 == 0:
            save(logf, "random seed %d n %d time %.0f" % (seed, n, time.time() - t0), st, ns)
    save(logf, "random seed %d n %d time %.0f (end)" % (seed, n, time.time() - t0), st, ns)


def saved(logf):
    rng = random.Random(1)
    st, ns = Counter(), Counter()
    src = os.path.normpath(os.path.join(HERE, "..", "general-peeling", "logs"))
    for k in range(1, 5):
        fn = os.path.join(src, "inspect-6.txt.%d.json" % k)
        with open(fn, encoding="utf-8") as f:
            dd = json.load(f)
        I = Inst(dd["m"], dd["UP"], [tuple(e) for e in dd["edges"]], dd["u"], dd["v"])
        I.validate()
        P = dd["P"]
        st["saved: P2 %s" % I.p2()] += 1
        s = shortest_of(I, P)
        st["saved: shortest %s" % s] += 1
        for rep in range(5):
            analyse4(I, P, rng, st)
    save(logf, "saved inspect-6 instances", st, ns)


def exhaustive(logf):
    """u = 0 bottom, v = 4 top, three middle elements 1, 2, 3 with every preorder and every edge set."""
    rng = random.Random(2)
    st, ns = Counter(), Counter()
    mids = [1, 2, 3]
    rels = [(x, y) for x in mids for y in mids if x != y]
    for mask in range(1 << len(rels)):
        R = {rels[i] for i in range(len(rels)) if mask >> i & 1}
        # transitive and reflexive
        ok = all(((x, z) in R) for (x, y) in R for (y2, z) in R if y == y2 and x != z)
        if not ok:
            continue
        up = [0] * 5
        up[0] = 31
        up[4] = 1 << 4
        for x in mids:
            up[x] = (1 << x) | (1 << 4) | sum(1 << y for y in mids if (x, y) in R)
        I0 = Inst(5, up, [], 0, 4)
        pairs = [(a, b) for a in range(5) for b in range(5) if I0.lt(a, b)]
        for em in range(1 << len(pairs)):
            E = [pairs[i] for i in range(len(pairs)) if em >> i & 1]
            I = Inst(5, up, E, 0, 4)
            if not I.p2():
                continue
            S = I.shortest_walk()
            st["instances"] += 1
            if S is None:
                st["no valid walk"] += 1
                continue
            analyse4(I, S, rng, st)
    save(logf, "exhaustive m = 5", st, ns)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "planted":
        planted(int(sys.argv[2]), float(sys.argv[3]), sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else 40)
    elif mode == "random":
        random_mode(int(sys.argv[2]), float(sys.argv[3]), sys.argv[4])
    elif mode == "saved":
        saved(sys.argv[2])
    elif mode == "exhaustive":
        exhaustive(sys.argv[2])
