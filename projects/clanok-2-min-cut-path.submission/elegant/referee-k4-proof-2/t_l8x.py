"""Exhaustive variant of t_l8.py on small instances: every configuration of Lemma 8 (tie version) with r, s <= RMAX on every
tested walk, and every choice of common neighbours (up to 64 combinations, else 64 random ones).

Instances: referee-k4-proof/rk_core.random_general (random preorder with ties, random edges, P2 repaired), several edge
densities; walks: all shortest valid walks (up to 20) and random valid walks with distinct elements.
Usage: t_l8x.py SEED SECONDS RMAX LOG
"""
import itertools
import random
import sys
import time

from r2_core import WI, valid, shortest, bits
from t_l8 import hyps


def lists(wi, upper, R):
    I = wi.I
    K = wi.A + wi.B
    meet = I.MA if upper else I.MB
    ends = wi.B if upper else wi.A
    same = wi.Bs if upper else wi.As
    out = []

    def rec(b, lst):
        last = lst[-1]
        if len(lst) >= 2:
            for b2 in ends:
                if b2 != b and b2 != last and meet[last] >> b2 & 1 and not (last in same and b2 in same):
                    out.append((b, b2, tuple(lst[1:])))
        if len(lst) - 1 < R:
            for x in K:
                if x != last and meet[last] >> x & 1 and not (last in same and x in same):
                    rec(b, lst + [x])

    for b in ends:
        rec(b, [b])
    return out


def builds(wi, up, lo, rng, cap=64):
    I, W, pos = wi.I, wi.W, wi.pos
    parts = []
    for (b, b2, xs), nb in ((up, I.HI), (lo, I.LO)):
        lst = [b] + list(xs) + [b2]
        parts.append((lst, [list(bits(nb[lst[k]] & nb[lst[k + 1]])) for k in range(len(lst) - 1)]))
    opts = [o for _, os_ in parts for o in os_]
    total = 1
    for o in opts:
        total *= len(o)
    if total <= cap:
        combos = list(itertools.product(*opts))
    else:
        combos = [tuple(rng.choice(o) for o in opts) for _ in range(cap)]
    for combo in combos:
        k0 = 0
        segs = []
        for (lst, os_), (b, b2, _) in zip(parts, (up, lo)):
            ch = combo[k0:k0 + len(os_)]
            k0 += len(os_)
            seq = [lst[0]]
            for k in range(len(lst) - 1):
                seq += [ch[k], lst[k + 1]]
            p, p2 = pos[b], pos[b2]
            if p > p2:
                seq = seq[::-1]
                p, p2 = p2, p
            segs.append((p, p2, seq))
        segs.sort()
        out, cur = [], 0
        for s, e, sq in segs:
            out += W[cur:s] + sq
            cur = e + 1
        out += W[cur:]
        yield out


def main():
    seed, secs, R, log = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    from rk_core import random_general, random_valid_walks
    rng = random.Random(seed)
    f = open(log, "w", encoding="utf-8")
    st = {}
    t0 = time.time()

    def inc(k, v=1):
        st[k] = st.get(k, 0) + v

    while time.time() - t0 < secs:
        I = random_general(rng, k=rng.randint(6, 12), pedge=rng.choice([0.15, 0.2, 0.3]), ptie=0.3, pdag=rng.choice([0.2, 0.35]))
        W0 = shortest(I)
        if W0 is None:
            continue
        q = len(W0) - 1
        ws = [(W, True) for W in I.all_shortest(q, cap=20)]
        ws += [(W, False) for W in random_valid_walks(I, rng, 4, maxlen=24) if len(W) - 1 > q]
        for W, is_short in ws:
            if not valid(I, W)[0]:
                inc("BAD_WALK")
                continue
            wi = WI(I, W)
            if not wi.distinct or len(wi.A) < 2 or len(wi.B) < 2:
                continue
            inc("walks")
            inc("walks_short", int(is_short))
            inc("walk_len_%d" % min(wi.q, 15))
            ups, los = lists(wi, True, R), lists(wi, False, R)
            ties = not wi.tie_free()
            for up in ups:
                for lo in los:
                    disj, iii, iv = hyps(wi, up, lo)
                    if not (disj and iii and iv):
                        continue
                    inc("configs_ties" if ties else "configs_tf")
                    if any(x in wi.Bs for x in up[2]) or any(t in wi.As for t in lo[2]):
                        inc("configs_through")
                    for W2 in builds(wi, up, lo, rng):
                        inc("walks_built")
                        ok, why = valid(I, W2)
                        if not ok:
                            inc("REFUTED_validity")
                            print("REFUTED", why, "P", wi.W, "up", up, "lo", lo, "W2", W2, file=f, flush=True)
                        elif is_short and len(W2) - 1 < q:
                            inc("REFUTED_short")
                            print("SHORTER", "P", wi.W, "W2", W2, file=f, flush=True)
    print("RMAX=%d %.0f s stats %s" % (R, time.time() - t0, sorted(st.items())), file=f, flush=True)


if __name__ == "__main__":
    main()
