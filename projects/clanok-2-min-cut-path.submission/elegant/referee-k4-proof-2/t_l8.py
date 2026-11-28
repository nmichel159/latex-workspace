"""Test of Lemma 8 (k4-proof.md Section 13) and its tie version (13.1).

For a valid walk P with distinct elements, random configurations (b, b', x_1..x_r; a, a', t_1..t_s) are sampled; when the
hypotheses hold (tie version: Pos[x] in int J_2 for x in A_P, Pos[t] in int J_1 for t in B_P, no t <= x), the replacement
walk of the proof is built with random common neighbours and checked for validity by own code.  The validity part of the
proof uses only that P is valid with distinct elements, so it is tested on non-shortest walks too; the inequality is
tested on shortest walks (exact solver).  Sensitivity: configurations that violate only (iii) or only (iv) or only (ii)
are built too, and the fraction of invalid walks is reported (shows that the test can fail).

Usage: t_l8.py SEED SECONDS SOURCE LOG     SOURCE in gen, design, rk, saved
"""
import random
import sys
import time

from r2_core import WI, valid, shortest, src_gen, src_design, src_saved, bits


def sample_list(wi, rng, upper, R, need_ii=True):
    I = wi.I
    K = wi.A + wi.B
    meet = I.MA if upper else I.MB
    ends = wi.B if upper else wi.A
    same = wi.Bs if upper else wi.As
    if len(ends) < 2:
        return None
    b = rng.choice(ends)
    r = rng.randint(1, R)
    lst = [b]
    for _ in range(r):
        last = lst[-1]
        cand = [x for x in K if x != last and meet[last] >> x & 1 and (not need_ii or not (last in same and x in same))]
        if not cand:
            return None
        lst.append(rng.choice(cand))
    last = lst[-1]
    cand = [y for y in ends if y != b and y != last and meet[last] >> y & 1 and (not need_ii or not (last in same and y in same))]
    if not cand:
        return None
    return b, rng.choice(cand), tuple(lst[1:])


def _rwalk(wi, rng, start, end, allowed, meet, same, r, tries=30):
    for _ in range(tries):
        lst = [start]
        ok = True
        for _k in range(r):
            last = lst[-1]
            cand = [x for x in allowed if x != last and meet[last] >> x & 1 and not (last in same and x in same)]
            if not cand:
                ok = False
                break
            lst.append(rng.choice(cand))
        if not ok:
            continue
        last = lst[-1]
        if last != end and meet[last] >> end & 1 and not (last in same and end in same):
            return tuple(lst[1:])
    return None


def sample_targeted(wi, rng, R):
    """Ends first, then lists inside the allowed sets of (iii), then (iv) by exclusion."""
    I, pos = wi.I, wi.pos
    if len(wi.A) < 2 or len(wi.B) < 2:
        return None
    b, b2 = rng.sample(wi.B, 2)
    a, a2 = rng.sample(wi.A, 2)
    J1 = sorted((pos[b], pos[b2]))
    J2 = sorted((pos[a], pos[a2]))
    if not (J1[1] < J2[0] or J2[1] < J1[0]):
        return None
    upA = [x for x in wi.A if all(J2[0] < p < J2[1] for p in wi.Pos(x))]
    xs = _rwalk(wi, rng, b, b2, upA + wi.B, I.MA, wi.Bs, rng.randint(1, R))
    if xs is None:
        return None
    loB = [t for t in wi.B if all(J1[0] < p < J1[1] for p in wi.Pos(t))]
    allowed = [t for t in loB + wi.A if not any(I.leq(t, x) for x in xs)]
    ts = _rwalk(wi, rng, a, a2, allowed, I.MB, wi.As, rng.randint(1, R))
    if ts is None:
        return None
    return (b, b2, xs), (a, a2, ts)


def ii_ok(wi, up, lo):
    b, b2, xs = up
    a, a2, ts = lo
    L1 = [b] + list(xs) + [b2]
    L2 = [a] + list(ts) + [a2]
    if any(L1[k] in wi.Bs and L1[k + 1] in wi.Bs for k in range(len(L1) - 1)):
        return False
    if any(L2[k] in wi.As and L2[k + 1] in wi.As for k in range(len(L2) - 1)):
        return False
    return True


def hyps(wi, up, lo):
    """Returns (disjoint, iii, iv) for the tie version."""
    I, pos = wi.I, wi.pos
    b, b2, xs = up
    a, a2, ts = lo
    J1 = sorted((pos[b], pos[b2]))
    J2 = sorted((pos[a], pos[a2]))
    disj = J1[1] < J2[0] or J2[1] < J1[0]
    iii = all(J2[0] < p < J2[1] for x in xs if x in wi.As for p in wi.Pos(x)) and \
        all(J1[0] < p < J1[1] for t in ts if t in wi.Bs for p in wi.Pos(t))
    iv = not any(I.leq(t, x) for t in ts for x in xs)
    return disj, iii, iv


