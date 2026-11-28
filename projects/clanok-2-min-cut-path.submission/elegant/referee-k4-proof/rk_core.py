"""Referee helpers (independent of the solvers' programs except for the instance class of checks/zz_core.py, used read-only).

A walk is a list of elements W[0..q] with labels; W[0] = u is low, labels alternate, so position p is low iff p is even.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ELEG = os.path.normpath(os.path.join(HERE, ".."))
CHECKS = os.path.normpath(os.path.join(HERE, "..", "..", "checks"))
MF = os.path.join(ELEG, "min-formula")
for p in (CHECKS, MF):
    if p not in sys.path:
        sys.path.insert(0, p)

from zz_core import Inst, bits  # noqa: E402


def lab(p):
    return "L" if p % 2 == 0 else "H"


def valid_walk(I, W, labels):
    """Own check of def:zz-valid for a sequence W with labels (list of 'L'/'H')."""
    if len(W) < 2 or len(W) != len(labels):
        return False, "short"
    ends = {(W[0], labels[0]), (W[-1], labels[-1])}
    if ends != {(I.u, "L"), (I.v, "H")}:
        return False, "ends"
    for i in range(len(W) - 1):
        if labels[i] == labels[i + 1]:
            return False, "labels"
        lo, hi = (W[i], W[i + 1]) if labels[i] == "L" else (W[i + 1], W[i])
        if (lo, hi) not in I.edges:
            return False, "edge %d" % i
    highs = {W[i] for i in range(len(W)) if labels[i] == "H"}
    lows = {W[i] for i in range(len(W)) if labels[i] == "L"}
    for h in highs:
        for l in lows:
            if I.leq(h, l):
                return False, "conflict %s<=%s" % (I.name(h), I.name(l))
    return True, ""


class WalkInfo:
    """A_P, B_P, positions and contacts of a valid walk P (W[0] = u)."""

    def __init__(self, I, W):
        self.I, self.W = I, list(W)
        self.q = len(W) - 1
        self.highs = [W[p] for p in range(len(W)) if p % 2 == 1]
        self.lows = [W[p] for p in range(len(W)) if p % 2 == 0]
        hs, ls = set(self.highs), set(self.lows)
        self.A = sorted(e for e in hs if not any(I.lt(e2, e) for e2 in hs))
        self.B = sorted(f for f in ls if not any(I.lt(f, f2) for f2 in ls))
        self.pos = {}
        self.distinct = len(set(W)) == len(W)
        for p, x in enumerate(W):
            self.pos.setdefault(x, p)
        self.Am = sum(1 << a for a in self.A)
        self.Bm = sum(1 << b for b in self.B)

    def C(self, a):
        """C(a) = B_P cap MA(a)."""
        return [b for b in self.B if self.I.MA[a] >> b & 1]

    def Cp(self, b):
        """C'(b) = A_P cap MB(b)."""
        return [a for a in self.A if self.I.MB[b] >> a & 1]

    def Pos(self, w):
        """Positions of the highs (w in A_P) or lows (w in B_P) tied with w."""
        I = self.I
        par = self.pos[w] % 2
        return {p for p in range(len(self.W)) if p % 2 == par and I.tied(self.W[p], w)}

    def tie_free(self):
        I = self.I
        for X in (self.A, self.B):
            for i in range(len(X)):
                for j in range(i + 1, len(X)):
                    if I.tied(X[i], X[j]):
                        return False
        return True

    def pure(self):
        return not any(self.I.lt(f, e) for f in self.B for e in self.A)

    def block(self):
        pb = [self.pos[f] for f in self.B]
        pa = [self.pos[e] for e in self.A]
        return max(pb) < min(pa) or max(pa) < min(pb)


def common_up(I, x, y):
    """Common upper neighbours of x and y (z with xz, yz in R)."""
    return list(bits(I.HI[x] & I.HI[y]))


def common_lo(I, x, y):
    return list(bits(I.LO[x] & I.LO[y]))


