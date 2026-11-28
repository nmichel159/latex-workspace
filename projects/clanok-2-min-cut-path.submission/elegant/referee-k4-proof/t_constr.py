"""Tests of the walk constructions in the proofs of Lemma 1 (mirrored two detours), Lemma 4 (two chains), Lemma 5 (direct meets)
of k4-proof.md, and of lem:pa-two (sanity of the harness), on valid walks with pairwise distinct elements.

For every configuration that satisfies the hypotheses of a lemma, the walk of its proof is built and checked by the own validity test
(rk_core.valid_walk) and its length is compared with the formula of the proof.  Shortness is not needed for these two facts (only
pairwise distinct elements on P); on shortest walks the inequality of the lemma is then checked as well.

Usage: t_constr.py SEED SECONDS SOURCE LOG     SOURCE in gen, design, general, saved
"""
import glob
import itertools
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rk_core import (WalkInfo, valid_walk, common_up, common_lo, random_valid_walks, random_general, lab, ELEG)  # noqa: E402

STATS = {}
TIES = os.environ.get("RK_TIES") == "1"
SAVED = sorted(set(glob.glob(os.path.join(ELEG, "min-formula", "runs", "*.json")) + glob.glob(os.path.join(ELEG, "k5-hunt", "runs", "*.json"))
                   + [os.path.join(ELEG, "k4-proof", "g6-a-design.json")]))
FAIL = []


def bump(k, n=1):
    STATS[k] = STATS.get(k, 0) + n


def splice(W, segs):
    """W with disjoint closed intervals [p, p'] replaced: segs = list of (p, p', middle) where middle goes from W[p] to W[p']
    (exclusive of both); labels: kept positions keep theirs, the middle alternates from the label of W[p]."""
    segs = sorted(segs)
    out, labs = [], []
    cur = 0
    for p, p2, mid in segs:
        for i in range(cur, p + 1):
            out.append(W[i])
            labs.append(lab(i))
        l0 = lab(p)
        for t, x in enumerate(mid):
            out.append(x)
            labs.append("H" if (l0 == "L") == (t % 2 == 0) else "L")
        cur = p2
    for i in range(cur, len(W)):
        out.append(W[i])
        labs.append(lab(i))
    return out, labs


def check(I, WI, newW, labs, expect_len, tag, shortest, bound_ok):
    ok, why = valid_walk(I, newW, labs)
    bump(tag + ":configs")
    if not ok:
        FAIL.append((tag, "invalid", why, [I.name(x) for x in WI.W], [I.name(x) for x in newW], labs))
        bump(tag + ":INVALID")
        return
    if len(newW) - 1 != expect_len:
        FAIL.append((tag, "length", len(newW) - 1, expect_len))
        bump(tag + ":LENGTH")
        return
    if shortest:
        bump(tag + ":on_shortest")
        if not bound_ok:
            FAIL.append((tag, "bound violated on a shortest walk", [I.name(x) for x in WI.W]))
            bump(tag + ":BOUND")


def lemma5(I, WI, shortest):
    W, pos = WI.W, WI.pos
    for a, a2 in itertools.permutations(WI.A, 2):
        p, p2 = pos[a], pos[a2]
        if p >= p2:
            continue
        for z in common_lo(I, a, a2):
            newW, labs = splice(W, [(p, p2, [z])])
            check(I, WI, newW, labs, WI.q - (p2 - p) + 2, "L5A", shortest, p2 - p <= 2)
            break
    for b, b2 in itertools.permutations(WI.B, 2):
        p, p2 = pos[b], pos[b2]
        if p >= p2:
            continue
        for w in common_up(I, b, b2):
            newW, labs = splice(W, [(p, p2, [w])])
            check(I, WI, newW, labs, WI.q - (p2 - p) + 2, "L5B", shortest, p2 - p <= 2)
            break


