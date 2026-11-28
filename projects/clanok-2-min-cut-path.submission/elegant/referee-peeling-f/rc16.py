"""Referee's own implementation of the proof of Theorem C16 (fragment frag-c16-proof.tex), every step asserted.

Independent of pf_core.py: own neighbourhoods MB/MA, own atoms, own validity check of P.  Uses only the instance data
(UP masks, edges, u, v) of checks/zz_core.Inst and its exact solver shortest_walk (to confirm that P is shortest).

run(I, P, rng, mut) returns a dict with the branch, the formula size and counters; a failed claim raises Fail.
Mutants (mut) weaken the construction to show that the checks can fail:
  'noSig'   E_0 without the element at sigma*            'noRstar'  H_0 without the element at r*
  'noRev'   no reversal of P                              'kap3'     Shape B with three classes kappa only
  'noUpK'   Shape B without "minus up A_kappa"            'r2'       E_0 with only the first two by r
"""
import os
import sys

CHECKS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "checks")
sys.path.insert(0, CHECKS)
from zz_core import Inst  # noqa: E402

INF = float("inf")


class Fail(Exception):
    pass


def ok(c, msg):
    if not c:
        raise Fail(msg)


def bits(x):
    while x:
        b = x & -x
        yield b.bit_length() - 1
        x ^= b


class Frame:
    """Instance data and own derived sets."""

    def __init__(self, I):
        m = self.m = I.m
        self.ALL = (1 << m) - 1
        self.UP = list(I.UP)
        self.DN = [0] * m
        for x in range(m):
            for y in bits(self.UP[x]):
                self.DN[y] |= 1 << x
        self.CL = [self.UP[x] & self.DN[x] for x in range(m)]
        self.u, self.v = I.u, I.v
        self.E = set(I.edges)
        lo = [0] * m  # lo[x] = lower neighbours of x
        hi = [0] * m  # hi[z] = upper neighbours of z
        for a, b in self.E:
            hi[a] |= 1 << b
            lo[b] |= 1 << a
        self.MB = [0] * m
        self.MA = [0] * m
        for x in range(m):
            for z in bits(lo[x]):
                self.MB[x] |= hi[z]
            for z in bits(hi[x]):
                self.MA[x] |= lo[z]

    def leq(self, x, y):
        return bool(self.UP[x] >> y & 1)

    def up(self, S):
        r = 0
        for x in bits(S):
            r |= self.UP[x]
        return r

    def dn(self, S):
        r = 0
        for x in bits(S):
            r |= self.DN[x]
        return r

    def FR(self, x, y):
        return self.dn(self.ALL & ~(self.MA[x] | self.MA[y] | self.UP[x] | self.UP[y]))

    def ER(self, x, y):
        return self.ALL & ~self.up(self.ALL & ~(self.MB[x] | self.MB[y] | self.DN[x] | self.DN[y]))

    def SD(self, x):
        return self.DN[x] & ~self.CL[x]


def check_walk(F, P):
    """P is a valid walk (def:zz-valid) with distinct elements; returns (lows mask, highs mask)."""
    q = len(P) - 1
    ok(q % 2 == 1 and P[0] == F.u and P[-1] == F.v, "walk ends")
    ok(len(set(P)) == len(P), "distinct elements")
    L = H = 0
    for i, x in enumerate(P):
        if i % 2 == 0:
            L |= 1 << x
        else:
            H |= 1 << x
    for i in range(q):
        lo, hi = (P[i], P[i + 1]) if i % 2 == 0 else (P[i + 1], P[i])
        ok((lo, hi) in F.E, "edge of R")
    ok(F.up(H) & F.dn(L) == 0, "no high <= low")
    return L, H