def random_valid_walks(I, rng, n, maxlen=40, tries=2000):
    """Random valid walks with pairwise distinct elements (DFS with random order)."""
    out = []
    for _ in range(tries):
        if len(out) >= n:
            break
        W = [I.u]
        U, Dn = 0, I.DN[I.u]
        used = 1 << I.u
        ok = False
        for step in range(maxlen):
            x = W[-1]
            hi = len(W) % 2 == 0  # next position index len(W): odd -> high
            if not hi:
                cand = [y for y in bits(I.HI[x]) if not (Dn >> y & 1) and not (used >> y & 1)]
            else:
                cand = [y for y in bits(I.LO[x]) if not (U >> y & 1) and not (used >> y & 1)]
            if not cand:
                break
            if not hi and I.v in cand and rng.random() < 0.3:
                y = I.v
            else:
                y = rng.choice(cand)
            W.append(y)
            used |= 1 << y
            if not hi:
                U |= I.UP[y]
            else:
                Dn |= I.DN[y]
            if y == I.v:
                ok = True
                break
        if ok:
            out.append(W)
    return out


def random_general(rng, k=8, pedge=0.35, ptie=0.1, pdag=0.3):
    """Random ZZ instance with P2: inner elements 2..k+1 with a random preorder (random DAG closed transitively, random ties),
    random edges; P2 repaired by private witnesses tied with u (meet below) or with v (meet above)."""
    m0 = k + 2
    u, v = 0, 1
    # random DAG on inner elements by index order, then transitive closure; random ties merge classes
    cls = list(range(m0))
    for x in range(2, m0):
        if rng.random() < ptie and x > 2:
            cls[x] = cls[rng.randint(2, x - 1)]
    rel = [[False] * m0 for _ in range(m0)]
    for x in range(m0):
        rel[x][x] = True
        rel[u][x] = True
        rel[x][v] = True
    inner = list(range(2, m0))
    order = inner[:]
    rng.shuffle(order)
    for i in range(len(order)):
        for j in range(i + 1, len(order)):
            if rng.random() < pdag:
                rel[order[i]][order[j]] = True
    for x in inner:
        for y in inner:
            if cls[x] == cls[y]:
                rel[x][y] = True
    for t in range(m0):
        for x in range(m0):
            if rel[x][t]:
                for y in range(m0):
                    if rel[t][y]:
                        rel[x][y] = True
    # elements below-tied with u / above-tied with v are not wanted except u, v: if some inner x <= u (cannot) fine
    up = [sum(1 << y for y in range(m0) if rel[x][y]) for x in range(m0)]
    I0 = Inst(m0, up, [], u, v)
    edges = set()
    for x in range(m0):
        for y in range(m0):
            if I0.lt(x, y) and rng.random() < pedge:
                if (x, y) != (u, v):
                    edges.add((x, y))
    I1 = Inst(m0, up, edges, u, v)
    viol = I1.p2_violations()
    m = m0
    up = list(up)
    # witnesses
    wits = []
    for x, y in viol:
        if rng.random() < 0.5:
            wits.append(("B", x, y))
        else:
            wits.append(("T", x, y))
    nb = sum(1 for w in wits if w[0] == "B")
    nt = len(wits) - nb
    m = m0 + len(wits)
    Bmask = (1 << u)
    Tmask = (1 << v)
    ids = []
    for i, w in enumerate(wits):
        z = m0 + i
        ids.append(z)
        if w[0] == "B":
            Bmask |= 1 << z
        else:
            Tmask |= 1 << z
    ALL = (1 << m) - 1
    newup = [0] * m
    for x in range(m0):
        if x == u:
            continue
        newup[x] = up[x] | (Tmask if True else 0)
    for z in bits(Bmask):
        newup[z] = ALL
    for z in bits(Tmask):
        newup[z] = Tmask
    # inner x: up[x] already contains v; add the T-witnesses
    for x in range(m0):
        if x not in (u, v):
            newup[x] = up[x] | Tmask
    for i, w in enumerate(wits):
        z = m0 + i
        _, x, y = w
        if w[0] == "B":
            edges.add((z, x))
            edges.add((z, y))
        else:
            edges.add((x, z))
            edges.add((y, z))
    I = Inst(m, newup, edges, u, v)
    I.validate()
    return I
