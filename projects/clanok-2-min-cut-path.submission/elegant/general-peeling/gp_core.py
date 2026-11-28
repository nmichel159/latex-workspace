"""Row thresholds plus middle rows: the construction of general-peeling.md, Section 1, on a concrete instance.

analyse(I, P) returns a dict with the thresholds, the middle rows, the claim data and the down-sets of both modes,
each checked as a real down-set that contains B_P and misses A_P.  Elements are counted as distinct elements of Q.

Construction (Section 1 of the report):
  - order A_P by non-increasing l(a) (leftmost position of C(a)); l* = l of the 4th; FR_l = FR(first, last by position
    among the first four); the same with r (non-decreasing, rightmost position);
  - regular columns: A_P minus the first three in each order;
  - middle rows: rows t in B_P whose class positions Pos[t] lie in the open interval (l*, r*);
  - column mode: a far pair t, t' of middle rows, D = ER(t, t') & T(t) & T(t') minus up X, X one element per class of A_P
    left inside;
  - row mode: D = FR_l | FR_r | dn Y, Y one element per class of B_P left outside.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKS = os.path.normpath(os.path.join(HERE, "..", "..", "checks"))
MF = os.path.normpath(os.path.join(HERE, "..", "min-formula"))
K4 = os.path.normpath(os.path.join(HERE, "..", "k4-proof"))
for p in (CHECKS, MF, K4):
    if p not in sys.path:
        sys.path.insert(0, p)
from zz_core import bits, popcnt  # noqa: E402
from zz_proof import Walk  # noqa: E402

INF = 10 ** 9


def S_atom(I, x):
    return I.DSTR[x]


def T_atom(I, x):
    return I.ALL & ~I.USTR[x]


def classes(I, elts):
    """Partition of a list of elements into tie classes (lists)."""
    out = []
    seen = 0
    for x in elts:
        if seen >> x & 1:
            continue
        c = [y for y in elts if I.CL[x] >> y & 1]
        for y in c:
            seen |= 1 << y
        out.append(c)
    return out


def thresholds(W, A, key, reverse):
    """Order A by key (non-increasing if reverse); return (value of 4th, first, last by position among first four,
    set of first three)."""
    order = sorted(A, key=lambda a: (key(a), W.pos[a]), reverse=reverse)
    four = order[:4]
    val = key(order[3])
    f4 = sorted(four, key=lambda a: W.pos[a])
    return val, f4[0], f4[-1], set(order[:3])


def analyse(I, P, far=6):
    W = Walk(I, P)
    A, B = list(W.A), list(W.B)
    pos = W.pos
    res = {"nA": len(A), "nB": len(B)}
    clA, clB = classes(I, A), classes(I, B)
    res["clA"], res["clB"] = len(clA), len(clB)
    res["tiesA"] = sum(1 for c in clA if len(c) > 1)
    res["tiesB"] = sum(1 for c in clB if len(c) > 1)
    Am, Bm = W.Am, W.Bm

    def ok(D):
        return I.is_downset(D) and (Bm & ~D == 0) and (D & Am == 0)

    res["trivial"] = min(len(clA), len(clB))
    if len(clA) <= 3 or len(clB) <= 3 or len(A) < 4:
        res["mode"] = "small"
        res["k"] = min(len(clA), len(clB))
        return res
    lpos = {}
    rpos = {}
    for a in A:
        ps = [pos[b] for b in bits(W.C(a))]
        lpos[a] = min(ps) if ps else INF
        rpos[a] = max(ps) if ps else -INF
    ls, al1, al2, firstl = thresholds(W, A, lambda a: lpos[a], True)
    rs, ar1, ar2, firstr = thresholds(W, A, lambda a: rpos[a], False)
    res["l*"], res["r*"] = ls, rs
    FRl, FRr = I.FR(al1, al2), I.FR(ar1, ar2)
    chkfar = abs(pos[al1] - pos[al2]) >= 6 and abs(pos[ar1] - pos[ar2]) >= 6
    res["thr_far"] = chkfar
    Fst = FRl | FRr
    # every row with position < l* or > r* is inside Fst (lem:pa-atoms(a))
    res["thr_ok"] = all(Fst >> b & 1 for b in B if pos[b] < ls or pos[b] > rs) and (Fst & Am == 0)
    rowsleft = [b for b in B if not Fst >> b & 1]
    rowcls = classes(I, rowsleft)
    D_row = Fst
    for c in rowcls:
        D_row |= I.DN[c[0]]
    res["row_k"] = len({al1, al2, ar1, ar2}) + len(rowcls)
    res["row_ok"] = ok(D_row)
    res["row_classes"] = len(rowcls)
    reg = [a for a in A if a not in firstl and a not in firstr]
    regset = set(reg)
    res["nirreg"] = len(A) - len(reg)
    # regular columns outside [l*, r*] (needs r* - l* > 4 in the tie-free case)
    res["reg_inside"] = sum(1 for a in reg if ls < pos[a] < rs)
    middle = [t for t in B if all(ls < p < rs for p in W.Pos(t))]
    res["nmiddle"] = len(middle)
    # claim: non-strict regular B-contacts of a middle row
    worst = 0
    worst_cls = 0
    for t in middle:
        K = [a for a in bits(W.Cp(t)) if a in regset and not I.lt(t, a)]
        worst = max(worst, len(K))
        worst_cls = max(worst_cls, len(classes(I, K)))
    res["claim_max"] = worst
    res["claim_max_cls"] = worst_cls
    # column mode over every far pair of middle rows
    best = None
    first = None
    for i, t in enumerate(middle):
        for t2 in middle[i + 1:]:
            if abs(pos[t] - pos[t2]) < far:
                continue
            D = I.ER(t, t2) & T_atom(I, t) & T_atom(I, t2)
            inside = [a for a in A if D >> a & 1]
            cl = classes(I, inside)
            for c in cl:
                D &= ~I.UP[c[0]]
            k = 2 + len(cl)
            good = ok(D)
            nreg_in = sum(1 for c in cl if any(a in regset for a in c) and all(a in regset for a in c))
            rec = (k, good, nreg_in, pos[t], pos[t2])
            if first is None:
                first = rec
            if best is None or rec[0] < best[0]:
                best = rec
    res["col_first"] = first
    res["col_best"] = best
    # extended row mode (exploration, Section 6 of the report): FR_l | FR_r | FR(a, a') | S(a) | S(a') | dn(rest),
    # best far pair (a, a') of A_P
    rowx = None
    if rowcls:
        Asorted = sorted(A, key=lambda a: pos[a])
        for i, a in enumerate(Asorted):
            for a2 in Asorted[i + 1:]:
                if pos[a2] - pos[a] < far:
                    continue
                G = Fst | I.FR(a, a2) | S_atom(I, a) | S_atom(I, a2)
                rest = classes(I, [b for b in B if not G >> b & 1])
                kk = len({al1, al2, ar1, ar2, a, a2}) + len(rest)
                if rowx is None or kk < rowx:
                    rowx = kk
    res["rowx_best"] = rowx if rowx is not None else res["row_k"]
    res["primal_best"] = min(res["rowx_best"], res["row_k"], best[0] if best else 99)
    if first is not None:
        res["mode"] = "column"
        res["k"] = first[0]
        res["k_ok"] = first[1]
    else:
        res["mode"] = "row"
        res["k"] = res["row_k"]
        res["k_ok"] = res["row_ok"]
    return res
