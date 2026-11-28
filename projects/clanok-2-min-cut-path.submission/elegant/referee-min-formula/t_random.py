"""Random instances with a planted walk, independent of zz_design.  The planted walk only makes the instance a yes-instance; the claims are
checked on the true shortest walks of the instance (exact solver, up to CAP of them) and, when the planted walk is shortest, on it as well.

Order: u below all, v above all, every low of the planted walk below its two neighbours, random extra relations low < high, low < low,
high < high (never high <= low on the planted walk), transitive closure, no ties among walk elements unless PTIE > 0 (then some highs, or
lows, are tied by force).  Contacts: private witnesses tied with v (meet above) or with u (meet below) for random low-high pairs,
concentrated around a random centre so that two-sided contacts occur.  Random extra strict edges; P2 repaired by private witnesses.
Usage: t_random.py SEED SECONDS LOG [PTIE=0] [CAP=10]
"""
import json
import random
import sys
import time
from collections import Counter

import rcheck
from rcheck import Inst, Fail, bits

sys.path.insert(0, rcheck.CHECKS)
from zz_core import Budget  # noqa: E402


def closure(up, m):
    changed = True
    while changed:
        changed = False
        for x in range(m):
            s = up[x]
            for y in bits(up[x]):
                s |= up[y]
            if s != up[x]:
                up[x] = s
                changed = True
    return up


def make(rng, ptie):
    q = 2 * rng.randint(4, 15) + 1                 # walk length 9..31
    m = q + 1
    u, v = 0, q
    P = list(range(q + 1))                        # element i at position i; lows even, highs odd
    lows = [i for i in P if i % 2 == 0]
    highs = [i for i in P if i % 2 == 1]
    up = [1 << x for x in range(m)]
    for x in range(m):
        up[u] |= 1 << x
        up[x] |= 1 << v
    edges = set()
    for i in range(q):
        lo, hi = (i, i + 1) if i % 2 == 0 else (i + 1, i)
        up[lo] |= 1 << hi
        edges.add((lo, hi))
    closure(up, m)
    ps = rng.choice([0.0, 0.05, 0.15, 0.3])
    pl = rng.choice([0.0, 0.03, 0.08])

    def ok_add(x, y):
        """Add x <= y if it keeps validity (no high <= low) and creates no tie on the walk."""
        if up[y] >> x & 1:
            return False
        new = list(up)
        for z in range(m):
            if new[z] >> x & 1:
                new[z] |= up[y]
        for h in highs:
            if new[h] & sum(1 << f for f in lows):
                return False
        for z in range(m):
            for w in bits(new[z]):
                if w != z and new[w] >> z & 1:
                    return False
        up[:] = new
        return True

    for f in lows[1:]:
        for e in highs[:-1]:
            if rng.random() < ps:
                ok_add(f, e)
    for f in lows[1:]:
        for g in lows[1:]:
            if f != g and rng.random() < pl:
                ok_add(f, g)
    for e in highs[:-1]:
        for h in highs[:-1]:
            if e != h and rng.random() < pl:
                ok_add(e, h)
    if ptie > 0 and rng.random() < ptie:
        # tie two highs (or two lows) far apart, by hand
        S = highs[:-1] if rng.random() < 0.5 else lows[1:]
        if len(S) >= 2:
            x, y = rng.sample(S, 2)
            for z in range(m):
                if up[z] >> x & 1 or up[z] >> y & 1:
                    up[z] |= up[x] | up[y]
            closure(up, m)
            for h in highs:
                if up[h] & sum(1 << f for f in lows):
                    return None

    def add_elem(dnmask, upmask):
        nonlocal m
        o = m
        for z in bits(dnmask):
            up[z] |= 1 << o
        up.append(upmask | 1 << o)
        m += 1
        return o

    CLv = 1 << v
    CLu = 1 << u
    # contacts around a centre
    c = rng.randrange(q)
    width = rng.choice([4, 8, 12, 30])
    pc = rng.choice([0.1, 0.25, 0.5])
    for f in lows[1:]:
        for e in highs[:-1]:
            if abs(f - c) > width or abs(e - c) > width or rng.random() > pc:
                continue
            if rng.random() < 0.5:
                w = add_elem((1 << m) - 1, CLv)
                CLv |= 1 << w
                edges.add((f, w))
                edges.add((e, w))
            else:
                t = add_elem(CLu, (1 << m) - 1)
                CLu |= 1 << t
                edges.add((t, f))
                edges.add((t, e))
    # every element of the bottom class is below every element; every element of the top class above every element
    for z in range(m):
        up[z] |= CLv
    for t in bits(CLu):
        up[t] = (1 << m) - 1
    closure(up, m)
    # random extra strict edges between walk elements
    pe = rng.choice([0.0, 0.02, 0.06])
    for x in range(q + 1):
        for y in range(q + 1):
            if x != y and up[x] >> y & 1 and not up[y] >> x & 1 and rng.random() < pe:
                edges.add((x, y))
    # P2 repair
    for _ in range(40):
        I = Inst(m, up, edges, u, v)
        viol = I.p2_violations()
        if not viol:
            break
        if len(viol) > 200:
            return None
        for x, y in viol:
            if rng.random() < 0.5:
                w = add_elem((1 << m) - 1, CLv)
                CLv |= 1 << w
                for z in bits(CLv):
                    up[z] |= CLv
                edges.add((x, w))
                edges.add((y, w))
            else:
                t = add_elem(CLu, (1 << m) - 1)
                CLu |= 1 << t
                for z in bits(CLu):
                    up[z] = (1 << m) - 1
                edges.add((t, x))
                edges.add((t, y))
        closure(up, m)
    I = Inst(m, up, edges, u, v)
    I.validate()
    if not I.p2():
        return None
    return I, P


def main():
    seed, secs, logf = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
    ptie = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
    cap = int(sys.argv[5]) if len(sys.argv) > 5 else 10
    rng = random.Random(seed)
    st = Counter()
    ex, fails = [], []
    t0 = time.time()
    n = 0

    def save():
        with open(logf, "w", encoding="utf-8") as lg:
            print("seed", seed, "instances", n, "time", round(time.time() - t0, 1), file=lg)
            for k in sorted(st):
                print(k, st[k], file=lg)
            print("examples (hypothesis fails):", json.dumps(ex[:3]), file=lg)
            print("FAILURES:", fails[:8] if fails else "none", file=lg)

    while time.time() - t0 < secs:
        r = make(rng, ptie)
        if r is None:
            st["generation failed"] += 1
            continue
        I, P = r
        n += 1
        try:
            W = I.shortest_walk(budget=200000)
        except Budget:
            st["budget"] += 1
            continue
        if W is None:
            st["no walk (impossible)"] += 1
            continue
        st["shortest length %d" % (len(W) - 1)] += 1
        walks = I.all_shortest(len(W) - 1, cap=cap)
        if W not in walks:
            walks.append(W)
        if len(P) == len(W):
            st["planted walk is shortest"] += 1
            if P not in walks:
                walks.append(P)
        J = I.reversed_instance()
        for Wk in walks:
            for K, Q in ((I, Wk), (J, Wk)):
                try:
                    rcheck.check(K, Q, st, "", ex)
                except Fail as e:
                    fails.append(str(e))
                    with open(logf + ".fail%d.json" % len(fails), "w", encoding="utf-8") as f:
                        json.dump(dict(m=K.m, up=[hex(x) for x in K.UP], edges=sorted(K.edges), u=K.u, v=K.v, P=Q, fail=str(e)), f)
        if n % 50 == 0:
            save()
    save()


if __name__ == "__main__":
    main()
