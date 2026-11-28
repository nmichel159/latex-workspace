"""Measures of f-hunt (see f-hunt.md, Section 1).

frame(I, P)   -> (best, res): best = least of column mode (two or three middle rows), row mode and extended row mode in the
                 frame of the row thresholds of (I, P) (gp_core.analyse plus a three-row column mode), or the trivial count.
fe(I, P)      -> (Fval, Eval, r_primal, r_dual): Fval = max of the two frames, Eval = min; the dual frame is (I^rev, P).
least_k(I, kmax, atoms) -> (k, nreps): least number of distinct elements over all atoms (kh_core, exact, all walks);
                 atoms = "article" (dn, Q - up, dn x - [x], FR, ER) or "k5" (adds T and EP).
shortest_ok(I, P, budget): P2 holds, P is valid, and no valid walk is shorter (exact solver of zz_core).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GP = os.path.normpath(os.path.join(HERE, "..", "general-peeling"))
KH = os.path.normpath(os.path.join(HERE, "..", "k5-hunt"))
for p in (GP, KH):
    if p not in sys.path:
        sys.path.insert(0, p)
import gp_core  # noqa: E402  (puts checks/, min-formula/, k4-proof/ on the path)
from gp_core import analyse, classes, T_atom  # noqa: E402
from zz_core import Budget, ClaimFail, Inst, bits  # noqa: E402
import kh_core  # noqa: E402
from zz_proof import Walk  # noqa: E402

BUDGET = 60_000


def shortest_ok(I, P, budget=BUDGET):
    """True iff P2 holds, P is a valid walk and no valid walk is shorter.  Budget exceptions propagate."""
    if not I.p2():
        return False
    if not I.is_valid_walk(P, I.label_of(P)):
        return False
    return I.shortest_walk(bound=len(P) - 1, budget=budget) is None


def col3(I, P, far=6):
    """Column mode with three pairwise far middle rows: ER(t1,t2) & ER(t1,t3) & ER(t2,t3) & T(t1) & T(t2) & T(t3) minus
    up of one element per class of A_P left inside.  Returns the least element count, or None."""
    W = Walk(I, P)
    A, B = list(W.A), list(W.B)
    pos = W.pos
    clA, clB = classes(I, A), classes(I, B)
    if len(clA) <= 3 or len(clB) <= 3 or len(A) < 4:
        return None
    res = analyse(I, P)
    ls, rs = res["l*"], res["r*"]
    middle = [t for t in B if all(ls < p < rs for p in W.Pos(t))]
    middle.sort(key=lambda t: pos[t])
    best = None
    n = len(middle)
    if n > 40:
        middle = middle[:: max(1, n // 40)]
        n = len(middle)
    ER = {}
    for i in range(n):
        for j in range(i + 1, n):
            if abs(pos[middle[i]] - pos[middle[j]]) >= far:
                ER[(i, j)] = I.ER(middle[i], middle[j])
    Tt = [T_atom(I, t) for t in middle]
    for (i, j), e1 in ER.items():
        for k in range(j + 1, n):
            if (i, k) not in ER or (j, k) not in ER:
                continue
            D = e1 & ER[(i, k)] & ER[(j, k)] & Tt[i] & Tt[j] & Tt[k]
            inside = [a for a in A if D >> a & 1]
            kk = 3 + len(classes(I, inside))
            if best is None or kk < best:
                best = kk
    return best


def frame(I, P, with_col3=True):
    res = analyse(I, P)
    if res.get("mode") == "small":
        res["best"] = res["k"]
        return res["best"], res
    best = res["primal_best"]
    if with_col3 and best > 8:
        c3 = col3(I, P)
        res["col3_best"] = c3
        if c3 is not None and c3 < best:
            best = c3
    res["best"] = best
    return best, res


def fe(I, P, with_col3=True):
    b1, r1 = frame(I, P, with_col3)
    b2, r2 = frame(I.reversed_instance(), P, with_col3)
    return max(b1, b2), min(b1, b2), r1, r2


def score_detail(r):
    """Secondary score of one frame: sum of the three modes (gradient for the search)."""
    if r.get("mode") == "small":
        return r["k"]
    cb = r["col_best"][0] if r.get("col_best") else 30
    return min(cb, 30) + min(r.get("row_k", 30), 30) + min(r.get("rowx_best", 30), 30)


class ArticleTester(kh_core.Tester):
    """Atoms of the article: dn x, Q - up x, dn x - [x], FR(x, y), ER(x, y) (x = y allowed)."""

    def single_atoms(self, x):
        I = self.I
        ALL = I.ALL
        return [I.DN[x], ALL & ~I.UP[x], I.DSTR[x], I.FR(x, x), I.ER(x, x)]


def least_k(I, kmax=5, atoms="article", budget=400000):
    T = ArticleTester(I, budget) if atoms == "article" else kh_core.Tester(I, budget)
    reps = kh_core.all_reps(T)
    k, _ = T.least(reps, kmax, stop_at=1)
    return k, len(reps), len(T.front)


def save_instance(I, P, path, **extra):
    o = dict(m=I.m, UP=[hex(x) for x in I.UP], edges=sorted([list(e) for e in I.edges]), u=I.u, v=I.v, P=list(P),
             names=I.names)
    o.update(extra)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(o, fh)


def load_instance(path):
    o = json.load(open(path, encoding="utf-8"))
    up = [int(x, 16) if isinstance(x, str) else x for x in o["UP"]]
    vv = o["v"] if isinstance(o["v"], int) else o["P"][-1]  # early files stored the frame values under "v"
    I = Inst(o["m"], up, [tuple(e) for e in o["edges"]], o["u"], vv, o.get("names"))
    return I, o["P"], o
