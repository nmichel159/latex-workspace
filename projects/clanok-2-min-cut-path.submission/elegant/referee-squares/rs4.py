"""Referee's tests of the proposed Section 4 (sec4-v2.tex) against brute force and against the article's notions.

Usage: python rs4.py SEED COUNT [--exhaustive N]
Checks per instance (G, u, v) with c(u, v) = 2, for several flows H of value two and several admissible
numberings of the layers:
  T1 lem:residual over all sets A          T2 lem:layers (i), (ii)
  T3 def:squares = article squares (pieces of G - F), independence of H and numbering
  T4 entries/exits lie in the square; one-pass rule of the running-time proof
  T5 lem:criterion over all u-v paths      T6 thm:characterization vs brute-force cp
  T7 lem:terminals                         T8 cor:two-edges (graphs of DC)
  T9 Algorithm 1 as written (own implementation) vs brute force
Mutants (sensitivity): each must be caught at least once.
"""
import random
import sys
from collections import Counter
from itertools import product

sys.path.insert(0, __import__('os').path.dirname(__file__))
from rs_core import (G, simple_paths, path_edge_ids, cp_via_ssp, brute_cp_small, is_cutpath, ff_flow,
                     H_from_f, check_balance, residual_arcs, random_cycle_push, sccs, numberings,
                     tarjan_order, in_dc, bits, random_simple_path)

ST = Counter()
FAIL = []


def fail(tag, info):
    ST['FAIL ' + tag] += 1
    if len(FAIL) < 30:
        FAIL.append((tag, info))


def min_sides(g, u, v):
    if g.n <= 12:
        ds = g.dsize_all()
        return [A for A in range(1 << g.n) if (A >> u) & 1 and not (A >> v) & 1 and ds[A] == 2]
    out = set()
    m = len(g.E)
    for e in range(m):
        for f in range(e + 1, m):
            if not g.conn(u, v, removed=(e, f)):
                out.add(g.comp_mask(u, removed=(e, f)))
    for A in out:
        if len(g.delta(A)) != 2:
            fail('min-side-pair', (g.E, u, v))
    return sorted(out)


def closed(out, A, n):
    for x in range(n):
        if (A >> x) & 1:
            for y in out[x]:
                if not (A >> y) & 1:
                    return False
    return True


def article_squares(g, u, v, ms):
    """squares of the current article: pieces of G - F, F = union of minimum cuts, tails from the cuts"""
    F = set()
    tail = {}
    for A in ms:
        for i in g.delta(A):
            F.add(i)
            a, b = g.E[i]
            t = a if (A >> a) & 1 else b
            if i in tail and tail[i] != t:
                fail('article-tail', (g.n, g.E, u, v))
            tail[i] = t
    pieces = []
    seen = 0
    for x in range(g.n):
        if (seen >> x) & 1:
            continue
        m = g.comp_mask(x, removed=F)
        seen |= m
        pieces.append(m)
    sq = set()
    for P in pieces:
        if (P >> u) & 1 or (P >> v) & 1:
            sq.add(P)
            continue
        ent = 0
        for i in F:
            a, b = g.E[i]
            h = b if tail[i] == a else a
            if (P >> h) & 1:
                ent += 1
        if ent == 2:
            sq.add(P)
    return set(pieces), sq


class Layers:
    def __init__(self, g, u, v, H, X):
        self.g, self.u, self.v, self.H, self.X = g, u, v, H, X
        self.t = len(X) - 1
        self.lay = [None] * g.n
        for j, m in enumerate(X):
            for x in bits(m):
                self.lay[x] = j
        self.A = []
        acc = 0
        for m in X:
            acc |= m
            self.A.append(acc)

    def Am(self, j):
        if j < 0:
            return 0
        return self.A[j]

    def dA(self, j):
        if j < 0 or j >= self.t:
            return []
        return self.g.delta(self.A[j])

    def is_square(self, j, mutant=None):
        if mutant == 'all-layers':
            return True
        return not (set(self.dA(j - 1)) & set(self.dA(j)))

    def squares(self, mutant=None):
        return [j for j in range(self.t + 1) if self.is_square(j, mutant)]

    def entries(self, j):
        if j == 0:
            return [(self.u, self.u)]
        hs = [self.H[i][1] for i in self.dA(j - 1)]
        return list({(hs[0], hs[1]), (hs[1], hs[0])})

    def exits(self, j):
        if j == self.t:
            return [(self.v, self.v)]
        ts = [self.H[i][0] for i in self.dA(j)]
        return list({(ts[0], ts[1]), (ts[1], ts[0])})


