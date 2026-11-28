"""Referee checks of general-peeling: own implementation of the statements, written from the fragment and the report.

Elements 0..m-1, sets are int bit masks.  UP[x] = up(x).  Only the instance data (m, UP, edges, u, v) and a walk P are used;
closures, MA/MB, atoms, A_P, B_P, thresholds are computed here, independently of checks/ and of the solver's code.

check_all(m, UP, edges, u, v, P, rng, mode) returns a Counter of statistics; a failed statement is recorded under a key that
starts with 'FAIL'.  mode selects which statements are checked; 'sens' adds deliberately wrong variants (sensitivity).
"""
from collections import Counter

INF = 10 ** 9


def bits(x):
    while x:
        b = x & -x
        yield b.bit_length() - 1
        x ^= b


class Frame:
    def __init__(self, m, UP, edges, u, v, P):
        self.m = m
        self.ALL = (1 << m) - 1
        self.UP = list(UP)
        self.DN = [0] * m
        for x in range(m):
            for y in bits(self.UP[x]):
                self.DN[y] |= 1 << x
        self.CL = [self.UP[x] & self.DN[x] for x in range(m)]
        self.SUP = [self.UP[x] & ~self.CL[x] for x in range(m)]   # strictly above x
        lo = [0] * m
        hi = [0] * m
        for a, b in edges:
            hi[a] |= 1 << b
            lo[b] |= 1 << a
        self.MB = [0] * m
        self.MA = [0] * m
        for x in range(m):
            for z in bits(lo[x]):
                self.MB[x] |= hi[z]
            for z in bits(hi[x]):
                self.MA[x] |= lo[z]
        self.edges = set(edges)
        self.u, self.v = u, v
        # walk
        self.P = list(P)
        q = len(P) - 1
        self.q = q
        assert {P[0], P[-1]} == {u, v}, "ends"
        first_low = P[0] == u
        self.low_pos = [i for i in range(q + 1) if (i % 2 == 0) == first_low]
        self.high_pos = [i for i in range(q + 1) if (i % 2 == 0) != first_low]
        self.pos = {}
        for i, x in enumerate(P):
            assert x not in self.pos, "repeated element"
            self.pos[x] = i
        self.lows = [P[i] for i in self.low_pos]
        self.highs = [P[i] for i in self.high_pos]
        self.lowmask = sum(1 << x for x in self.lows)
        self.highmask = sum(1 << x for x in self.highs)
        self.valid = self._valid()

    def leq(self, x, y):
        return bool(self.UP[x] >> y & 1)

    def lt(self, x, y):
        return bool(self.SUP[x] >> y & 1)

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

    def _valid(self):
        P = self.P
        lowset = set(self.low_pos)
        for i in range(self.q):
            a, b = (P[i], P[i + 1]) if i in lowset else (P[i + 1], P[i])
            if (a, b) not in self.edges:
                return False
        if P.index(self.u) not in lowset or P.index(self.v) in lowset:
            return False
        for h in self.highs:
            if self.UP[h] & self.lowmask:
                return False
        return True

    # atoms
    def FR(self, x, y):
        g = self.ALL & ~(self.MA[x] | self.MA[y] | self.UP[x] | self.UP[y])
        return self.dn(g)

    def ER(self, x, y):
        g = self.ALL & ~(self.MB[x] | self.MB[y] | self.DN[x] | self.DN[y])
        return self.ALL & ~self.up(g)

    def T(self, x):
        return self.ALL & ~self.SUP[x]

    def is_down(self, D):
        return self.dn(D) == D


def classes(F, elts):
    out = []
    seen = 0
    for x in elts:
        if seen >> x & 1:
            continue
        c = [y for y in elts if F.CL[x] >> y & 1]
        for y in c:
            seen |= 1 << y
        out.append(c)
    return out


