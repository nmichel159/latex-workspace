"""Referee check of the rewritten proof of thm:pa-formulas (fragment of simplify-pa).

Written from the text of the fragment, independently of the solver's programs.  Uses only the instance class Inst of
checks/zz_core.py (order, R, MB, MA, FR, ER, walks).  Every step of the fragment is asserted; each final value D is checked
to be a down-set with L_P <= D <= Q minus U_P, u in D, v not in D, u and v connected in G_D, and its formula size.

Mutations (environment REF_MUT, comma separated), each must make some check fail on some instance:
  noS        Stage 1 without the strict down-sets (dn a_i minus [a_i])
  noreverse  the second crossing case is not reversed
  onepair    Shape B with the pair h1, h2 only
  margin2    margins of E_0 and H_0 only {s*, t*} (ranges [s*+2, t*-2])
  stagefour  thresholds at the third element instead of the fourth (pairs of the first three)
  near       threshold pairs = the first two elements of each order (not necessarily far)
"""
import bisect
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKS = os.path.normpath(os.path.join(HERE, "..", "..", "checks"))
if CHECKS not in sys.path:
    sys.path.insert(0, CHECKS)
from zz_core import Inst, bits, popcnt  # noqa: E402,F401

INF = 10 ** 9
MUT = set(x for x in os.environ.get("REF_MUT", "").split(",") if x)


class Fail(Exception):
    pass


def ok(c, msg):
    if not c:
        raise Fail(msg)


def msk(xs):
    r = 0
    for x in xs:
        r |= 1 << x
    return r