def two_detours(I, WI, shortest, mirrored, rng, cap=400):
    """Article lem:pa-two (mirrored=False) and Lemma 1 (mirrored=True)."""
    W, pos = WI.W, WI.pos
    n = 0
    for a in WI.A:
        for h in WI.B:
            if I.leq(h, a):
                continue
            Z = WI.Pos(a) | WI.Pos(h)
            Ca = WI.C(a)        # B_P cap MA(a): elements joined to a above
            Cph = WI.Cp(h)      # A_P cap MB(h)
            if not Ca or not Cph:
                continue
            first, second = (Ca, Cph) if mirrored else (Cph, Ca)
            for x1 in first:
                for x2 in first:
                    for y1 in second:
                        for y2 in second:
                            p1 = pos[x1]
                            p4 = pos[y2]
                            for (pa, pb) in ((pos[x2], pos[y1]), (pos[y1], pos[x2])):
                                ps = [p1, pa, pb, p4]
                                if not (ps[0] < ps[1] < ps[2] < ps[3]):
                                    continue
                                if not all((ps[0] < z < ps[1]) or (ps[2] < z < ps[3]) for z in Z):
                                    continue
                                p2, p3 = pa, pb
                                n += 1
                                if n > cap:
                                    return
                                # detour elements
                                if mirrored:
                                    # x1 = b_1 at p1, x2 = b_2 at p2 or p3, y1 = a_1 at the other, y2 = a_2 at p4
                                    w1 = common_up(I, x1, a)
                                    w2 = common_up(I, x2, a)
                                    z1 = common_lo(I, y1, h)
                                    z2 = common_lo(I, y2, h)
                                    w1, w2, z1, z2 = rng.choice(w1), rng.choice(w2), rng.choice(z1), rng.choice(z2)
                                    mid = [W[i] for i in range(p2, p3 + 1)]
                                    if pos[x2] == p3:
                                        mid = mid[::-1]
                                    newW = W[:p1 + 1] + [w1, a, w2] + mid + [z1, h, z2] + W[p4:]
                                    labs = [lab(i) for i in range(p1 + 1)] + ["H", "L", "H"]
                                    l0 = "L"
                                    labs += [l0 if t % 2 == 0 else "H" for t in range(len(mid))]
                                    labs += ["L", "H", "L"] + [lab(i) for i in range(p4, len(W))]
                                    tag = "L1"
                                else:
                                    z1 = rng.choice(common_lo(I, x1, h))
                                    z2 = rng.choice(common_lo(I, x2, h))
                                    w1 = rng.choice(common_up(I, y1, a))
                                    w2 = rng.choice(common_up(I, y2, a))
                                    mid = [W[i] for i in range(p2, p3 + 1)]
                                    if pos[x2] == p3:
                                        mid = mid[::-1]
                                    newW = W[:p1 + 1] + [z1, h, z2] + mid + [w1, a, w2] + W[p4:]
                                    labs = [lab(i) for i in range(p1 + 1)] + ["L", "H", "L"]
                                    labs += ["H" if t % 2 == 0 else "L" for t in range(len(mid))]
                                    labs += ["H", "L", "H"] + [lab(i) for i in range(p4, len(W))]
                                    tag = "PA2"
                                expect = p1 + 4 + (p3 - p2) + 4 + (WI.q - p4)
                                check(I, WI, newW, labs, expect, tag, shortest, (p2 - p1) + (p4 - p3) <= 8)


def meets_above(I, x, y):
    return (I.HI[x] & I.HI[y]) != 0


def meets_below(I, x, y):
    return (I.LO[x] & I.LO[y]) != 0


def chains(elts, meet, maxlen):
    """All sequences of 1..maxlen elements of elts, consecutive ones distinct and meeting."""
    out = [[x] for x in elts]
    frontier = list(out)
    for _ in range(maxlen - 1):
        nf = []
        for c in frontier:
            for x in elts:
                if x != c[-1] and meet(c[-1], x):
                    nf.append(c + [x])
        out += nf
        frontier = nf
    return out


def lemma4(I, WI, shortest, rng, maxch=3, cap=3000):
    tag = "L4"
    if not WI.tie_free():
        if not TIES:
            bump("L4:skipped_ties")
            return
        tag = "L4T"   # repaired hypothesis: Pos[y] inside I_2, Pos[h] inside I_1
    W, pos = WI.W, WI.pos
    PosOf = {x: WI.Pos(x) for x in WI.A + WI.B}
    n = 0
    ychains = chains(WI.A, lambda x, y: meets_above(I, x, y), maxch)
    hchains = chains(WI.B, lambda x, y: meets_below(I, x, y), maxch)
    yin = {}
    hin = {}
    for b, b2 in itertools.combinations(WI.B, 2):
        lo1, hi1 = sorted((pos[b], pos[b2]))
        if (lo1, hi1) not in hin:
            hin[(lo1, hi1)] = [hc for hc in hchains if all(lo1 < p < hi1 for h in hc for p in PosOf[h])]
        for a, a2 in itertools.combinations(WI.A, 2):
            lo2, hi2 = sorted((pos[a], pos[a2]))
            if not (hi1 <= lo2 or hi2 <= lo1):
                continue
            if (lo2, hi2) not in yin:
                yin[(lo2, hi2)] = [yc for yc in ychains if all(lo2 < p < hi2 for y in yc for p in PosOf[y])]
            ylist = [(yc, bb) for yc in yin[(lo2, hi2)] for bb in ((b, b2), (b2, b))
                     if I.MA[yc[0]] >> bb[0] & 1 and I.MA[yc[-1]] >> bb[1] & 1]
            hlist = [(hc, aa) for hc in hin[(lo1, hi1)] for aa in ((a, a2), (a2, a))
                     if I.MB[hc[0]] >> aa[0] & 1 and I.MB[hc[-1]] >> aa[1] & 1]
            for yc, bb in ylist:
                for hc, aa in hlist:
                    if any(I.leq(h, y) for h in hc for y in yc):
                        continue
                    if True:
                        if True:
                            n += 1
                            if n > cap:
                                return
                            # chain through y's from bb[0] to bb[1]
                            ws = [rng.choice(common_up(I, bb[0], yc[0]))]
                            for i in range(len(yc) - 1):
                                ws.append(rng.choice(common_up(I, yc[i], yc[i + 1])))
                            ws.append(rng.choice(common_up(I, yc[-1], bb[1])))
                            midy = []
                            for i, y in enumerate(yc):
                                midy += [ws[i], y]
                            midy.append(ws[-1])
                            if pos[bb[0]] > pos[bb[1]]:
                                midy = midy[::-1]
                            zs = [rng.choice(common_lo(I, aa[0], hc[0]))]
                            for j in range(len(hc) - 1):
                                zs.append(rng.choice(common_lo(I, hc[j], hc[j + 1])))
                            zs.append(rng.choice(common_lo(I, hc[-1], aa[1])))
                            midh = []
                            for j, h in enumerate(hc):
                                midh += [zs[j], h]
                            midh.append(zs[-1])
                            if pos[aa[0]] > pos[aa[1]]:
                                midh = midh[::-1]
                            newW, labs = splice(W, [(lo1, hi1, midy), (lo2, hi2, midh)])
                            r, s = len(yc), len(hc)
                            expect = WI.q - (hi1 - lo1) - (hi2 - lo2) + 2 * (r + 1) + 2 * (s + 1)
                            check(I, WI, newW, labs, expect, tag, shortest,
                                  (hi1 - lo1) + (hi2 - lo2) <= 2 * (r + 1) + 2 * (s + 1))