def analyse_walk(F, rng, st, sens=False, triples=6, pairs=12, conj=False):
    """All checks on one frame (instance, walk)."""
    if not F.valid:
        st["walk not valid (skipped)"] += 1
        return
    pos = F.pos
    A = [h for h in F.highs if not any(F.lt(h2, h) for h2 in F.highs)]
    B = [b for b in F.lows if not any(F.lt(b, b2) for b2 in F.lows)]
    Am = sum(1 << a for a in A)
    Bm = sum(1 << b for b in B)
    # Pos[w]: positions of the highs (lows) tied with w
    PosA = {a: sorted(pos[h] for h in F.highs if F.CL[a] >> h & 1) for a in A}
    PosB = {b: sorted(pos[l] for l in F.lows if F.CL[b] >> l & 1) for b in B}
    # lem:pa-basic(b) sanity: tied highs of a in A_P lie in A_P
    for a in A:
        for h in F.highs:
            if F.leq(h, a) and not (F.CL[a] >> h & 1 and Am >> h & 1):
                st["FAIL basic(b)"] += 1
    clA = classes(F, A)
    clB = classes(F, B)
    single = {a for c in clA if len(c) == 1 for a in c}
    w = sum(1 for c in clA if len(c) >= 2)
    wB = sum(1 for c in clB if len(c) >= 2)
    st["max w_A"] = max(st["max w_A"], w)
    st["max min(w_A, w_B)"] = max(st["max min(w_A, w_B)"], min(w, wB))
    C = {a: [b for b in B if F.MA[a] >> b & 1] for a in A}
    Cp = {b: [a for a in A if F.MB[b] >> a & 1] for b in B}
    ell = {a: (min(pos[b] for b in C[a]) if C[a] else INF) for a in A}
    rr = {a: (max(pos[b] for b in C[a]) if C[a] else -INF) for a in A}

    def good(D):
        return F.is_down(D) and (Bm & ~D) == 0 and (D & Am) == 0

    # ---- Lemma A, general form (single c, contacts on both sides): r - l <= 4
    for a in single:
        ps = [pos[b] for b in C[a]]
        lft = [p for p in ps if p < pos[a]]
        rgt = [p for p in ps if p > pos[a]]
        if lft and rgt:
            st["lemA: single with contacts on both sides"] += 1
            if max(rgt) - min(lft) > 4:
                st["FAIL lemA general"] += 1
    if sens:
        # wrong variant: Lemma A for every element (ties allowed)
        for a in A:
            ps = [pos[b] for b in C[a]]
            if [p for p in ps if p < pos[a]] and [p for p in ps if p > pos[a]] and max(ps) - min(ps) > 4:
                st["SENS lemA without single violated"] += 1
                break

    # ---- Theorem D / prop:pa-one-side
    if len(clA) <= 3 or len(clB) <= 3:
        if len(clA) <= 3:
            D = F.ALL & ~F.up(sum(1 << c[0] for c in clA))
        else:
            D = F.dn(sum(1 << c[0] for c in clB))
        st["thmD branch small"] += 1
        if not good(D):
            st["FAIL thmD small"] += 1
        return
    assert len(A) >= 4

    def order_thr(key, rev):
        o = sorted(A, key=lambda a: (key[a], rng.random()), reverse=rev)
        val = key[o[3]]
        f4 = sorted(o[:4], key=lambda a: pos[a])
        return val, f4[0], f4[-1], o
    ls, al1, al2, ol = order_thr(ell, True)
    rs, ar1, ar2, orr = order_thr(rr, False)
    if abs(pos[al1] - pos[al2]) < 6 or abs(pos[ar1] - pos[ar2]) < 6:
        st["FAIL far pair of thresholds"] += 1
    FRl, FRr = F.FR(al1, al2), F.FR(ar1, ar2)
    # Stage 0 facts used by the fragment
    if (FRl | FRr) & Am:
        st["FAIL FR_l/FR_r meet A_P"] += 1
    for b in B:
        if pos[b] < ls and not FRl >> b & 1:
            st["FAIL FR_l misses a row left of l*"] += 1
        if pos[b] > rs and not FRr >> b & 1:
            st["FAIL FR_r misses a row right of r*"] += 1
    regular = {a for a in A if ell[a] <= ls and rr[a] >= rs}
    if len(A) - len(regular) > 6:
        st["FAIL more than 6 non-regular"] += 1
    for a in ol[3:]:
        if ell[a] > ls:
            st["FAIL order l"] += 1
    if ls >= INF or rs <= -INF or ls > rs:
        st["thmD branch FR_l|FR_r (inf or l*>r*)"] += 1
        if ls >= INF:
            D = FRl
        elif rs <= -INF:
            D = FRr
        else:
            D = FRl | FRr
        if not good(D):
            st["FAIL thmD FR branch"] += 1
        return
    st["thresholds finite, l*<=r*"] += 1
    Fst = FRl | FRr
    # every class outside Fst has all positions in [l*, r*]
    left = [b for b in B if not Fst >> b & 1]
    for b in left:
        if not all(ls <= p <= rs for p in PosB[b]):
            st["FAIL class outside FR_l|FR_r with position outside [l*,r*]"] += 1
    M = [t for t in B if all(ls < p < rs for p in PosB[t])]
    farpairs = [(t, t2) for i, t in enumerate(M) for t2 in M[i + 1:] if abs(pos[t] - pos[t2]) >= 6]
    # ---- Lemma A as used (regular single, r*-l* > 4)
    if rs - ls > 4:
        for c in regular & single:
            if ell[c] < pos[c] < rr[c]:
                st["FAIL lemA regular single inside (l(c), r(c))"] += 1
            st["lemA regular single checked"] += 1
    # ---- Lemma B (lem:pa-middle)
    if rs - ls >= 8:
        st["lemB frames (r*-l*>=8)"] += 1
        for t in M:
            RS = sorted((a for a in Cp[t] if a in regular and a in single), key=lambda a: pos[a])
            for c in RS[1:-1]:
                st["lemB middle element checked"] += 1
                if not F.lt(t, c):
                    st["FAIL lemB"] += 1
            K = [a for a in RS if not F.lt(t, a)]
            st["max K"] = max(st["max K"], len(K))
            if sens:
                Rall = sorted((a for a in Cp[t] if a in regular), key=lambda a: pos[a])
                if any(not F.lt(t, c) for c in Rall[1:-1]):
                    st["SENS lemB without single violated"] += 1
                if len(RS) >= 2 and not F.lt(t, RS[0]):
                    st["SENS lemB for the first element violated"] += 1
    # ---- Theorem D, branch (ii)
    if not farpairs:
        st["thmD branch (ii) row"] += 1
        mpos = sorted(pos[t] for t in M)
        if mpos and mpos[-1] - mpos[0] > 4:
            st["FAIL M spread"] += 1
        Mcls = classes(F, M)
        if len(Mcls) > 3:
            st["FAIL M meets >3 classes"] += 1
        lcls = classes(F, left)
        extra = [c for c in lcls if not all(ls < p < rs for p in PosB[c[0]])]
        if len(extra) > 2:
            st["FAIL more than 2 boundary classes"] += 1
        if len(lcls) > 5:
            st["FAIL |Y| > 5"] += 1
        D = Fst | F.dn(sum(1 << c[0] for c in lcls))
        if not good(D):
            st["FAIL thmD (ii)"] += 1
        st["max k (ii)"] = max(st["max k (ii)"], len({al1, al2, ar1, ar2}) + len(lcls))
        return
    # ---- Theorem D, branch (iii), several far pairs
    st["thmD branch (iii) column"] += 1
    if rs - ls < 8:
        st["FAIL far middle pair but r*-l*<8"] += 1
    sel = list(farpairs)
    rng.shuffle(sel)
    sel = sel[:pairs]
    for (t, t2) in sel:
        Dp = F.ER(t, t2) & F.T(t) & F.T(t2)
        if (Bm & ~Dp) or not F.is_down(Dp):
            st["FAIL D' does not contain B_P"] += 1
        inside = [a for a in A if Dp >> a & 1]
        Ks = set()
        for s in (t, t2):
            Ks |= {a for a in Cp[s] if not F.lt(s, a)}
        for a in inside:
            if a not in Ks:
                st["FAIL A_P element of D' outside K(t)|K(t')"] += 1
        icl = classes(F, inside)
        for c in icl:
            if len(c) == 1 and c[0] in regular:
                if c[0] not in Ks:
                    st["FAIL single regular class not in K"] += 1
        nsr = sum(1 for c in icl if len(c) == 1 and c[0] in regular)
        if nsr > 4:
            st["FAIL more than 4 single regular classes in D'"] += 1
        X = [c[0] for c in icl]
        if len(X) > 10 + w:
            st["FAIL |X| > 10 + w"] += 1
        st["max |X| - w"] = max(st["max |X| - w"], len(X) - w)
        st["max |X|"] = max(st["max |X|"], len(X))
        st["max w in branch (iii)"] = max(st["max w in branch (iii)"], w)
        D = Dp & ~F.up(sum(1 << x for x in X))
        if not good(D):
            st["FAIL thmD (iii)"] += 1
        st["pairs checked (iii)"] += 1
        if sens and len(X) > 6 + w:
            st["SENS |X| > 6 + w"] += 1
    # ---- Conjecture F (tested, not a claim under review): best of column, row and extended row mode in this frame
    if conj:
        best = INF
        for (t, t2) in farpairs:
            Dp = F.ER(t, t2) & F.T(t) & F.T(t2)
            best = min(best, 2 + len(classes(F, [a for a in A if Dp >> a & 1])))
        lcls = classes(F, left)
        thr = {al1, al2, ar1, ar2}
        best = min(best, len(thr) + len(lcls))
        As = sorted(A, key=lambda a: pos[a])
        fp = [(a, a2) for i, a in enumerate(As) for a2 in As[i + 1:] if pos[a2] - pos[a] >= 6]
        for (a, a2) in fp:
            G = Fst | F.FR(a, a2) | (F.DN[a] & ~F.CL[a]) | (F.DN[a2] & ~F.CL[a2])
            if G & Am:
                st["FAIL extended row mode meets A_P"] += 1
            rest = classes(F, [b for b in B if not G >> b & 1])
            best = min(best, len(thr | {a, a2}) + len(rest))
        st["conjF frames"] += 1
        st["conjF max best of three modes"] = max(st["conjF max best of three modes"], best)
        if best > 12:
            st["conjF frames with best > 12"] += 1
    # ---- Facts 2.1, 2.2: triples of pairwise far middle rows
    trip = []
    Ms = sorted(M, key=lambda t: pos[t])
    for i in range(len(Ms)):
        for j in range(i + 1, len(Ms)):
            if pos[Ms[j]] - pos[Ms[i]] < 6:
                continue
            for k in range(j + 1, len(Ms)):
                if pos[Ms[k]] - pos[Ms[j]] >= 6:
                    trip.append((Ms[i], Ms[j], Ms[k]))
    rng.shuffle(trip)
    if trip:
        # also the three rightmost pairwise far rows
        rt = [Ms[-1]]
        for t in reversed(Ms):
            if pos[rt[-1]] - pos[t] >= 6:
                rt.append(t)
            if len(rt) == 3:
                break
        sel3 = trip[:triples] + ([tuple(rt)] if len(rt) == 3 else [])
    else:
        sel3 = []
    for T3 in sel3:
        st["fact21 triples"] += 1
        D3 = F.ALL
        for x, y in ((0, 1), (0, 2), (1, 2)):
            D3 &= F.ER(T3[x], T3[y])
        for t in T3:
            D3 &= F.T(t)
        unc = [a for a in A if D3 >> a & 1]
        for a in unc:
            n = sum(1 for t in T3 if F.MB[t] >> a & 1)
            if n < 2:
                st["FAIL fact21 uncovered in fewer than two C'(t_i)"] += 1
        for i, a in enumerate(unc):
            for a2 in unc[i + 1:]:
                if not any((F.MB[t] >> a & 1) and (F.MB[t] >> a2 & 1) for t in T3):
                    st["FAIL fact21 no common row"] += 1
        up_ = [pos[a] for a in unc]
        if up_ and min(up_) < ls and max(up_) > rs:
            st["FAIL fact21 positions on both sides"] += 1
        if not unc:
            continue
        st["fact21 triples with uncovered"] += 1
        # orientation: no uncovered position > r* (frame 0) or none < l* (frame 1, mirrored)
        for frame in (0, 1):
            if frame == 0 and max(up_) > rs:
                continue
            if frame == 1 and min(up_) < ls:
                continue
            ucl = classes(F, unc)
            for cl in ucl:
                Pk = PosA[cl[0]]
                for c in cl:
                    if c not in regular:
                        continue
                    if frame == 0:
                        l_, r_ = ell[c], rr[c]
                        pk = Pk
                        lsx = ls
                        posx = pos
                    else:
                        # mirror p -> q - p
                        l_, r_ = F.q - rr[c], F.q - ell[c]
                        pk = sorted(F.q - p for p in Pk)
                        lsx = F.q - rs
                        posx = {x: F.q - p for x, p in pos.items()}
                    below = [p for p in pk if p < l_]
                    if not below or any(p >= r_ for p in pk):
                        st["FAIL fact21 orientation"] += 1
                        continue
                    st["fact22 classes checked"] += 1
                    gm = max(below)
                    above = [p for p in pk if p > l_]
                    gp = min(above) if above else INF
                    hiend = min(gp, lsx)
                    for t in T3:
                        cand = [posx[a] for a in Cp[t]]
                        e1 = [p for p in cand if p < pk[0]]
                        e2 = [p for p in cand if gm < p < hiend]
                        if e1 and e2:
                            st["FAIL fact22"] += 1
                        if sens:
                            # wrong variant: drop the upper end min(g+, l*)
                            if e1 and [p for p in cand if gm < p]:
                                st["SENS fact22 without upper end"] += 1
    return


def check_all(m, UP, edges, u, v, P, rng, st, sens=False, conj=False):
    F = Frame(m, UP, edges, u, v, P)
    analyse_walk(F, rng, st, sens, conj=conj)
    return F.valid
