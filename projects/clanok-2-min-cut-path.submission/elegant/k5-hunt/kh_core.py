"""Fast exact test of the distinct-element measure (all walks), by the walk frontier.

Fact used (proved in k5-hunt.md, Section 1): for a set X, let G(X) be the atoms on X (dn, nup, S, T, EP, FR(x, x), ER(x, x) for x in X and
FR(x, y), ER(x, y) for x != y in X) and L(X) their closure under union and intersection.  L(X) holds a connecting down-set iff some valid walk W
has every pair (l, h), l a maximal low of W, h a minimal high of W, separated by an atom g of G(X) (l in g, h not in g).  Only walks whose pair
(Up-closure of the highs, Down-closure of the lows) is Pareto-minimal are needed: the walk frontier, computed once per instance by an exact search
over states (element, label, Up, Dn) with dominance (as in zz_core.shortest_walk, without a length bound).

So: RP = all pairs (l, h) used by frontier walks; each atom g gets the mask sep(g) over RP; X works iff need(W) is inside the union of sep(g),
g in G(X), for some frontier walk W.
"""
import itertools
import os
import sys
from collections import deque

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MF = os.path.normpath(os.path.join(HERE, "..", "min-formula"))
CHECKS = os.path.normpath(os.path.join(HERE, "..", "..", "checks"))
for p in (MF, CHECKS):
    if p not in sys.path:
        sys.path.insert(0, p)
from zz_core import Inst, bits  # noqa: E402

BIG = 10 ** 9


class Budget(Exception):
    pass


def frontier(I, budget=400000):
    """Pareto-minimal (U, Dn) over all valid walks from u to v.  Exact unless Budget is raised."""
    dist = I.dist_to_v()
    target = 2 * I.v + 1
    seen = {}
    front = []
    q = deque()
    nst = [0]

    def dom_front(U, Dn):
        for fu, fd in front:
            if fu & ~U == 0 and fd & ~Dn == 0:
                return True
        return False

    def push(st, U, Dn):
        if dist[st] >= BIG:
            return
        if dom_front(U, Dn):
            return
        if st == target:
            front[:] = [(fu, fd) for fu, fd in front if not (U & ~fu == 0 and Dn & ~fd == 0)]
            front.append((U, Dn))
            return
        lst = seen.get(st)
        if lst is None:
            lst = seen[st] = []
        for u0, d0 in lst:
            if u0 & ~U == 0 and d0 & ~Dn == 0:
                return
        lst[:] = [(u0, d0) for (u0, d0) in lst if not (U & ~u0 == 0 and Dn & ~d0 == 0)]
        lst.append((U, Dn))
        q.append((st, U, Dn))
        nst[0] += 1
        if nst[0] > budget:
            raise Budget()

    push(2 * I.u, 0, I.DN[I.u])
    while q:
        st, U, Dn = q.popleft()
        if (U, Dn) not in seen.get(st, ()):
            continue
        if dom_front(U, Dn):
            continue
        x, hi = st >> 1, st & 1
        if hi:
            for y in bits(I.LO[x]):
                if U >> y & 1:
                    continue
                push(2 * y, U, Dn | I.DN[y])
        else:
            for y in bits(I.HI[x]):
                if Dn >> y & 1:
                    continue
                push(2 * y + 1, U | I.UP[y], Dn)
    return front, nst[0]


def rep(I, x, S):
    """Least element of the class of x inside S."""
    c = I.CL[x] & S
    return (c & -c).bit_length() - 1


def front_pairs(I, front):
    """For each frontier entry: list of (l, h) with l a maximal low (class rep), h a minimal high (class rep)."""
    out = []
    for U, Dn in front:
        B = sorted({rep(I, x, Dn) for x in bits(Dn) if I.USTR[x] & Dn == 0})
        A = sorted({rep(I, x, U) for x in bits(U) if I.DSTR[x] & U == 0})
        out.append((B, A))
    return out


