"""Referee k4-proof-2: own helpers.  Uses checks/zz_core.py (Inst, exact solver) and the solvers' generators read-only,
only as sources of instances; every claim is checked here on the real instance (order, edges, meets of Inst).

A walk W has W[0] = u; position p is low iff p is even.
"""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ELEG = os.path.normpath(os.path.join(HERE, ".."))
CHECKS = os.path.normpath(os.path.join(ELEG, "..", "checks"))
MF = os.path.join(ELEG, "min-formula")
K4 = os.path.join(ELEG, "k4-proof")
RK = os.path.join(ELEG, "referee-k4-proof")
for p in (K4, RK, MF, CHECKS):
    if p not in sys.path:
        sys.path.insert(0, p)

from zz_core import Inst, bits, Budget  # noqa: E402,F401


def valid(I, W):
    """Own check of def:zz-valid for W with W[0] = u (low at even positions)."""
    if len(W) < 2 or W[0] != I.u or W[-1] != I.v or (len(W) - 1) % 2 != 1:
        return False, "ends"
    for i in range(len(W) - 1):
        lo, hi = (W[i], W[i + 1]) if i % 2 == 0 else (W[i + 1], W[i])
        if (lo, hi) not in I.edges:
            return False, "edge %d" % i
    H = Lw = 0
    for i, x in enumerate(W):
        if i % 2:
            H |= 1 << x
        else:
            Lw |= 1 << x
    if I.up(H) & Lw:
        return False, "conflict"
    return True, ""


class WI:
    """A_P, B_P, positions, Pos classes of a valid walk with distinct elements."""

    def __init__(self, I, W):
        if W[0] != I.u:
            W = W[::-1]
        self.I, self.W, self.q = I, list(W), len(W) - 1
        self.pos = {}
        for p, x in enumerate(W):
            self.pos[x] = p
        self.distinct = len(self.pos) == len(W)
        highs = [W[p] for p in range(1, len(W), 2)]
        lows = [W[p] for p in range(0, len(W), 2)]
        self.A = sorted((e for e in highs if not any(I.lt(g, e) for g in highs)), key=self.pos.get)
        self.B = sorted((f for f in lows if not any(I.lt(f, g) for g in lows)), key=self.pos.get)
        self.As, self.Bs = set(self.A), set(self.B)
        self.Am = sum(1 << a for a in self.A)
        self.Bm = sum(1 << b for b in self.B)

    def Pos(self, x):
        par = self.pos[x] % 2
        return {p for p in range(par, self.q + 1, 2) if self.I.tied(self.W[p], x)}

    def tie_free(self):
        I = self.I
        return not any(I.tied(x, y) for X in (self.A, self.B) for i, x in enumerate(X) for y in X[i + 1:])

    def pure(self):
        return not any(self.I.lt(f, e) for f in self.B for e in self.A)

    def orient(self):
        """'BA' if every element of B_P precedes every element of A_P, 'AB' for the reverse, None otherwise."""
        pb = [self.pos[f] for f in self.B]
        pa = [self.pos[e] for e in self.A]
        if max(pb) < min(pa):
            return "BA"
        if max(pa) < min(pb):
            return "AB"
        return None

    def tie_span(self):
        """Least w with tied elements of A_P (B_P) at index distance <= w (indices by position)."""
        w = 0
        for X in (self.A, self.B):
            for i in range(len(X)):
                for j in range(i + 1, len(X)):
                    if self.I.tied(X[i], X[j]):
                        w = max(w, j - i)
        return w


# ---------------------------------------------------------------- atoms (def:pa-atoms, min-formula Lemma 3.2)
def S_atom(I, x):
    return I.DN[x] & ~I.CL[x]


def T_atom(I, x):
    return I.ALL & ~(I.UP[x] & ~I.CL[x])


def separates(I, wi, D):
    """D is a down-set, contains B_P, misses A_P."""
    return I.dn(D) == D and (wi.Bm & ~D) == 0 and (D & wi.Am) == 0


# ---------------------------------------------------------------- instance sources
def shortest(I, budget=200000):
    try:
        W = I.shortest_walk(budget=budget)
    except Budget:
        return None
    return W


def src_gen(rng, ties=True):
    from gen import rand_abs, _fix_ties
    d = rand_abs(rng, r=rng.randint(6, 14))
    if ties and rng.random() < 0.6:
        for _ in range(rng.randint(1, 3)):
            typ = rng.choice("EF")
            ps = [p for p in range(len(d.word)) if d.word[p] == typ]
            if len(ps) >= 2:
                p, q = rng.sample(ps, 2)
                d.tie(p, q)
        _fix_ties(d)
    I, P = d.build()
    return I, P


def src_design(rng, name=None):
    from zz_design import BASES
    name = name or rng.choice(["B", "A", "stair", "ties", "small", "mix", "cross", "allstrict", "kappa", "two"])
    d = BASES[name](rng)
    I, P = d.build()
    return I, P, name


def src_saved():
    from gen import Abs
    files = ["k5-hunt/runs/best-desc21-cnt5.json", "k5-hunt/runs/best-sa12-cnt6.json", "k5-hunt/runs/best-sa11-cnt6.json",
             "k4-proof/g6-a-design.json", "min-formula/runs/k4-a.json", "min-formula/runs/k4-b.json", "min-formula/runs/k4-c.json",
             "min-formula/runs/cost4-a.json", "min-formula/runs/cost4-b.json", "min-formula/runs/cost5-a.json"]
    out = []
    for f in files:
        d = Abs.from_json(json.load(open(os.path.join(ELEG, f), encoding="utf-8")))
        I, P = d.build()
        out.append((f, I, P))
    return out