def build(wi, up, lo, rng):
    I, W, pos = wi.I, wi.W, wi.pos
    segs = []
    for (b, b2, xs), nb in ((up, I.HI), (lo, I.LO)):
        lst = [b] + list(xs) + [b2]
        seq = [b]
        for k in range(len(lst) - 1):
            cw = list(bits(nb[lst[k]] & nb[lst[k + 1]]))
            seq += [rng.choice(cw), lst[k + 1]]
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
    return out


def test_walk(wi, rng, is_short, st, attempts, R=5, f=None, tag=""):
    I = wi.I
    if len(wi.A) < 2 or len(wi.B) < 2:
        return
    ties = not wi.tie_free()
    for _ in range(attempts):
        if rng.random() < 0.7:
            c = sample_targeted(wi, rng, R)
            if c is None:
                continue
            up, lo = c
        else:
            need = rng.random() < 0.8
            up = sample_list(wi, rng, True, R, need)
            lo = sample_list(wi, rng, False, R, need)
            if up is None or lo is None:
                continue
        disj, iii, iv = hyps(wi, up, lo)
        ii = ii_ok(wi, up, lo)
        if not disj:
            continue
        W2 = build(wi, up, lo, rng)
        ok, why = valid(I, W2)
        if ii and iii and iv:
            key = "hyp_ties" if ties else "hyp_tf"
            st[key] = st.get(key, 0) + 1
            if any(x in wi.Bs for x in up[2]):
                st["up_through_B"] = st.get("up_through_B", 0) + 1
            if any(t in wi.As for t in lo[2]):
                st["lo_through_A"] = st.get("lo_through_A", 0) + 1
            if ties and any(len(wi.Pos(x)) > 1 for x in list(up[2]) + list(lo[2]) if x in wi.As or x in wi.Bs):
                st["path_elem_in_class"] = st.get("path_elem_in_class", 0) + 1
            if not ok:
                st["REFUTED_validity"] = st.get("REFUTED_validity", 0) + 1
                if f:
                    print("REFUTED", tag, why, "P", wi.W, "up", up, "lo", lo, "W2", W2, file=f, flush=True)
            elif is_short and len(W2) - 1 < wi.q:
                st["REFUTED_short"] = st.get("REFUTED_short", 0) + 1
                if f:
                    print("SHORTER", tag, "P", wi.W, "W2", W2, file=f, flush=True)
            elif is_short:
                st["ineq_checked"] = st.get("ineq_checked", 0) + 1
        else:
            # sensitivity: exactly one hypothesis fails
            fails = [nm for nm, v in (("ii", ii), ("iii", iii), ("iv", iv)) if not v]
            if len(fails) == 1:
                k = "only_" + fails[0]
                st[k] = st.get(k, 0) + 1
                if not ok:
                    st[k + "_invalid"] = st.get(k + "_invalid", 0) + 1


def walks_of(I, P, rng, extra_random=0):
    out = []
    W = shortest(I)
    if W is not None:
        out.append((W, True))
    if P is not None:
        Pw = P if P[0] == I.u else P[::-1]
        if len(set(Pw)) == len(Pw) and valid(I, Pw)[0] and (W is None or Pw != W):
            out.append((Pw, W is not None and len(Pw) == len(W)))
    if extra_random:
        from rk_core import random_valid_walks
        for Wr in random_valid_walks(I, rng, extra_random, maxlen=30):
            if valid(I, Wr)[0]:
                out.append((Wr, W is not None and len(Wr) == len(W)))
    return out


def main():
    seed, secs, source, log = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3], sys.argv[4]
    rng = random.Random(seed)
    f = open(log, "w", encoding="utf-8")
    st = {}
    t0 = time.time()
    saved = src_saved() if source == "saved" else None
    it = 0
    while time.time() - t0 < secs:
        it += 1
        if source == "saved":
            if it > len(saved):
                break
            tag, I, P = saved[it - 1]
            ws = walks_of(I, P, rng)
            att = 60000
        elif source == "gen":
            I, P = src_gen(rng)
            tag = "gen"
            ws = walks_of(I, P, rng)
            att = 1500
        elif source == "design":
            I, P, tag = src_design(rng)
            ws = walks_of(I, P, rng)
            att = 1500
        else:
            from rk_core import random_general
            I = random_general(rng, k=rng.randint(6, 11), ptie=0.25)
            P, tag = None, "rk"
            ws = walks_of(I, P, rng, extra_random=6)
            att = 400
        for W, is_short in ws:
            wi = WI(I, W)
            if not wi.distinct:
                continue
            st["walks"] = st.get("walks", 0) + 1
            st["walks_short"] = st.get("walks_short", 0) + int(is_short)
            test_walk(wi, rng, is_short, st, att, f=f, tag=tag)
    print("%s %.0f s instances %d stats %s" % (source, time.time() - t0, it, sorted(st.items())), file=f, flush=True)


if __name__ == "__main__":
    main()
