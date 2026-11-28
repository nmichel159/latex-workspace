"""The shortened proof of thm:pa-formulas (fragment simplify-pa/pa-new.tex), step by step, with every claim asserted.

Differences to checks/zz_proof.construct:
- the atom EP and the set S' are replaced by the strict down-sets S(x) = dn x minus [x];
- the positions of the classes of C_0 and R_0 outside the other range are asserted before the orientation (the new order of the argument);
- the F-formula has at most 22 elements, the E-formula at most 24.
Reuses checks/ read-only by import.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKS = os.path.normpath(os.path.join(HERE, "..", "..", "checks"))
sys.path.insert(0, CHECKS)

from zz_core import INF, ClaimFail, bits, chk, popcnt  # noqa: E402
from zz_proof import Stage0, Walk, check_lemmas, classes_of, final, last_pos, mask_of, star_test  # noqa: E402


def S_atom(I, x):
    """dn x minus [x]: the elements strictly below x."""
    return I.DN[x] & ~I.CL[x]


def F_new(I, pairs, Sx, S):
    """FR of up to three pairs, the strict down-sets of the elements in Sx (at most two, both in the third pair), and dn S."""
    chk(len([p for p in pairs if p is not None]) <= 3, "F-formula: at most three pairs")
    chk(popcnt(S) <= 16, "F-formula: |S| <= 16")
    D = I.dn(S)
    for pr in pairs:
        if pr is not None:
            D |= I.FR(*pr)
    for x in Sx:
        D |= S_atom(I, x)
    return D


def E_new(I, pairs, S):
    chk(len([p for p in pairs if p is not None]) <= 4, "E-formula: at most four pairs")
    chk(popcnt(S) <= 16, "E-formula: |S| <= 16")
    D = I.ALL
    for pr in pairs:
        if pr is not None:
            D &= I.ER(*pr)
    return D & ~I.up(S)


def construct_new(w, cfg, rng, st):
    I = w.I
    if cfg.check_lemmas:
        check_lemmas(w, cfg, rng, st)
    st["walks"] += 1
    # lem:pa-atoms(c), new form: S(a) misses U_P and contains every b in B_P with b < a
    for a in w.A:
        Sa = S_atom(I, a)
        chk(I.is_downset(Sa), "S(a) is a down-set")
        chk(Sa & w.U == 0, "S(a) misses U_P")
        for b in w.B:
            if I.lt(b, a):
                chk(Sa >> b & 1, "S(a) contains b < a")
    if len(w.A) <= 3:
        D = E_new(I, [], mask_of(w.A))
        final(w, D, "small A", st)
        return "small A"
    if len(w.B) <= 3:
        D = F_new(I, [], [], mask_of(w.B))
        final(w, D, "small B", st)
        return "small B"
    S0 = Stage0(w, cfg, rng)
    if S0.C0 == 0:
        D = F_new(I, [S0.pl, S0.pr], [], S0.H0m)
        chk(D == S0.Fs, "F* value")
        final(w, D, "C_0 empty", st)
        return "C0 empty"
    if S0.R0 == 0:
        D = E_new(I, [S0.ps, S0.pt], S0.E0m)
        chk(D == S0.Es, "E* value")
        final(w, D, "R_0 empty", st)
        return "R0 empty"
    chk(S0.ls < INF and S0.rs > -INF and S0.ss < INF and S0.ts > -INF, "thresholds are positions")
    m = cfg.margin
    # ranges (eq:pa-ranges-r, eq:pa-ranges-c), as in the article
    for a in bits(S0.R0):
        for t in w.Pos(a):
            chk(S0.ss + m <= t <= S0.ts - m, "ranges r")
        chk(S0.l[a] <= S0.ls and S0.r[a] >= S0.rs, "ranges r: l, r")
    for h in bits(S0.C0):
        for t in w.Pos(h):
            chk(S0.ls + m <= t <= S0.rs - m, "ranges c")
        chk(S0.s[h] <= S0.ss and S0.t[h] >= S0.ts, "ranges c: sigma, tau")
    # new step "Positions": every class of C_0 has a position outside [sigma*, tau*], every class of R_0 one outside [l*, r*]
    for h in bits(S0.C0):
        chk(any(t < S0.ss or t > S0.ts for t in w.Pos(h)), "Positions: class of C_0 inside [sigma*, tau*]")
    for a in bits(S0.R0):
        chk(any(t < S0.ls or t > S0.rs for t in w.Pos(a)), "Positions: class of R_0 inside [l*, r*]")
    # orientation: crossing
    chk(not (S0.ss < S0.ls and S0.rs < S0.ts), "nested 1")
    chk(not (S0.ls < S0.ss and S0.ts < S0.rs), "nested 2")
    if S0.ls < S0.ss:
        chk(S0.rs < S0.ts, "crossing 2")
        st["orientation: reversed"] += 1
        w2 = Walk(I, w.W[::-1])
        S2 = Stage0(w2, cfg, rng, orders=(S0.or_, S0.ol, S0.ot, S0.os_))
        chk(S2.Fs == S0.Fs and S2.Es == S0.Es and S2.R0 == S0.R0 and S2.C0 == S0.C0, "reversal keeps the sets")
        chk((S2.ls, S2.rs, S2.ss, S2.ts) == (w.q - S0.rs, w.q - S0.ls, w.q - S0.ts, w.q - S0.ss), "reversal: thresholds")
        w, S0 = w2, S2
    else:
        st["orientation: direct"] += 1
    chk(S0.ss < S0.ls and S0.ts < S0.rs, "crossing 1")
    for h in bits(S0.C0):
        chk(any(t > S0.ts for t in w.Pos(h)), "class of C_0 has a position > tau*")
    if cfg.check_lemmas:
        star_test(w, S0, S0.R0, S0.C0, cfg, rng, st)
    # Stage 1
    Rcl = sorted(classes_of(w, S0.R0), key=lambda c: last_pos(w, c))
    Ccl = classes_of(w, S0.C0)
    if len(Rcl) <= 4:
        Ak = [rng.choice(list(bits(c))) for c in Rcl]
        D = E_new(I, [S0.ps, S0.pt], S0.E0m | mask_of(Ak))
        final(w, D, "R_0 has at most 4 classes", st)
        return "few classes"
    kap = Rcl[:4]
    ps = last_pos(w, kap[3])
    Ak = [rng.choice(list(bits(c))) for c in kap]
    a1 = w.W[last_pos(w, kap[0])]
    a2 = w.W[last_pos(w, kap[3])]
    chk(abs(w.pos[a1] - w.pos[a2]) >= 6, "a_1, a_2 far")
    F1 = S0.Fs | I.FR(a1, a2)
    if not os.environ.get("MUT_NO_S"):  # mutation test: without the strict down-sets eq:pa-not-below must fail somewhere
        F1 |= S_atom(I, a1) | S_atom(I, a2)
    chk(I.is_downset(F1) and F1 & w.U == 0, "F^1 down-set missing U_P")
    C1 = [c for c in Ccl if c & ~F1]
    for c in C1:
        chk(c & F1 == 0, "class of C_1 outside F^1")
        for g in bits(c):
            chk((w.C(a1) | w.C(a2)) >> g & 1, "g in C(a_1) cup C(a_2)")
            chk(not I.leq(g, a1) and not I.leq(g, a2), "eq:pa-not-below")
    st["C_1 max"] = max(st["C_1 max"], len(C1))
    if len(C1) <= 4:
        H1 = [rng.choice(list(bits(c))) for c in C1]
        D = F_new(I, [S0.pl, S0.pr, (a1, a2)], [a1, a2], S0.H0m | mask_of(H1))
        chk(D == F1 | I.dn(mask_of(H1)), "Shape A value")
        n_el = 6 + popcnt(S0.H0m | mask_of(H1))
        chk(n_el <= 22, "Shape A: at most 22 elements")
        final(w, D, "Shape A (C_1 empty)" if not C1 else "Shape A (C_1 nonempty)", st)
        return "Shape A"
    chosen = rng.sample(C1, 5)
    els = sorted((rng.choice(list(bits(c))) for c in chosen), key=lambda x: w.pos[x])
    h1, h3, h0, h2, h4 = els
    chk(abs(w.pos[h1] - w.pos[h2]) >= 6 and abs(w.pos[h3] - w.pos[h4]) >= 6, "far pairs of Shape B")
    D = E_new(I, [S0.ps, S0.pt, (h1, h2), (h3, h4)], S0.E0m | mask_of(Ak))
    final(w, D, "Shape B", st)
    st["tail p* < tau*"] += 1 if ps < S0.ts else 0
    return "Shape B"