def criterion_rhs(L, R, mutant=None):
    g, u, v = L.g, L.u, L.v
    Rset = set(path_edge_ids(g, R))
    r, s = {}, {}
    for j in range(L.t):
        cut = L.dA(j)
        on = [i for i in cut if i in Rset]
        if len(on) != 1:
            fail('R-meets-cut-once', (g.E, u, v, R))
            return None
        r[j] = on[0]
        s[j] = [i for i in cut if i not in Rset][0]
    res = False
    for j in L.squares(mutant):
        if mutant == 'no-ends' and j in (0, L.t):
            continue
        al = u if j == 0 else L.H[s[j - 1]][1]
        be = v if j == L.t else L.H[s[j]][0]
        X = L.X[j]
        if mutant != 'all-layers':
            # trace: vertices of R in X_j consecutive, from head of r_{j-1} to tail of r_j
            pos = [k for k, x in enumerate(R) if (X >> x) & 1]
            if not pos or pos != list(range(pos[0], pos[-1] + 1)):
                fail('trace-consecutive', (g.E, u, v, R, j))
            else:
                x0 = u if j == 0 else L.H[r[j - 1]][1]
                y0 = v if j == L.t else L.H[r[j]][0]
                if R[pos[0]] != x0 or R[pos[-1]] != y0:
                    fail('trace-ends', (g.E, u, v, R, j))
                if (x0, al) not in L.entries(j) or (y0, be) not in L.exits(j):
                    fail('trace-entry-exit', (g.E, u, v, R, j))
        if not ((X >> al) & 1 and (X >> be) & 1):
            if mutant is None:
                fail('alpha-beta-in-square', (g.E, u, v, R, j))
            elif mutant == 'all-layers':
                res = True  # a vertex outside G[X] is in no component of G[X] - R together with the other
            continue
        if not g.conn(al, be, removed=Rset, allowed=X):
            res = True
    return res


def char_rhs(L, mutant=None):
    """thm:characterization right-hand side; returns (bool, list of all (j, x, y, p) with (i))"""
    g, u, v = L.g, L.u, L.v
    D = g.dist(u, v)
    found = False
    cond_i = []
    for j in L.squares():
        X = L.X[j]
        for (x, al) in L.entries(j):
            for (y, be) in L.exits(j):
                ell = D - g.dist(u, x) - g.dist(y, v)
                if ell < 0:
                    continue
                for p in simple_paths(g, x, y, allowed=X, maxlen=ell):
                    if len(p) - 1 != ell:
                        continue
                    cond_i.append((j, x, y, p))
                    pe = path_edge_ids(g, p)
                    if mutant == 'no-ii' or not g.conn(al, be, removed=pe, allowed=X):
                        found = True
    return found, cond_i