class Tester:
    """Precomputed separation masks; tests of sets X."""

    def __init__(self, I, budget=400000):
        self.I = I
        self.front, self.nstates = frontier(I, budget)
        self.fp = front_pairs(I, self.front)
        rp = {}
        for B, A in self.fp:
            for l in B:
                for h in A:
                    rp.setdefault((l, h), len(rp))
        self.rp = rp
        self.R = len(rp)
        self.Lm = [0] * I.m
        self.Hm = [0] * I.m
        for (l, h), i in rp.items():
            self.Lm[l] |= 1 << i
            self.Hm[h] |= 1 << i
        self.need = []
        for B, A in self.fp:
            w = 0
            for l in B:
                for h in A:
                    w |= 1 << rp[(l, h)]
            self.need.append(w)
        # remove needs that contain another need (dominated walks)
        self.need = sorted(set(self.need), key=lambda w: bin(w).count("1"))
        keep = []
        for w in self.need:
            if not any(k & ~w == 0 for k in keep):
                keep.append(w)
        self.need = keep
        self._c1 = {}
        self._c2 = {}
        self.sF = [I.MA[x] | I.UP[x] for x in range(I.m)]
        self.sE = [I.MB[x] | I.DN[x] for x in range(I.m)]

    def sep(self, g):
        lm = hm = 0
        for x in bits(g):
            lm |= self.Lm[x]
            hm |= self.Hm[x]
        return lm & ~hm

    def single_atoms(self, x):
        I = self.I
        ALL = I.ALL
        return [I.DN[x], ALL & ~I.UP[x], I.DSTR[x], ALL & ~I.USTR[x], I.EP(x), I.FR(x, x), I.ER(x, x)]

    def c1(self, x):
        r = self._c1.get(x)
        if r is None:
            r = 0
            for g in self.single_atoms(x):
                r |= self.sep(g)
            self._c1[x] = r
        return r

    def c2(self, x, y):
        if x > y:
            x, y = y, x
        r = self._c2.get((x, y))
        if r is None:
            I = self.I
            ALL = I.ALL
            gF = I.dn(ALL & ~(self.sF[x] | self.sF[y]))
            gE = ALL & ~I.up(ALL & ~(self.sE[x] | self.sE[y]))
            r = self.sep(gF) | self.sep(gE)
            self._c2[(x, y)] = r
        return r

    def cover(self, X):
        c = 0
        for x in X:
            c |= self.c1(x)
        for x, y in itertools.combinations(X, 2):
            c |= self.c2(x, y)
        return c

    def works(self, X):
        c = self.cover(X)
        for w in self.need:
            if w & ~c == 0:
                return True
        return False

    def witness(self, X):
        """Index of a frontier need covered by X, or None."""
        c = self.cover(X)
        for i, w in enumerate(self.need):
            if w & ~c == 0:
                return i
        return None

    # ------------------------------------------------------------------ vectorised counting
    def _pack(self, ints):
        nw = max(1, (self.R + 63) // 64)
        arr = np.zeros((len(ints), nw), dtype=np.uint64)
        for i, v in enumerate(ints):
            for j in range(nw):
                arr[i, j] = (v >> (64 * j)) & 0xFFFFFFFFFFFFFFFF
        return arr

    def count(self, elts, k, chunk=4000, stop_at=None):
        """Number of k-subsets of elts that work (exact)."""
        n = len(elts)
        if n < k:
            return 0
        C1 = self._pack([self.c1(x) for x in elts])
        nw = C1.shape[1]
        C2 = np.zeros((n, n, nw), dtype=np.uint64)
        for i in range(n):
            for j in range(i + 1, n):
                v = self._pack([self.c2(elts[i], elts[j])])[0]
                C2[i, j] = v
                C2[j, i] = v
        W = self._pack(self.need)  # (F, nw)
        total = 0
        combs = itertools.combinations(range(n), k)
        while True:
            block = list(itertools.islice(combs, chunk))
            if not block:
                break
            ix = np.array(block, dtype=np.int64)
            cov = np.zeros((len(block), nw), dtype=np.uint64)
            for a in range(k):
                cov |= C1[ix[:, a]]
                for b in range(a + 1, k):
                    cov |= C2[ix[:, a], ix[:, b]]
            unc = W[None, :, :] & ~cov[:, None, :]
            ok = ~np.any(unc != 0, axis=2)
            total += int(np.count_nonzero(np.any(ok, axis=1)))
            if stop_at is not None and total >= stop_at:
                return total
        return total

    def count_soft(self, elts, k, chunk=4000):
        """(n0, n1, n2): numbers of k-subsets of elts whose least number of uncovered pairs (over frontier walks) is 0, 1, 2."""
        n = len(elts)
        if n < k:
            return 0, 0, 0
        C1 = self._pack([self.c1(x) for x in elts])
        nw = C1.shape[1]
        C2 = np.zeros((n, n, nw), dtype=np.uint64)
        for i in range(n):
            for j in range(i + 1, n):
                v = self._pack([self.c2(elts[i], elts[j])])[0]
                C2[i, j] = v
                C2[j, i] = v
        W = self._pack(self.need)
        out = [0, 0, 0]
        combs = itertools.combinations(range(n), k)
        while True:
            block = list(itertools.islice(combs, chunk))
            if not block:
                break
            ix = np.array(block, dtype=np.int64)
            cov = np.zeros((len(block), nw), dtype=np.uint64)
            for a in range(k):
                cov |= C1[ix[:, a]]
                for b in range(a + 1, k):
                    cov |= C2[ix[:, a], ix[:, b]]
            unc = W[None, :, :] & ~cov[:, None, :]
            pc = np.unpackbits(unc.view(np.uint8), axis=2).sum(axis=2)
            mn = pc.min(axis=1)
            for t in range(3):
                out[t] += int(np.count_nonzero(mn == t))
        return tuple(out)

    def least(self, elts, kmax=5, stop_at=None):
        """(k, count of working k-sets) for the least k <= kmax with a working k-set; (kmax + 1, 0) if none."""
        for k in range(1, kmax + 1):
            c = self.count(elts, k, stop_at=stop_at)
            if c:
                return k, c
        return kmax + 1, 0


def element_classes(T, elts):
    """Group elements with the same behaviour in every atom (c1, sF, sE restricted to what matters): one representative per group."""
    I = T.I
    seen = {}
    for x in elts:
        key = (T.c1(x), T.sF[x], T.sE[x], I.DN[x], I.UP[x])
        seen.setdefault(key, x)
    return sorted(seen.values())


def all_reps(T):
    """Representatives of all elements of Q, grouped by (c1, the pair-atom signatures)."""
    I = T.I
    seen = {}
    for x in range(I.m):
        key = (T.c1(x), T.sF[x], T.sE[x])
        seen.setdefault(key, x)
    return sorted(seen.values())
