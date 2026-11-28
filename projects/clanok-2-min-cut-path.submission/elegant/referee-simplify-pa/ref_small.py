"""Exhaustive small instances of ZZ with P2, checked by refcheck.check.

Usage: ref_small.py K SAMPLE SEED LOG
Elements 0..K+1: u = 0, v = K+1, middle 1..K with every preorder on the middle (u below all, v above all, u < v strictly),
R every set of strict pairs (all sets if SAMPLE = 0, else SAMPLE random sets per preorder).  For every instance with P2 and a
valid walk, every shortest valid walk (up to 20) is checked, on the instance and on the reversed instance, in both directions.
"""
import itertools
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from refcheck import Fail, check  # noqa: E402
from zz_core import Inst  # noqa: E402


def preorders(k):
    """All preorders on k elements as lists of up-masks (bit i = element i)."""
    pairs = [(i, j) for i in range(k) for j in range(k) if i != j]
    seen = set()
    out = []
    for bitsel in range(1 << len(pairs)):
        up = [1 << i for i in range(k)]
        for t, (i, j) in enumerate(pairs):
            if bitsel >> t & 1:
                up[i] |= 1 << j
        ok = True
        for i in range(k):
            for j in range(k):
                if up[i] >> j & 1 and up[j] & ~up[i]:
                    ok = False
        if ok:
            key = tuple(up)
            if key not in seen:
                seen.add(key)
                out.append(up)
    return out


def main():
    k, sample, seed, logf = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    rng = random.Random(seed)
    m = k + 2
    u, v = 0, k + 1
    st = {}
    fails = []
    npre = 0
    for pre in preorders(k):
        npre += 1
        up = [0] * m
        up[u] = (1 << m) - 1
        up[v] = 1 << v
        for i in range(k):
            up[i + 1] = (pre[i] << 1) | (1 << v)
        I0 = Inst(m, up, [], u, v)
        strict = [(a, b) for a in range(m) for b in range(m) if I0.lt(a, b)]
        if sample == 0:
            sets = itertools.product((0, 1), repeat=len(strict))
        else:
            sets = (tuple(rng.randint(0, 1) for _ in strict) for _ in range(sample))
        for sel in sets:
            edges = [e for e, s in zip(strict, sel) if s]
            I = Inst(m, up, edges, u, v)
            st["instances"] = st.get("instances", 0) + 1
            if not I.p2():
                continue
            st["P2 instances"] = st.get("P2 instances", 0) + 1
            P = I.shortest_walk()
            if P is None:
                continue
            st["yes-instances"] = st.get("yes-instances", 0) + 1
            for Q in I.all_shortest(len(P) - 1, cap=20):
                J = I.reversed_instance()
                for K, W in ((I, Q), (I, Q[::-1]), (J, Q), (J, Q[::-1])):
                    st["walks"] = st.get("walks", 0) + 1
                    try:
                        check(K, W, rng, st)
                    except Fail as e:
                        fails.append((K.m, sorted(K.edges), W, str(e)))
    with open(logf, "w", encoding="utf-8") as f:
        print("K", k, "sample", sample, "seed", seed, "preorders on the middle", npre, file=f)
        for key in sorted(st):
            print(key, st[key], file=f)
        print("FAILURES", len(fails), file=f)
        for fl in fails[:10]:
            print("  ", fl, file=f)


if __name__ == "__main__":
    main()