def algorithm(g, u, v, H, X, mutant=None):
    """Algorithm 1 of sec4-v2.tex with the one-pass computation of squares, entries and exits."""
    t = len(X) - 1
    lay = [None] * g.n
    for j, m in enumerate(X):
        for x in bits(m):
            lay[x] = j
    du = g.bfs(u)
    dv = g.bfs(v)
    D = du[0][v]
    ent = [[] for _ in range(t + 1)]
    ext = [[] for _ in range(t + 1)]
    for i, (a, b) in enumerate(g.E):
        la, lb = lay[a], lay[b]
        if la == lb:
            continue
        lo, hi = (a, b) if la < lb else (b, a)
        if H.get(i) != (lo, hi):
            ST['FAIL one-pass-tail'] += 1
        ent[lay[hi]].append(hi)
        ext[lay[lo]].append(lo)
    sq = [j for j in range(t + 1) if j in (0, t) or len(ent[j]) == 2]
    recorded = None
    for j in sq:
        S = X[j]
        E1 = [(u, u)] if j == 0 else list({(ent[j][0], ent[j][1]), (ent[j][1], ent[j][0])})
        if j < t and len(ext[j]) != 2:
            ST['FAIL one-pass-exits'] += 1
            return None
        X1 = [(v, v)] if j == t else list({(ext[j][0], ext[j][1]), (ext[j][1], ext[j][0])})
        for (x, al) in E1:
            for (y, be) in X1:
                if x == y or al == be:
                    continue
                ell = D - du[0][x] - dv[0][y]
                if ell >= 3:
                    recorded = (x, y)
                P = []
                if ell == 1 and g.edge(x, y) is not None:
                    P = [[x, y]]
                elif ell == 2:
                    d1, par = g.bfs(al, allowed=S)
                    q = [be]
                    while par[q[-1]] is not None:
                        q.append(par[q[-1]])
                    qe = set(path_edge_ids(g, q))
                    for w in bits(S):
                        e1, e2 = g.edge(x, w), g.edge(w, y)
                        if w in (x, y) or e1 is None or e2 is None:
                            continue
                        if e1 in qe or (mutant != 'xw-only' and e2 in qe):
                            P.append([x, w, y])
                for p in P:
                    if not g.conn(al, be, removed=path_edge_ids(g, p), allowed=S):
                        Rx = [x]
                        while du[1][Rx[-1]] is not None:
                            Rx.append(du[1][Rx[-1]])
                        Rx.reverse()
                        Ry = [y]
                        while dv[1][Ry[-1]] is not None:
                            Ry.append(dv[1][Ry[-1]])
                        Rp = Rx[:-1] + p + Ry[1:]
                        return ('found', D, set(path_edge_ids(g, Rp)), Rp)
    R = [v]
    while du[1][R[-1]] is not None:
        R.append(du[1][R[-1]])
    C = set(g.delta(X[0]))
    out = set(path_edge_ids(g, R)) | C
    if recorded:
        return ('pair', recorded, out, None)
    return ('none', D + 1, out, None)


def flows_for(g, u, v, rng, exhaustive):
    val, f = ff_flow(g, u, v, 3, rng)
    if val != 2:
        return None
    Hs = [H_from_f(g, f)]
    if exhaustive and len(g.E) <= 8:
        for orient in product((0, 1, 2), repeat=len(g.E)):
            H = {}
            for i, o in enumerate(orient):
                if o == 1:
                    H[i] = g.E[i]
                elif o == 2:
                    H[i] = (g.E[i][1], g.E[i][0])
            if check_balance(g, H, u, v):
                Hs.append(H)
        ST['exhaustive-flows'] += len(Hs) - 1
    else:
        H = Hs[0]
        for _ in range(3):
            H = random_cycle_push(g, H, rng)
            if not check_balance(g, H, u, v):
                fail('cycle-push-balance', g.E)
            Hs.append(H)
    return Hs