def check(I, P, rng, st):
    """Runs the rewritten proof on the shortest valid walk P of I.  Returns the exit name; raises Fail."""
    labels = I.label_of(P)
    ok(I.is_valid_walk(P, labels), "P is not a valid walk")
    q = len(P) - 1
    pos = {}
    for i, x in enumerate(P):
        ok(x not in pos, "an element repeats on P")
        pos[x] = i
    highs = [P[i] for i in range(q + 1) if labels[i] == "H"]
    lows = [P[i] for i in range(q + 1) if labels[i] == "L"]
    UP_ = I.up(msk(highs))
    LP = I.dn(msk(lows))
    ok(UP_ & LP == 0, "U_P meets L_P")
    AP = [a for a in highs if not any(I.lt(e, a) for e in highs)]
    BP = [b for b in lows if not any(I.lt(b, f) for f in lows)]
    APm, BPm = msk(AP), msk(BP)
    ok(I.up(APm) == UP_ and I.dn(BPm) == LP, "lem:pa-basic(a)")
    C = {a: BPm & I.MA[a] for a in AP}
    Cp = {b: APm & I.MB[b] for b in BP}
    key = {x: rng.random() for x in range(I.m)}  # arbitrary tie-breaks, the same for P and its reversal

    def final(D, kind, nel, ex):
        ok(I.is_downset(D), ex + ": value not a down-set")
        ok(LP & ~D == 0, ex + ": value misses part of L_P")
        ok(D & UP_ == 0, ex + ": value meets U_P")
        ok(nel <= (22 if kind == "F" else 24), ex + ": formula too large %d" % nel)
        ok(D >> I.u & 1 and not D >> I.v & 1, ex + ": u, v sides")
        ok(I.connected_in_GD(D), ex + ": u, v not connected in G_D")
        st["max elements %s" % kind] = max(st.get("max elements %s" % kind, 0), nel)
        st["exit " + ex] = st.get("exit " + ex, 0) + 1
        return ex

    def F_formula(pairs, S, strict_pair):
        ok(len(pairs) <= 3 and popcnt(S) <= 16, "F-formula shape")
        D = I.dn(S)
        for x, y in pairs:
            D |= I.FR(x, y)
        if strict_pair is not None:
            ok(len(pairs) == 3 and tuple(pairs[2]) == tuple(strict_pair), "strict terms belong to x5, x6")
            for x in strict_pair:
                D |= I.DSTR[x]
        return D, 2 * len(pairs) + popcnt(S)

    def E_formula(pairs, S):
        ok(len(pairs) <= 4 and popcnt(S) <= 16, "E-formula shape")
        D = I.ALL
        for x, y in pairs:
            D &= I.ER(x, y)
        return D & ~I.up(S), 2 * len(pairs) + popcnt(S)

    # N1 and lem:pa-atoms(c) of the fragment
    for a in AP:
        S = I.DSTR[a]
        ok(I.is_downset(S), "N1: dn a minus [a] not a down-set")
        ok(S & UP_ == 0, "N1: dn a minus [a] meets U_P")
        for b in BP:
            if I.lt(b, a):
                ok(S >> b & 1, "N1: b < a missing")
        st["N1 tested"] = st.get("N1 tested", 0) + 1
    # lem:pa-atoms(a), (b) on sampled far pairs
    fa = [(x, y) for x in AP for y in AP if pos[y] - pos[x] >= 6]
    fb = [(x, y) for x in BP for y in BP if pos[y] - pos[x] >= 6]
    for x, y in rng.sample(fa, min(60, len(fa))):
        F = I.FR(x, y)
        ok(F & UP_ == 0 and BPm & ~(C[x] | C[y]) & ~F == 0, "lem:pa-atoms(a)")
    for x, y in rng.sample(fb, min(60, len(fb))):
        E = I.ER(x, y)
        ok(LP & ~E == 0 and E & APm & ~(Cp[x] | Cp[y]) == 0, "lem:pa-atoms(b)")

    if len(AP) <= 3:
        D, n = E_formula([], APm)
        return final(D, "E", n, "|A_P|<=3")
    if len(BP) <= 3:
        D, n = F_formula([], BPm, None)
        return final(D, "F", n, "|B_P|<=3")

    nth = 2 if "stagefour" in MUT else 3
    marg = (0,) if "margin2" in MUT else (0, 2, 4)
    RM = 2 if "margin2" in MUT else 6

    def stage0(pp):
        ell = {a: min([pp[b] for b in bits(C[a])], default=INF) for a in AP}
        rr = {a: max([pp[b] for b in bits(C[a])], default=-INF) for a in AP}
        sg = {b: min([pp[a] for a in bits(Cp[b])], default=INF) for b in BP}
        ta = {b: max([pp[a] for a in bits(Cp[b])], default=-INF) for b in BP}
        oL = sorted(AP, key=lambda a: (-ell[a], key[a]))
        oR = sorted(AP, key=lambda a: (rr[a], key[a]))
        oS = sorted(BP, key=lambda b: (-sg[b], key[b]))
        oT = sorted(BP, key=lambda b: (ta[b], key[b]))
        ls, rs, ss, ts = ell[oL[nth]], rr[oR[nth]], sg[oS[nth]], ta[oT[nth]]

        def pair(o):
            if "near" in MUT:
                return (o[0], o[1])
            s = sorted(o[:nth + 1], key=lambda x: pp[x])
            if "stagefour" not in MUT:
                ok(pp[s[-1]] - pp[s[0]] >= 6, "threshold pair not far")
            return (s[0], s[-1])
        aL, aR, bS, bT = pair(oL), pair(oR), pair(oS), pair(oT)
        FL, FRr, ES, ET = I.FR(*aL), I.FR(*aR), I.ER(*bS), I.ER(*bT)
        for F in (FL, FRr):
            ok(F & UP_ == 0, "FR_l / FR_r meets U_P")
        for E in (ES, ET):
            ok(LP & ~E == 0, "ER_s / ER_t misses L_P")
        for b in BP:
            if pp[b] < ls:
                ok(FL >> b & 1, "FR_l misses b with pos < l*")
            if pp[b] > rs:
                ok(FRr >> b & 1, "FR_r misses b with pos > r*")
        for a in AP:
            if pp[a] < ss:
                ok(not ES >> a & 1, "ER_s contains a with pos < s*")
            if pp[a] > ts:
                ok(not ET >> a & 1, "ER_t contains a with pos > t*")
        sp = set(ss + d for d in marg) | set(ts - d for d in marg)
        lp = set(ls + d for d in marg) | set(rs - d for d in marg)
        E0 = set(oL[:nth]) | set(oR[:nth]) | {a for a in AP if pp[a] in sp}
        H0 = set(oS[:nth]) | set(oT[:nth]) | {b for b in BP if pp[b] in lp}
        ok(len(E0) <= 12 and len(H0) <= 12, "E_0, H_0 sizes")
        Fs = FL | FRr | I.dn(msk(H0))
        Es = ES & ET & ~I.up(msk(E0))
        R0 = [a for a in AP if Es >> a & 1]
        C0 = [b for b in BP if not Fs >> b & 1]
        return dict(ell=ell, rr=rr, sg=sg, ta=ta, ls=ls, rs=rs, ss=ss, ts=ts, aL=aL, aR=aR, bS=bS, bT=bT,
                    E0=frozenset(E0), H0=frozenset(H0), Fs=Fs, Es=Es, R0=frozenset(R0), C0=frozenset(C0))

    s0 = stage0(pos)
    Fs, Es, R0, C0, E0, H0 = s0["Fs"], s0["Es"], s0["R0"], s0["C0"], s0["E0"], s0["H0"]
    ok(Fs & UP_ == 0 and LP & ~Es == 0, "(dagger) for F*, E*")
    if not C0:
        D, n = F_formula([s0["aL"], s0["aR"]], msk(H0), None)
        ok(D == Fs, "F* as F-formula")
        return final(D, "F", n, "C0 empty")
    if not R0:
        D, n = E_formula([s0["bS"], s0["bT"]], msk(E0))
        return final(D, "E", n, "R0 empty")
    ls, rs, ss, ts = s0["ls"], s0["rs"], s0["ss"], s0["ts"]
    ok(max(abs(ls), abs(rs), abs(ss), abs(ts)) < INF, "thresholds not positions")

    # classes
    for a in R0:
        for e in highs:
            if I.leq(e, a):
                ok(e in R0 and I.tied(e, a), "class of R_0 not closed")
    for h in C0:
        for f in lows:
            if I.leq(h, f):
                ok(f in C0 and I.tied(f, h), "class of C_0 not closed")

    def classes(S):
        out = []
        seen = set()
        for x in sorted(S, key=lambda y: pos[y]):
            if x in seen:
                continue
            c = frozenset(y for y in S if I.tied(x, y))
            seen |= c
            out.append(c)
        return out

    clR, clC = classes(R0), classes(C0)

    def ranges(s, pp):
        for c in clR:
            for a in c:
                ok(s["ss"] + RM <= pp[a] <= s["ts"] - RM, "eq:pa-ranges-r position")
                ok(s["ell"][a] <= s["ls"] and s["rr"][a] >= s["rs"], "eq:pa-ranges-r l, r")
        for c in clC:
            for h in c:
                ok(s["ls"] + RM <= pp[h] <= s["rs"] - RM, "eq:pa-ranges-c position")
                ok(s["sg"][h] <= s["ss"] and s["ta"][h] >= s["ts"], "eq:pa-ranges-c s, t")
        ok(s["ts"] - s["ss"] >= 2 * RM and s["rs"] - s["ls"] >= 2 * RM, "gaps >= 12")
        # N2 (i), (ii)
        for c in clC:
            ok(any(not (s["ss"] <= pp[h] <= s["ts"]) for h in c), "N2(i): class of C_0 inside [s*, t*]")
        for c in clR:
            ok(any(not (s["ls"] <= pp[a] <= s["rs"]) for a in c), "N2(ii): class of R_0 inside [l*, r*]")
        c1 = s["ss"] < s["ls"] and s["ts"] < s["rs"]
        c2 = s["ls"] < s["ss"] and s["rs"] < s["ts"]
        ok(c1 or c2, "N2(iii): ranges do not cross")
        return 1 if c1 else 2

    case = ranges(s0, pos)
    st["case %d" % case] = st.get("case %d" % case, 0) + 1
    pp = pos
    s = s0
    if case == 2 and "noreverse" not in MUT:
        pr = {x: q - pos[x] for x in pos}
        s1 = stage0(pr)
        for k in ("E0", "H0", "Fs", "Es", "R0", "C0"):
            ok(s1[k] == s0[k], "reversal changes " + k)
        ok((s1["ls"], s1["rs"], s1["ss"], s1["ts"]) == (q - rs, q - ls, q - ts, q - ss), "reversal thresholds")
        ok(ranges(s1, pr) == 1, "reversal does not give case 1")
        pp, s = pr, s1
    ls, rs, ss, ts = s["ls"], s["rs"], s["ss"], s["ts"]
    Pos = {}
    for c in clR + clC:
        z = sorted(pp[x] for x in c)
        for x in c:
            Pos[x] = z
    # N2 (iv)
    for c in clC:
        ok(any(pp[h] > ts for h in c), "N2(iv): class of C_0 without a position > t*")
        if any(pp[h] <= ts for h in c):
            st["C0 class with positions on both sides of t*"] = st.get("C0 class with positions on both sides of t*", 0) + 1

    # (star): all a, h if few, else a sample
    pairs = [(a, h) for a in R0 for h in C0 if not I.leq(h, a)]
    if len(pairs) > 4000:
        pairs = rng.sample(pairs, 4000)
    R0m, C0m = msk(R0), msk(C0)
    for a, h in pairs:
        Z = sorted(set(Pos[a]) | set(Pos[h]))
        al = [pp[x] for x in bits(R0m & Cp[h])]
        be = [pp[y] for y in bits(C0m & C[a])]
        p1, p4 = s["sg"][h], s["rr"][a]
        ok(p1 <= ss and p4 >= rs, "(star): p1, p4")
        ok(all(ss + RM <= z <= rs - RM for z in Z + al + be), "(star): positions inside [s*+6, r*-6]")
        for x in al:
            for y in be:
                lo, hi = min(x, y), max(x, y)
                i = bisect.bisect_left(Z, lo)
                ok(i < len(Z) and Z[i] <= hi, "(star) fails")
                st["(star) quadruples"] = st.get("(star) quadruples", 0) + 1

    # Stage 1
    clR.sort(key=lambda c: max(pp[x] for x in c))
    lasts = [max(pp[x] for x in c) for c in clR]
    ok(len(set(lasts)) == len(lasts), "last positions not distinct")
    if len(clR) <= 4:
        Ak = msk(rng.choice(sorted(c)) for c in clR)
        D, n = E_formula([s["bS"], s["bT"]], msk(E0) | Ak)
        return final(D, "E", n, "few classes")
    kap = clR[:4]
    pstar = lasts[3]
    for c in clR[4:]:
        ok(max(pp[x] for x in c) > pstar, "other class not in tail")
    for c in clC:
        ok(any(pp[h] > pstar for h in c), "class of C_0 without tail position")
    Ak = msk(rng.choice(sorted(c)) for c in kap)
    a1 = max(kap[0], key=lambda x: pp[x])
    a2 = max(kap[3], key=lambda x: pp[x])
    ok(abs(pp[a2] - pp[a1]) >= 6, "a1, a2 not far")
    F1 = Fs | I.FR(a1, a2)
    if "noS" not in MUT:
        F1 |= I.DSTR[a1] | I.DSTR[a2]
    ok(F1 & UP_ == 0, "F^1 meets U_P")
    C1 = [c for c in clC if any(not F1 >> h & 1 for h in c)]
    for c in C1:
        for h in c:
            ok(not F1 >> h & 1, "class of C_1 partly inside F^1")
            ok((C[a1] | C[a2]) >> h & 1, "C_1 element not a contact of a1 or a2")
            ok(not I.leq(h, a1) and not I.leq(h, a2), "eq:pa-not-below fails")
    st["C_1 max"] = max(st.get("C_1 max", 0), len(C1))
    if len(C1) <= 4:
        H1 = msk(rng.choice(sorted(c)) for c in C1)
        strict = None if "noS" in MUT else (a1, a2)
        D, n = F_formula([s["aL"], s["aR"], (a1, a2)], msk(H0) | H1, strict)
        ok(D & ~F1 & BPm == BPm & ~F1, "Shape A covers B_P")
        return final(D, "F", n, "Shape A")
    for _ in range(4):
        five = rng.sample(C1, 5)
        hs = sorted((rng.choice(sorted(c)) for c in five), key=lambda x: pp[x])
        h1, h3, h0, h2, h4 = hs
        ok(pp[h2] - pp[h1] >= 6 and pp[h4] - pp[h3] >= 6, "Shape B pairs not far")
        prs = [s["bS"], s["bT"], (h1, h2)] + ([] if "onepair" in MUT else [(h3, h4)])
        D, n = E_formula(prs, msk(E0) | Ak)
        ok(D & APm == 0, "Shape B: D meets A_P")
        final(D, "E", n, "Shape B")
    return "Shape B"