def run(I, P, rng, mut=(), need_shortest=True, stats=None, flip=False):
    F = Frame(I)
    q = len(P) - 1
    LOWS, HIGHS = check_walk(F, P)
    if need_shortest:
        ok(I.shortest_walk(bound=q) is None, "P shortest")
    LP, UP_ = F.dn(LOWS), F.up(HIGHS)
    ok(LP & UP_ == 0, "L_P, U_P disjoint")
    st = stats if stats is not None else {}

    def inc(k, n=1):
        st[k] = st.get(k, 0) + n

    def final(D, kind, xs, S, branch):
        ok(F.dn(D) == D, "value is a down-set")
        ok(D & LP == LP, "L_P subset D [%s]" % branch)
        ok(D & UP_ == 0, "D misses U_P [%s]" % branch)
        ns = bin(S).count("1")
        ok(ns <= 8, "|S| <= 8 [%s]" % branch)
        ok(len(xs) <= (6 if kind == "F" else 8), "roles")
        k = len(xs) + ns
        inc("branch " + branch)
        inc("k=%02d" % k)
        return {"branch": branch, "k": k}

    # minimal highs, maximal lows
    A = [x for x in bits(HIGHS) if not any(F.leq(e, x) and not F.leq(x, e) for e in bits(HIGHS))]
    B = [x for x in bits(LOWS) if not any(F.leq(x, f) and not F.leq(f, x) for f in bits(LOWS))]
    Am = sum(1 << a for a in A)
    Bm = sum(1 << b for b in B)
    ok(F.up(Am) == UP_ and F.dn(Bm) == LP, "lem:pa-basic(a)")
    if len(A) <= 3:
        return final(F.ALL & ~F.up(Am), "E", [], Am, "|A_P|<=3")
    if len(B) <= 3:
        return final(F.dn(Bm), "F", [], Bm, "|B_P|<=3")
    if flip:
        inc("flip")

    def frame(pos):
        C = {a: [b for b in B if F.MA[a] >> b & 1] for a in A}
        Cp = {b: [a for a in A if F.MB[b] >> a & 1] for b in B}
        ell = {a: min((pos[b] for b in C[a]), default=INF) for a in A}
        r = {a: max((pos[b] for b in C[a]), default=-INF) for a in A}
        sig = {b: min((pos[a] for a in Cp[b]), default=INF) for b in B}
        tau = {b: max((pos[a] for a in Cp[b]), default=-INF) for b in B}
        oL = sorted(A, key=lambda a: (-ell[a], rng.random()))
        oR = sorted(A, key=lambda a: (r[a], rng.random()))
        oS = sorted(B, key=lambda b: (-sig[b], rng.random()))
        oT = sorted(B, key=lambda b: (tau[b], rng.random()))
        return dict(C=C, Cp=Cp, ell=ell, r=r, sig=sig, tau=tau, oL=oL, oR=oR, oS=oS, oT=oT,
                    ls=ell[oL[3]], rs=r[oR[3]], ss=sig[oS[3]], ts=tau[oT[3]])

    pos = {x: (q - i if flip else i) for i, x in enumerate(P)}
    Z = frame(pos)
    # infinite thresholds
    for key, order, atom in (("ls", "oL", "FR"), ("rs", "oR", "FR"), ("ss", "oS", "ER"), ("ts", "oT", "ER")):
        if Z[key] in (INF, -INF):
            f4 = Z[order][:4]
            x1 = min(f4, key=lambda x: pos[x])
            x2 = max(f4, key=lambda x: pos[x])
            if atom == "FR":
                return final(F.FR(x1, x2), "F", [x1, x2], 0, "infinite " + key)
            return final(F.ER(x1, x2), "E", [x1, x2], 0, "infinite " + key)
    ok(Z["ss"] != Z["ls"] and Z["ts"] != Z["rs"], "parity of thresholds")
    if "noRev" not in mut and Z["ls"] < Z["ss"] and Z["rs"] < Z["ts"]:
        old = (Z["ls"], Z["rs"], Z["ss"], Z["ts"])
        pos = {x: q - i for x, i in pos.items()}
        Z = frame(pos)
        ok((Z["ls"], Z["rs"], Z["ss"], Z["ts"]) == (q - old[1], q - old[0], q - old[3], q - old[2]), "reversal map")
        inc("reversed")
    if "noRev" not in mut:
        ok(Z["ss"] < Z["ls"] or Z["ts"] < Z["rs"], "assumption after reversal")
    C, Cp, ell, r, sig, tau = Z["C"], Z["Cp"], Z["ell"], Z["r"], Z["sig"], Z["tau"]
    ls, rs, ss, ts = Z["ls"], Z["rs"], Z["ss"], Z["ts"]
    at = {i: x for x, i in pos.items()}

    def pair(order):
        f4 = order[:4]
        x1 = min(f4, key=lambda x: pos[x])
        x2 = max(f4, key=lambda x: pos[x])
        ok(pos[x2] - pos[x1] >= 6, "far pair of thresholds")
        return x1, x2

    aL, aR, bS, bT = pair(Z["oL"]), pair(Z["oR"]), pair(Z["oS"]), pair(Z["oT"])
    FRl, FRr, ERs, ERt = F.FR(*aL), F.FR(*aR), F.ER(*bS), F.ER(*bT)
    for X in (FRl, FRr):
        ok(X & UP_ == 0, "FR misses U_P")
    for X in (ERs, ERt):
        ok(X & LP == LP, "ER contains L_P")
    ok(all(FRl >> b & 1 for b in B if pos[b] < ls), "FR_l contains b with pos < l*")
    ok(all(FRr >> b & 1 for b in B if pos[b] > rs), "FR_r contains b with pos > r*")
    ok(all(not ERs >> a & 1 for a in A if pos[a] < ss), "ER_s misses a with pos < s*")
    ok(all(not ERt >> a & 1 for a in A if pos[a] > ts), "ER_t misses a with pos > t*")
    # E_0, H_0
    nr = 2 if "r2" in mut else 3
    E0 = sum(1 << a for a in Z["oR"][:nr])
    ok(ss in at and at[ss] in A, "element of A_P at sigma*")
    if "noSig" not in mut:
        E0 |= 1 << at[ss]
    H0 = sum(1 << b for b in Z["oS"][:3])
    ok(rs in at and at[rs] in B, "element of B_P at r*")
    if "noRstar" not in mut:
        H0 |= 1 << at[rs]
    Fs = FRl | FRr | F.dn(H0)
    Es = ERs & ERt & ~F.up(E0)
    ok(Fs & UP_ == 0 and Es & LP == LP, "F*, E*")
    R0 = [a for a in A if Es >> a & 1]
    C0 = [b for b in B if not Fs >> b & 1]
    R0m = sum(1 << a for a in R0)
    C0m = sum(1 << b for b in C0)

    def classes(lst, mask, kind):
        out, seen = [], 0
        for x in lst:
            if seen >> x & 1:
                continue
            cl = F.CL[x] & kind
            ok(cl & ~mask == 0, "class closed")
            seen |= cl
            out.append(cl)
        return out

    clR = classes(R0, R0m, HIGHS)
    clC = classes(C0, C0m, LOWS)

    def P_(cl):
        return sorted(pos[x] for x in bits(cl))

    def rep(cl):
        return 1 << rng.choice(list(bits(cl)))

    # both small-class formulas are checked when they apply
    res = None
    if len(clC) <= 4:
        Hp = sum(rep(c) for c in clC)
        res = final(Fs | F.dn(Hp), "F", list(aL) + list(aR), H0 | Hp, "C0<=4 classes")
    if len(clR) <= 4:
        Ap = sum(rep(c) for c in clR)
        res = final(Es & ~F.up(Ap), "E", list(bS) + list(bT), E0 | Ap, "R0<=4 classes")
    if res is not None:
        return res
    # ranges
    for a in R0:
        ok(all(ss + 2 <= p <= ts for p in P_(F.CL[a] & HIGHS)), "range of R_0")
        ok(r[a] >= rs, "r(a) >= r*")
    for h in C0:
        ok(all(ls <= p <= rs - 2 for p in P_(F.CL[h] & LOWS)), "range of C_0")
        ok(sig[h] <= ss, "sigma(h) <= sigma*")
    ok(ts - ss >= 10 and rs - ls >= 10, "spans >= 10")
    # crossing
    excC = 0
    for cl in clC:
        hs = [h for h in bits(cl) if tau[h] >= ts]
        if not hs:
            excC += 1
            ok(all(h in Z["oT"][:3] for h in bits(cl)), "exceptional class of C_0 in first three by tau")
            continue
        for h in hs:
            out = [p for p in P_(cl) if not (sig[h] < p < tau[h])]
            ok(out, "lem:pa-one(a) position of C_0 class")
            ok(all(not (ss <= p <= ts) for p in out), "outside [s*, t*]")
    excR = 0
    for cl in clR:
        as_ = [a for a in bits(cl) if ell[a] <= ls]
        if not as_:
            excR += 1
            ok(all(a in Z["oL"][:3] for a in bits(cl)), "exceptional class of R_0 in first three by l")
            continue
        for a in as_:
            out = [p for p in P_(cl) if not (ell[a] < p < r[a])]
            ok(out, "lem:pa-one(b) position of R_0 class")
            ok(all(not (ls <= p <= rs) for p in out), "outside [l*, r*]")
    ok(excC <= 3 and excR <= 3, "at most three exceptional classes")
    inc("excC=%d" % excC)
    inc("excR=%d" % excR)
    ok(ss < ls and ts < rs, "crossing case sigma* < l*, tau* < r*")
    for cl in clC:
        if any(tau[h] >= ts for h in bits(cl)):
            ok(any(p > ts for p in P_(cl)), "C_0 class with tau-element has a position > tau*")
    # (star), all instances of the statement
    nstar = 0
    for a in R0:
        Za = F.CL[a] & HIGHS
        for h in C0:
            if F.leq(h, a):
                inc("star pairs h<=a")
                continue
            inc("star pairs h not<=a")
            Zs = set(P_(Za)) | set(P_(F.CL[h] & LOWS))
            alphas = [pos[x] for x in R0 if F.MB[h] >> x & 1]
            betas = [pos[x] for x in C0 if F.MA[a] >> x & 1]
            inc("star quads any", len(alphas) * len(betas))
            if alphas:
                inc("star pairs with alpha")
            if betas:
                inc("star pairs with beta")
            for al in alphas:
                for be in betas:
                    lo_, hi_ = min(al, be), max(al, be)
                    hit = any(lo_ <= z <= hi_ for z in Zs)
                    if min(al, be) > ss + 8:
                        ok(hit, "(star) restricted")
                        nstar += 1
                    elif not hit:
                        inc("star conclusion fails with min(alpha,beta) - sigma* = %d" % (min(al, be) - ss))
    inc("star checks", nstar)
    # one more far pair
    clR.sort(key=lambda c: max(P_(c)))
    kap = clR[3:4] if False else clR[:3] if "kap3" in mut else clR[:4]
    ps = max(P_(kap[-1]))
    ok(len(set(max(P_(c)) for c in clR)) == len(clR), "distinct last positions")
    ok(ss + 8 <= ps <= ts or "kap3" in mut or "noSig" in mut, "sigma* + 8 <= p* <= tau*")
    if "noSig" in mut:
        ok(ss + 8 <= ps, "p* >= sigma* + 8")
    for c in kap:
        ok(all(p <= ps for p in P_(c)), "kappa no tail")
    for c in clR:
        if c not in kap:
            ok(max(P_(c)) > ps, "other class last position in tail")
    notail = [c for c in clC if not any(p > ps for p in P_(c))]
    ok(len(notail) <= 3, "all but three classes of C_0 have a tail position")
    inc("C0 classes without tail=%d" % len(notail))
    a1 = at[max(P_(kap[0]))]
    a2 = at[max(P_(kap[-1]))]
    ok(abs(pos[a1] - pos[a2]) >= 6, "a1, a2 far")
    F1 = Fs | F.FR(a1, a2) | F.SD(a1) | F.SD(a2)
    ok(F1 & UP_ == 0, "F^1 misses U_P")
    C1 = []
    for cl in clC:
        if cl & F1 == cl:
            continue
        ok(cl & F1 == 0, "class of C_1 outside F^1")
        for h in bits(cl):
            ok((F.MA[a1] | F.MA[a2]) >> h & 1, "h in C(a1) cup C(a2)")
            ok(not F.leq(h, a1) and not F.leq(h, a2), "eq:pa-not-below")
        C1.append(cl)
    Akap = sum(rep(c) for c in kap)
    if len(C1) <= 4:
        H1 = sum(rep(c) for c in C1)
        D = F1 | F.dn(H1)
        return final(D, "F", list(aL) + list(aR) + [a1, a2], H0 | H1, "Shape A")
    five = rng.sample(C1, 5)
    hs = sorted((rng.choice(list(bits(c))) for c in five), key=lambda x: pos[x])
    h1, h3, h0, h2, h4 = hs
    ok(pos[h2] - pos[h1] >= 6 and pos[h4] - pos[h3] >= 6, "two far pairs in Shape B")
    D = Es & F.ER(h1, h2) & F.ER(h3, h4)
    if "noUpK" not in mut:
        D &= ~F.up(Akap)
    inc("Lambda nonempty lows" if len(C1) - len([c for c in C1 if c in notail]) >= 1 else "Lambda no lows")
    return final(D, "E", list(bS) + list(bT) + [h1, h2, h3, h4], E0 | Akap, "Shape B")