def check(g, u, v, rng, exhaustive=False, deep=True):
    Hs = flows_for(g, u, v, rng, exhaustive)
    if Hs is None:
        fail('ff-value', (g.E, u, v))
        return
    ST['instances'] += 1
    ms = min_sides(g, u, v)
    msset = set(ms)
    pieces, art_sq = article_squares(g, u, v, ms)
    sqsets = None
    Lfirst = None
    if g.n <= 12:
        allA = [A for A in range(1 << g.n) if (A >> u) & 1 and not (A >> v) & 1]
    else:
        allA = None
    for hi, H in enumerate(Hs):
        out = residual_arcs(g, H)
        # T1 lem:residual (all sets for n <= 12; else the minimum sides and random closures)
        if allA is None:
            from rs_core import reach
            cand = set(ms)
            for _ in range(60):
                S = (1 << u) | (1 << rng.randrange(g.n))
                cl = 0
                for x in bits(S):
                    cl |= reach(out, x)
                if not (cl >> v) & 1:
                    cand.add(cl)
                # a random non-closed set as well
                A = (1 << u) | sum(1 << x for x in range(g.n) if x not in (u, v) and rng.random() < 0.5)
                cand.add(A)
            setsA = sorted(cand)
        else:
            setsA = allA
        for A in setsA:
            cl = closed(out, A, g.n)
            if cl != (A in msset):
                fail('T1 residual', (g.E, u, v, H, A))
            if cl:
                for i in g.delta(A):
                    if i not in H or not (A >> H[i][0]) & 1 or (A >> H[i][1]) & 1:
                        fail('T1 residual-orient', (g.E, u, v, H, A))
        ST['T1 sets'] += len(setsA)
        comps, comp = sccs(out, g.n)
        nums = numberings(out, g.n, comps, comp, rng, cap=4 if len(Hs) > 4 else 8)
        for X in nums:
            L = Layers(g, u, v, H, X)
            ST['T2 numberings'] += 1
            # T2 lem:layers
            if not (L.t >= 1 and (X[0] >> u) & 1 and (X[L.t] >> v) & 1):
                fail('T2 (i) ends', (g.E, u, v))
            for j in range(L.t):
                if L.A[j] not in msset:
                    fail('T2 (i) A_j', (g.E, u, v, H, X, j))
            for m in X:
                if not g.induced_connected(m):
                    fail('T2 (ii) connected', (g.E, u, v))
                for A in ms:
                    if (A & m) and (A & m) != m:
                        fail('T2 (ii) split', (g.E, u, v))
            # T3 squares
            sq = L.squares()
            ss = frozenset(X[j] for j in sq)
            if set(X) != pieces:
                fail('T3 layers=pieces', (g.E, u, v))
            if ss != art_sq:
                fail('T3 squares=article', (g.E, u, v, H, X))
            if sqsets is None:
                sqsets = ss
            elif ss != sqsets:
                fail('T3 independence', (g.E, u, v))
            ST['T3 squares'] += len(sq)
            # mutant: count squares with ">= 1 common edge" -> must differ from article sometimes
            ss_m = frozenset(X[j] for j in range(L.t + 1)
                             if len(set(L.dA(j - 1)) & set(L.dA(j))) <= 1)
            if ss_m != art_sq:
                ST['MUT caught sq-le1'] += 1
            # T4 entries/exits inside, one-pass rule
            for j in sq:
                for (x, a) in L.entries(j):
                    if not ((X[j] >> x) & 1 and (X[j] >> a) & 1):
                        fail('T4 entry-in', (g.E, u, v, j))
                for (y, b) in L.exits(j):
                    if not ((X[j] >> y) & 1 and (X[j] >> b) & 1):
                        fail('T4 exit-in', (g.E, u, v, j))
            for i, (a, b) in enumerate(g.E):
                la, lb = L.lay[a], L.lay[b]
                if la == lb:
                    continue
                lo, hi_ = min(la, lb), max(la, lb)
                for j in range(L.t):
                    inn = i in L.dA(j)
                    if inn != (lo <= j < hi_):
                        fail('T4 one-pass-range', (g.E, u, v))
                tl = a if la < lb else b
                if H.get(i, (None,))[0] != tl:
                    fail('T4 one-pass-tail', (g.E, u, v))
            for j in range(1, L.t):
                cnt = sum(1 for i, (a, b) in enumerate(g.E)
                          if L.lay[a] != L.lay[b] and max(L.lay[a], L.lay[b]) == j)
                if (cnt == 2) != L.is_square(j):
                    fail('T4 one-pass-square', (g.E, u, v, j))
            if Lfirst is None:
                Lfirst = L
            elif deep and rng.random() < 0.3:
                deep_checks(g, u, v, L, rng, light=True)
    if deep:
        deep_checks(g, u, v, Lfirst, rng, light=False)