def run_on(I, walks, shortest_flags, rng):
    for W, sh in zip(walks, shortest_flags):
        WI = WalkInfo(I, W)
        ok, why = valid_walk(I, W, [lab(i) for i in range(len(W))])
        if not ok:
            bump("base_walk_invalid")
            continue
        if not WI.distinct:
            bump("base_walk_repeats")
            continue
        bump("walks")
        if sh:
            bump("shortest_walks")
        lemma5(I, WI, sh)
        two_detours(I, WI, sh, True, rng)
        two_detours(I, WI, sh, False, rng)
        lemma4(I, WI, sh, rng)


def instances(source, rng):
    if source == "gen":
        from gen import rand_abs, _fix_ties
        d = rand_abs(rng, r=rng.randint(6, 14), pstrict=rng.choice([0.0, 0.1, 0.3]))
        # random ties of same-type positions
        for _ in range(rng.choice([0, 0, 1, 2])):
            E, F = d.E(), d.F()
            X = E if rng.random() < 0.5 else F
            if len(X) >= 2:
                p, q = rng.sample(X, 2)
                d.tie(p, q)
                _fix_ties(d)
        I, seq = d.build()
        return I, [seq]
    if source == "design":
        from zz_design import BASES
        name = rng.choice(sorted(BASES))
        d = BASES[name](rng)
        I, seq = d.build()
        bump("design:" + name)
        return I, [seq]
    if source == "general":
        I = random_general(rng, k=rng.randint(5, 9), pedge=rng.choice([0.25, 0.4, 0.6]))
        return I, []
    if source == "saved":
        from gen import Abs
        files = SAVED
        if not files:
            raise StopIteration
        path = files.pop()
        o = json.load(open(path, encoding="utf-8"))
        d = Abs.from_json(o)
        I, seq = d.build()
        bump("saved:" + os.path.basename(path))
        return I, [seq]
    raise ValueError(source)


def main():
    seed, secs, source, log = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3], sys.argv[4]
    rng = random.Random(seed)
    t0 = time.time()
    while time.time() - t0 < secs:
        try:
            I, walks = instances(source, rng)
        except StopIteration:
            break
        except Exception as ex:  # noqa: BLE001
            bump("build_error:" + type(ex).__name__)
            continue
        if not I.p2():
            bump("no_p2")
            continue
        flags = [False] * len(walks)
        try:
            S = I.shortest_walk(budget=200000)
        except Exception:  # noqa: BLE001
            S = None
            bump("shortest_budget")
        if S is not None:
            if S[0] != I.u:
                S = S[::-1]
            walks = walks + [S]
            flags.append(True)
            # is the planted walk itself shortest?
            for i, W in enumerate(walks[:-1]):
                if len(W) == len(S):
                    flags[i] = True
        walks += random_valid_walks(I, rng, 4)
        flags += [False] * (len(walks) - len(flags))
        run_on(I, walks, flags, rng)
    with open(log, "w", encoding="utf-8") as fh:
        fh.write("seed %d secs %.0f source %s\n" % (seed, secs, source))
        for k in sorted(STATS):
            fh.write("%s %d\n" % (k, STATS[k]))
        fh.write("failures %d\n" % len(FAIL))
        for f in FAIL[:20]:
            fh.write(repr(f) + "\n")
    print(open(log).read())


if __name__ == "__main__":
    main()
