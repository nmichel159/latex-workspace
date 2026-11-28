"""The proof of thm:pa-formulas with smaller sets E_0, H_0 (peeling-f.md, Section 1), on a concrete instance.

construct(I, P, var, rng) follows the proof step by step, asserts every intermediate claim with chk(), checks the final
down-set (contains B_P, misses A_P) and returns a dict with the branch taken and the number k of distinct elements of
the formula.  Variants (VARIANTS): the article (A24), uniform smaller margins (U22), case-dependent sets (C20, C19).
Ties among thresholds are broken at random (rng), so repeated calls test other tie-breakings.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKS = os.path.normpath(os.path.join(HERE, "..", "..", "checks"))
if CHECKS not in sys.path:
    sys.path.insert(0, CHECKS)
from zz_core import INF, ClaimFail, bits, chk  # noqa: E402,F401
from zz_proof import Walk  # noqa: E402

# e_s, e_t: columns at sigma*, sigma*+2, ... and at tau*, tau*-2, ... go into E_0;
# e_l, e_r: rows at l*, l*+2, ... and at r*, r*-2, ... go into H_0.
# E0_l / E0_r: first three by l / by r in E_0; H0_s / H0_t: first three by sigma / by tau in H_0.
VARIANTS = {
    "A24": dict(dep=False, e_s=3, e_t=3, e_l=3, e_r=3, E0_l=True, E0_r=True, H0_s=True, H0_t=True, bound=24),
    "U22": dict(dep=False, e_s=2, e_t=2, e_l=3, e_r=3, E0_l=True, E0_r=True, H0_s=True, H0_t=True, bound=22),
    "C20": dict(dep=True, e_s=4, e_t=1, e_l=3, e_r=1, E0_l=False, E0_r=True, H0_s=True, H0_t=True, bound=20),
    "C19": dict(dep=True, e_s=2, e_t=2, e_l=2, e_r=3, E0_l=False, E0_r=True, H0_s=True, H0_t=False, bound=19),
    # (star) only for alpha, beta > sigma* + 8 (all tail positions): one margin element on each side suffices
    "U20": dict(dep=False, e_s=1, e_t=1, e_l=1, e_r=1, E0_l=True, E0_r=True, H0_s=True, H0_t=True, bound=20,
                star_min=8),
    "C16": dict(dep=True, e_s=1, e_t=0, e_l=0, e_r=1, E0_l=False, E0_r=True, H0_s=True, H0_t=False, bound=16,
                star_min=8),
    # the flow of the fragment frag-c16-proof.tex: reversal if l* < sigma* and r* < tau*; then R_0 or C_0 with at most
    # four classes; then crossing ranges exclude the nested cases
    "C16x": dict(dep=True, flow="cross", e_s=1, e_t=0, e_l=0, e_r=1, E0_l=False, E0_r=True, H0_s=True, H0_t=False,
                 bound=16, star_min=8),
}


# deliberately weakened variants of C16 (the harness must detect failures on some instances)
MUTANTS = {
    "M-noR": dict(VARIANTS["C16"], E0_r=False, bound=99),
    "M-noS": dict(VARIANTS["C16"], H0_s=False, bound=99),
    "M-es0": dict(VARIANTS["C16"], e_s=0, bound=99),
    "M-er0": dict(VARIANTS["C16"], e_r=0, bound=99),
    "M-star2": dict(VARIANTS["C16"], star_min=2, bound=99),
    "M-noAk": dict(VARIANTS["C16"], noAk=True, bound=99),
}


def mask_of(xs):
    m = 0
    for x in xs:
        m |= 1 << x
    return m


def construct(I, P, var, rng, depth=0, star_cap=400):
    V = VARIANTS[var] if var in VARIANTS else MUTANTS[var]
    W = Walk(I, P)
    A, B, pos = list(W.A), list(W.B), W.pos
    Am, Bm = W.Am, W.Bm
    q = W.q
    out = {"var": var, "rev": depth}

    def ok(D):
        return I.is_downset(D) and (Bm & ~D == 0) and (D & Am == 0)

    def finish(branch, D, elems):
        chk(ok(D), "final down-set wrong in branch " + branch)
        out["branch"] = branch
        out["k"] = len(set(elems))
        chk(out["k"] <= V["bound"], "k = %d > bound %d in branch %s" % (out["k"], V["bound"], branch))
        return out

    def cls(x, kind_mask):
        return I.CL[x] & kind_mask

    def Pos(x):
        return W.Pos(x)

    if len(A) <= 3:
        return finish("small-A", I.ALL & ~I.up(Am), A)
    if len(B) <= 3:
        return finish("small-B", I.dn(Bm), B)

    rnd = {x: rng.random() for x in A + B}
    lA, rA, sB, tB = {}, {}, {}, {}
    for a in A:
        ps = [pos[b] for b in bits(W.C(a))]
        lA[a] = min(ps) if ps else INF
        rA[a] = max(ps) if ps else -INF
    for b in B:
        ps = [pos[a] for a in bits(W.Cp(b))]
        sB[b] = min(ps) if ps else INF
        tB[b] = max(ps) if ps else -INF
    ord_l = sorted(A, key=lambda a: (-lA[a], rnd[a]))
    ord_r = sorted(A, key=lambda a: (rA[a], rnd[a]))
    ord_s = sorted(B, key=lambda b: (-sB[b], rnd[b]))
    ord_t = sorted(B, key=lambda b: (tB[b], rnd[b]))
    ls, rs = lA[ord_l[3]], rA[ord_r[3]]
    ss, ts = sB[ord_s[3]], tB[ord_t[3]]

    def pair(four):
        f = sorted(four, key=lambda x: pos[x])
        chk(pos[f[-1]] - pos[f[0]] >= 6, "far pair among the first four")
        return f[0], f[-1]

    al = pair(ord_l[:4])
    ar = pair(ord_r[:4])
    bs = pair(ord_s[:4])
    bt = pair(ord_t[:4])
    FRl, FRr = I.FR(*al), I.FR(*ar)
    ERs, ERt = I.ER(*bs), I.ER(*bt)
    chk(FRl & Am == 0 and FRr & Am == 0, "FR_l, FR_r miss U_P")
    chk(all(FRl >> b & 1 for b in B if pos[b] < ls), "FR_l contains rows left of l*")
    chk(all(FRr >> b & 1 for b in B if pos[b] > rs), "FR_r contains rows right of r*")
    chk(Bm & ~ERs == 0 and Bm & ~ERt == 0, "ER_sigma, ER_tau contain L_P")
    chk(all(not ERs >> a & 1 for a in A if pos[a] < ss), "ER_sigma misses columns left of sigma*")
    chk(all(not ERt >> a & 1 for a in A if pos[a] > ts), "ER_tau misses columns right of tau*")
    # infinite thresholds: one atom suffices
    if ls == INF:
        return finish("l*=inf", FRl, al)
    if rs == -INF:
        return finish("r*=-inf", FRr, ar)
    if ss == INF:
        return finish("sigma*=inf", ERs, bs)
    if ts == -INF:
        return finish("tau*=-inf", ERt, bt)
    chk(ls % 2 != ss % 2 and rs % 2 != ts % 2, "parity of thresholds")
    out["thr"] = (ls, rs, ss, ts)

    def cols_at(ps):
        return {a for a in A if pos[a] in ps}

    def rows_at(ps):
        return {b for b in B if pos[b] in ps}

    nested_b = ls < ss and ts < rs      # [sigma*, tau*] inside (l*, r*)
    nested_a = ss < ls and rs < ts      # [l*, r*] inside (sigma*, tau*)
    case1 = ss < ls and ts < rs
    case2 = ls < ss and rs < ts
    chk(nested_a + nested_b + case1 + case2 == 1, "exactly one case")

    cross = V.get("flow") == "cross"
    if cross:
        if case2:
            chk(depth == 0, "reversal must leave case 2")
            return construct(I, list(P)[::-1], var, rng, depth + 1, star_cap)
    elif V["dep"]:
        if nested_b:
            E1 = set(ord_l[:3]) | set(ord_r[:3]) | cols_at({ss, ts})
            D = (ERs & ERt) & ~I.up(mask_of(E1))
            return finish("nested-b", D, list(bs) + list(bt) + list(E1))
        if nested_a:
            H1 = set(ord_s[:3]) | set(ord_t[:3]) | rows_at({ls, rs})
            D = FRl | FRr | I.dn(mask_of(H1))
            return finish("nested-a", D, list(al) + list(ar) + list(H1))
        if case2:
            chk(depth == 0, "reversal must give case 1")
            return construct(I, list(P)[::-1], var, rng, depth + 1, star_cap)

    margE = {ss + 2 * i for i in range(V["e_s"])} | {ts - 2 * i for i in range(V["e_t"])}
    margH = {ls + 2 * i for i in range(V["e_l"])} | {rs - 2 * i for i in range(V["e_r"])}
    E0 = cols_at(margE)
    if V["E0_l"]:
        E0 |= set(ord_l[:3])
    if V["E0_r"]:
        E0 |= set(ord_r[:3])
    H0 = rows_at(margH)
    if V["H0_s"]:
        H0 |= set(ord_s[:3])
    if V["H0_t"]:
        H0 |= set(ord_t[:3])
    Fs = FRl | FRr | I.dn(mask_of(H0))
    Es = (ERs & ERt) & ~I.up(mask_of(E0))
    chk(Fs & Am == 0, "F* misses U_P")
    chk(Bm & ~Es == 0, "E* contains L_P")
    C0 = [b for b in B if not Fs >> b & 1]
    R0 = [a for a in A if Es >> a & 1]
    elF = list(al) + list(ar)
    elE = list(bs) + list(bt)
    if cross:
        def classes_of(xs, km):
            out_, seen_ = [], 0
            for x in xs:
                if not seen_ >> x & 1:
                    c = cls(x, km)
                    seen_ |= c
                    out_.append(c)
            return out_
        Rc, Cc = classes_of(R0, Am), classes_of(C0, Bm)
        if len(Rc) <= 4:
            reps = [min(bits(c)) for c in Rc]
            return finish("x: R0 <= 4 classes", Es & ~I.up(mask_of(reps)), elE + list(E0) + reps)
        if len(Cc) <= 4:
            reps = [min(bits(c)) for c in Cc]
            return finish("x: C0 <= 4 classes", Fs | I.dn(mask_of(reps)), elF + list(H0) + reps)
    if not C0:
        return finish("C0 empty", Fs, elF + list(H0))
    if not R0:
        return finish("R0 empty", Es, elE + list(E0))
    R0m, C0m = mask_of(R0), mask_of(C0)
    for a in R0:
        chk(cls(a, Am) & ~R0m == 0, "classes of R_0 inside R_0")
        P_a = Pos(a)
        chk(all(ss + 2 * V["e_s"] <= p <= ts - 2 * V["e_t"] for p in P_a), "range of R_0")
        chk(rA[a] >= rs, "r(a) >= r*")
        if V["E0_l"]:
            chk(lA[a] <= ls, "l(a) <= l*")
    for h in C0:
        chk(cls(h, Bm) & ~C0m == 0, "classes of C_0 inside C_0")
        P_h = Pos(h)
        chk(all(ls + 2 * V["e_l"] <= p <= rs - 2 * V["e_r"] for p in P_h), "range of C_0")
        chk(sB[h] <= ss, "sigma(h) <= sigma*")
        if V["H0_t"]:
            chk(tB[h] >= ts, "tau(h) >= tau*")
    if "star_min" not in V:
        chk(ts - ss > 4, "tau* - sigma* > 4")
    if cross:
        chk(ts - ss >= 10 and rs - ls >= 10, "x: tau* - sigma* >= 10 and r* - l* >= 10")
        nb = 0
        for c in Cc:
            if any(tB[h] >= ts for h in bits(c)):
                chk(any(not (ss <= pos[h] <= ts) for h in bits(c)), "x: crossing for C_0")
            else:
                nb += 1
        chk(nb <= 3, "x: at most three classes of C_0 without tau-element")
        na = 0
        for c in Rc:
            if any(lA[a] <= ls for a in bits(c)):
                chk(any(not (ls <= pos[a] <= rs) for a in bits(c)), "x: crossing for R_0")
            else:
                na += 1
        chk(na <= 3, "x: at most three classes of R_0 without l-element")
        chk(not nested_a and not nested_b and not case2, "x: crossing gives case 1")
    if not V["dep"]:
        chk(not nested_a and not nested_b, "uniform sets: R_0, C_0 nonempty exclude the nested cases")
        if case2:
            chk(depth == 0, "reversal must give case 1")
            return construct(I, list(P)[::-1], var, rng, depth + 1, star_cap)
    chk(case1, "case 1 reached")
    out["case"] = 1
    smin = ss + V.get("star_min", -INF)
    # (star), for alpha, beta > smin
    pairs = [(a, h) for a in R0 for h in C0 if not I.leq(h, a)]
    rng.shuffle(pairs)
    for a, h in pairs[:star_cap]:
        Z = Pos(a) + Pos(h)
        al_ = [pos[x] for x in bits(R0m & W.Cp(h)) if pos[x] > smin]
        be_ = [pos[x] for x in bits(C0m & W.C(a)) if pos[x] > smin]
        for x in al_:
            for y in be_:
                lo, hi = min(x, y), max(x, y)
                chk(any(lo <= z <= hi for z in Z), "(star)")
    # one more far pair
    R0cls = []
    seen = 0
    for a in R0:
        if seen >> a & 1:
            continue
        c = cls(a, Am)
        seen |= c
        R0cls.append(c)

    def last(c):
        return max(pos[x] for x in bits(c))

    if len(R0cls) <= 4:
        reps = [min(bits(c), key=lambda x: pos[x]) for c in R0cls]
        D = Es & ~I.up(mask_of(reps))
        return finish("R0 <= 4 classes", D, elE + list(E0) + reps)
    chk(ts - ss >= 8, "tau* - sigma* >= 8 when R_0 has five classes")
    # crossing: a class of C_0 with an element h, tau(h) >= tau*, has a position > tau*
    C0cls = []
    seen = 0
    for h in C0:
        if seen >> h & 1:
            continue
        c = cls(h, Bm)
        seen |= c
        C0cls.append(c)
    good_cls = set()
    for c in C0cls:
        if any(tB[h] >= ts for h in bits(c)):
            chk(any(pos[h] > ts for h in bits(c)), "crossing: a class of C_0 has a position > tau*")
            good_cls.add(c)
    out["C0 classes without tau-element"] = len(C0cls) - len(good_cls)
    R0cls.sort(key=last)
    kap = R0cls[:4]
    pstar = last(kap[3])
    chk(pstar >= ss + 8 and pstar <= ts, "sigma* + 8 <= p* <= tau*")
    a1 = [x for x in bits(kap[0]) if pos[x] == last(kap[0])][0]
    a2 = [x for x in bits(kap[3]) if pos[x] == pstar][0]
    chk(pos[a2] - pos[a1] >= 6, "a_1, a_2 far")
    for c in R0cls[4:]:
        chk(last(c) > pstar, "other classes of R_0 end in the tail")
    for c in good_cls:
        chk(any(pos[h] > pstar for h in bits(c)), "classes of C_0 with a tau-element reach the tail")
    F1 = Fs | I.FR(a1, a2) | I.DSTR[a1] | I.DSTR[a2]
    chk(F1 & Am == 0, "F^1 misses U_P")
    C1 = [c for c in C0cls if not (F1 & c)]
    for c in C0cls:
        chk((F1 & c) == 0 or (c & ~F1) == 0, "classes of C_0 are inside or outside F^1")
    for c in C1:
        for h in bits(c):
            chk((W.C(a1) | W.C(a2)) >> h & 1, "C_1 elements are contacts of a_1 or a_2")
            chk(not I.leq(h, a1) and not I.leq(h, a2), "eq:pa-not-below")
    Ak = [a1, a2] + [min(bits(c), key=lambda x: pos[x]) for c in kap[1:3]]
    if V.get("noAk"):
        Ak = [a1, a2]
    if len(C1) <= 4:
        H1 = [min(bits(c), key=lambda x: pos[x]) for c in C1]
        D = F1 | I.dn(mask_of(H1))
        return finish("Shape A", D, elF + [a1, a2] + list(H0) + H1)
    chk(any(c in good_cls for c in C1), "some class of C_1 has a position in the tail")
    out["C1 classes without tau-element"] = sum(1 for c in C1 if c not in good_cls)
    five = rng.sample(C1, 5)
    hs = sorted([rng.choice(list(bits(c))) for c in five], key=lambda x: pos[x])
    h1, h3, h0, h2, h4 = hs
    chk(pos[h2] - pos[h1] >= 6 and pos[h4] - pos[h3] >= 6, "Shape B: far pairs")
    D = Es & I.ER(h1, h2) & I.ER(h3, h4) & ~I.up(mask_of(Ak))
    return finish("Shape B", D, elE + [h1, h2, h3, h4] + list(E0) + Ak)