def deep_checks(g, u, v, L, rng, light):
    D = g.dist(u, v)
    sps = simple_paths(g, u, v, maxlen=D, cap=20000)
    if sps is None:
        ST['skip too many shortest paths'] += 1
        return
    cp = D + 1
    for P in sps:
        if len(P) - 1 == D and not g.conn(u, v, removed=path_edge_ids(g, P)):
            cp = D
            break
    if not light and len(g.E) <= 13:
        cpb = brute_cp_small(g, u, v, D + 1)
        ST['cp brute'] += 1
        if cpb != cp:
            fail('cp brute vs ssp', (g.E, u, v, cp, cpb))
    # T5 lem:criterion
    paths = simple_paths(g, u, v, cap=4000) if g.n <= 12 else None
    if paths is None:
        paths = [P for P in sps if len(P) - 1 == D][:2000]
        for _ in range(300):
            P = random_simple_path(g, u, v, rng)
            if P is not None:
                paths.append(P)
        ST['T5 sampled instances'] += 1
    if paths is not None:
        for R in paths:
            lhs = not g.conn(u, v, removed=path_edge_ids(g, R))
            rhs = criterion_rhs(L, R)
            if rhs is None:
                continue
            ST['T5 paths'] += 1
            if lhs != rhs:
                fail('T5 criterion', (g.E, u, v, R))
            for mut in ('no-ends', 'all-layers'):
                rm = criterion_rhs(L, R, mutant=mut)
                if rm is not None and rm != lhs:
                    ST['MUT caught criterion ' + mut] += 1
    # T6 thm:characterization
    rhs, cond_i = char_rhs(L)
    ST['T6 cp=d' if cp == D else 'T6 cp=d+1'] += 1
    if rhs != (cp == D):
        fail('T6 characterization', (g.E, u, v, cp))
    rm, _ = char_rhs(L, mutant='no-ii')
    if rm != (cp == D):
        ST['MUT caught char no-ii'] += 1
    # T7 lem:terminals (and the old, stronger thm:structure(v) for information)
    for j in L.squares():
        for (x, a) in L.entries(j):
            for (y, b) in L.exits(j):
                if x != y:
                    c = g.cut(x, y)
                    ST['T7 pairs'] += 1
                    if c < 3:
                        fail('T7 terminals', (g.E, u, v, j, x, y))
                    if c < 4:
                        ST['MUT caught terminals>=4'] += 1
        ent = {x for (x, a) in L.entries(j)}
        if len(ent) == 2:
            x, a = sorted(ent)
            ST['info entry-entry pairs'] += 1
            if g.cut(x, a) < 3:
                ST['info entry-entry with c<=2 (old (v) false?)'] += 1
    # T8 cor:two-edges and T9 algorithm
    if not light:
        cm = g.all_cuts()
        dc = in_dc(g, cm)
        if dc:
            ST['T8 DC instances'] += 1
            for (j, x, y, p) in cond_i:
                if not (len(p) - 1 == g.dist(x, y) <= 2):
                    fail('T8 two-edges', (g.E, u, v, p))
        val, f = ff_flow(g, u, v, 3, rng)
        H = H_from_f(g, f)
        out = residual_arcs(g, H)
        X = tarjan_order(out, g.n)
        res = algorithm(g, u, v, H, X)
        if res is None:
            fail('T9 one-pass', g.E)
            return
        kind = res[0]
        ST['T9 ' + kind] += 1
        S = res[2]
        if kind == 'found':
            if not (cp == D and len(S) == D and is_cutpath(g, S, u, v)):
                fail('T9 found', (g.E, u, v))
        elif kind == 'none':
            if not (cp == D + 1 and len(S) == D + 1 and is_cutpath(g, S, u, v)):
                fail('T9 none', (g.E, u, v, cp))
        else:
            x, y = res[1]
            if dc or not (cm[x][y] >= 3 and g.dist(x, y) >= 3 and len(S) == D + 1 and is_cutpath(g, S, u, v)):
                fail('T9 pair', (g.E, u, v))
        resm = algorithm(g, u, v, H, X, mutant='xw-only')
        if resm is not None and resm[0] != kind:
            ST['MUT caught alg xw-only'] += 1


# ---------- generators ----------

def gen_random(rng, nmax=10):
    n = rng.randint(4, nmax)
    p = rng.choice([0.25, 0.35, 0.5, 0.7])
    E = [(a, b) for a in range(n) for b in range(a + 1, n) if rng.random() < p]
    g = G(n, E)
    if not g.connected_graph():
        return None
    u, v = rng.sample(range(n), 2)
    if g.cut(u, v) != 2:
        return None
    return g, u, v


def gen_chain(rng, nmax=11):
    """squares joined by two general paths through links; random chords added afterwards"""
    E = set()
    n = [0]

    def newblob(k):
        vs = list(range(n[0], n[0] + k))
        n[0] += k
        for a in range(1, k):
            E.add((vs[rng.randrange(a)], vs[a]))
        for a in range(k):
            for b in range(a + 1, k):
                if rng.random() < 0.4:
                    E.add((vs[a], vs[b]))
        return vs

    k = rng.randint(2, 4)
    sq = [newblob(rng.randint(1, 3)) for _ in range(k)]
    u = sq[0][0]
    v = sq[-1][-1]
    for i in range(k - 1):
        for _ in range(2):
            cur = rng.choice(sq[i])
            for _ in range(rng.randint(0, 2)):
                L = newblob(rng.randint(1, 2))
                E.add(tuple(sorted((cur, rng.choice(L)))))
                cur = rng.choice(L)
            nxt = rng.choice(sq[i + 1])
            if cur == nxt:
                return None
            E.add(tuple(sorted((cur, nxt))))
    if n[0] > nmax:
        return None
    for _ in range(rng.randint(0, 2)):
        a, b = rng.sample(range(n[0]), 2)
        E.add(tuple(sorted((a, b))))
    E = [e for e in E if e[0] != e[1]]
    g = G(n[0], sorted(E))
    if not g.connected_graph() or g.cut(u, v) != 2:
        return None
    return g, u, v


def gen_ladder(rng, nmax=11):
    """two internally disjoint u-v paths with random rungs and chords; deg(u) = 2 keeps c(u,v) = 2"""
    k1 = rng.randint(1, 4)
    k2 = rng.randint(1, 4)
    if 2 + k1 + k2 > nmax:
        return None
    n = 2 + k1 + k2
    u, v = 0, n - 1
    P1 = [u] + list(range(1, 1 + k1)) + [v]
    P2 = [u] + list(range(1 + k1, 1 + k1 + k2)) + [v]
    E = set()
    for P in (P1, P2):
        for a, b in zip(P, P[1:]):
            E.add((min(a, b), max(a, b)))
    inner = list(range(1, n - 1))
    for _ in range(rng.randint(1, 5)):
        a, b = rng.sample(inner, 2)
        E.add((min(a, b), max(a, b)))
    if rng.random() < 0.3:  # a pendant vertex or a short detour block
        n2 = n + 1
        w = rng.choice(inner)
        E.add((w, n))
        if rng.random() < 0.5:
            E.add((rng.choice(inner), n))
        n = n2
    g = G(n, sorted(E))
    if not g.connected_graph() or g.cut(u, v) != 2:
        return None
    return g, u, v


def gen_family(rng, name):
    """planted families of the article's checks (imported read-only)"""
    import os
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'checks')))
    import chains
    r = chains.random_dc_chain(rng) if name == 'dcchain' else chains.random_general_chain(rng)
    if r is None:
        return None
    gr, u, v = r
    if gr.n > 24:
        return None
    return G(gr.n, gr.edges), u, v


def worked_example():
    names = ['u', '1', '2', '3', '4', '5', '6', '7', '8', 'v', '9']
    ix = {s: i for i, s in enumerate(names)}
    es = 'u1 u2 12 13 23 36 24 45 57 67 68 7v 8v'.split()
    E = [(ix[e[0]], ix[e[1]]) for e in es]
    rng = random.Random(1)
    for extra in (False, True):
        E2 = E + ([(ix['9'], ix['6']), (ix['9'], ix['7'])] if extra else [])
        n = 11 if extra else 10
        g = G(n, E2)
        u, v = ix['u'], ix['v']
        H = {}
        for P in ('u1368v', 'u2457v'):
            for a, b in zip(P, P[1:]):
                H[g.edge(ix[a], ix[b])] = (ix[a], ix[b])
        assert check_balance(g, H, u, v)
        out = residual_arcs(g, H)
        comps, comp = sccs(out, g.n)
        nums = numberings(out, g.n, comps, comp, rng, cap=50)
        lay = [sorted(names[x] for x in bits(m)) for m in nums[0]]
        L = Layers(g, u, v, H, nums[0])
        sq = [sorted(names[x] for x in bits(L.X[j])) for j in L.squares()]
        cp = cp_via_ssp(g, u, v)
        cpb = brute_cp_small(g, u, v, g.dist(u, v) + 1)
        print('worked example', 'G1prime' if extra else 'G1', 'numberings', len(nums), 'layers', lay,
              'squares', sq, 'd', g.dist(u, v), 'cp', cp, cpb)
        if not extra:
            R = [ix[c] for c in 'u1367v']
            print('  u,1,3,6,7,v cut-path:', is_cutpath(g, path_edge_ids(g, R), u, v))
            j = 4
            print('  S_3 entries', [(names[a], names[b]) for a, b in L.entries(j)],
                  'exits', [(names[a], names[b]) for a, b in L.exits(j)])
            print('  delta(A_j):', [[names[x] for x in g.E[i]] for jj in range(L.t) for i in L.dA(jj)])
        else:
            _, ci = char_rhs(L)
            print('  paths with (i) and >= 1 edge:',
                  sorted(''.join(names[x] for x in p) for (_, _, _, p) in ci if len(p) > 1))


def exhaustive(n, rng):
    u, v = 0, n - 1
    pairs = [(a, b) for a in range(n) for b in range(a + 1, n)]
    cnt = 0
    for mask in range(1 << len(pairs)):
        E = [pairs[k] for k in range(len(pairs)) if (mask >> k) & 1]
        g = G(n, E)
        if not g.connected_graph() or g.cut(u, v) != 2:
            continue
        cnt += 1
        check(g, u, v, rng, exhaustive=(n <= 5), deep=True)
    print('exhaustive n =', n, 'graphs with c(u,v)=2:', cnt)


def main():
    seed = int(sys.argv[1])
    count = int(sys.argv[2])
    rng = random.Random(seed)
    if '--worked' in sys.argv:
        worked_example()
        return
    if '--exhaustive' in sys.argv:
        n = int(sys.argv[sys.argv.index('--exhaustive') + 1])
        exhaustive(n, rng)
    else:
        fam = 'mix'
        if '--family' in sys.argv:
            fam = sys.argv[sys.argv.index('--family') + 1]
        done = 0
        while done < count:
            if fam == 'mix':
                r = rng.random()
                inst = gen_random(rng) if r < 0.3 else (gen_chain(rng) if r < 0.6 else gen_ladder(rng))
            elif fam in ('dcchain', 'genchain'):
                inst = gen_family(rng, fam)
            else:
                inst = {'random': gen_random, 'chain': gen_chain, 'ladder': gen_ladder}[fam](rng)
            if inst is None:
                continue
            g, u, v = inst
            check(g, u, v, rng)
            done += 1
            if done % (500 if fam in ('mix', 'random', 'chain', 'ladder') else 25) == 0:
                print('progress', done, flush=True)
    for k in sorted(ST):
        print('%-50s %d' % (k, ST[k]))
    for f in FAIL[:10]:
        print('FAILURE', f)
    print('RESULT', 'FAIL' if any(k.startswith('FAIL') for k in ST) else 'PASS')


if __name__ == '__main__':
    main()
