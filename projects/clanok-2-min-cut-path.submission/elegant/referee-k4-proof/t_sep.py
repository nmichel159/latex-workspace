"""Brute-force tests of k5-hunt.md Section 1 (Lemmas 1.1, 1.2, 1.3) and of k4-proof.md Lemma 3, on small random instances with P2.

Own code: closures (U, L) of all valid walks by an exhaustive search over states (element, label, U, Dn) without dominance; atoms
computed from def:pa-atoms and from S(x) = dn x - [x], T(x) = Q - (up x - [x]); lattices closed by brute force.
Checked:
  1.1  for a family G of down-sets: (exists D in L(G) with u in D, v notin D, u-v connected in G_D)
       iff (exists a valid walk W whose every pair (maximal low, minimal high) is separated by some g in G);
  1.2  the same with W restricted to the Pareto-minimal closures; kh_core.frontier returns exactly these;
  1.3  least k over all of Q (brute force over the lattices of the atoms on X) = least k over kh_core.all_reps (Tester.works);
       also Tester.works(X) = brute force for every X with |X| <= KMAX;
  L3   for a shortest walk P and a family G: (exists D in L(G) with B_P in D, D cap A_P empty) iff every cell (b, a) is covered.
Usage: t_sep.py SEED SECONDS LOG [KMAX=2]
"""
import itertools
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rk_core import random_general, bits, WalkInfo, ELEG  # noqa: E402

sys.path.insert(0, os.path.join(ELEG, "k5-hunt"))
import kh_core  # noqa: E402

STATS = {}
FAIL = []


def bump(k, n=1):
    STATS[k] = STATS.get(k, 0) + n


def own_meets(I):
    m = I.m
    MB = [0] * m
    MA = [0] * m
    for x in range(m):
        for y in range(m):
            for z in range(m):
                if (z, x) in I.edges and (z, y) in I.edges:
                    MB[x] |= 1 << y
                if (x, z) in I.edges and (y, z) in I.edges:
                    MA[x] |= 1 << y
    return MA, MB


def own_atoms(I, X, MA, MB):
    ALL = I.ALL
    up = lambda S: I.up(S)
    dn = lambda S: I.dn(S)
    out = []
    for x in X:
        out += [I.DN[x], ALL & ~I.UP[x], I.DN[x] & ~I.CL[x], ALL & ~(I.UP[x] & ~I.CL[x])]
        out.append(ALL & ~up(ALL & ~(MB[x] | (I.DN[x] & ~I.CL[x]))))   # EP
    for x, y in itertools.combinations_with_replacement(X, 2):
        out.append(dn(ALL & ~(MA[x] | MA[y] | I.UP[x] | I.UP[y])))       # FR
        out.append(ALL & ~up(ALL & ~(MB[x] | MB[y] | I.DN[x] | I.DN[y])))  # ER
    return out


def closure(G, cap=20000):
    L = set(G)
    frontier = list(L)
    while frontier:
        new = []
        cur = list(L)
        for a in frontier:
            for b in cur:
                for c in (a | b, a & b):
                    if c not in L:
                        L.add(c)
                        new.append(c)
                        if len(L) > cap:
                            raise OverflowError
        frontier = new
    return L


def all_closures(I, cap=300000):
    """All (U, Dn) of valid walks from u that end at v (first arrival)."""
    start = (2 * I.u, 0, I.DN[I.u])
    seen = {start}
    stack = [start]
    finals = set()
    while stack:
        st, U, Dn = stack.pop()
        x, hi = st >> 1, st & 1
        if st == 2 * I.v + 1:
            finals.add((U, Dn))
            continue
        if hi:
            nxt = [(2 * y, U, Dn | I.DN[y]) for y in bits(I.LO[x]) if not (U >> y & 1)]
        else:
            nxt = [(2 * y + 1, U | I.UP[y], Dn) for y in bits(I.HI[x]) if not (Dn >> y & 1)]
        for s in nxt:
            if s not in seen:
                seen.add(s)
                stack.append(s)
                if len(seen) > cap:
                    raise OverflowError
    return finals


def pareto(F):
    return {p for p in F if not any(q != p and q[0] & ~p[0] == 0 and q[1] & ~p[1] == 0 for q in F)}


def cond(I, pair, G):
    U, Dn = pair
    maxl = [x for x in bits(Dn) if I.USTR[x] & Dn == 0]
    minh = [x for x in bits(U) if I.DSTR[x] & U == 0]
    return all(any(g >> l & 1 and not g >> h & 1 for g in G) for l in maxl for h in minh)


def connecting(I, L):
    for D in L:
        if D >> I.u & 1 and not D >> I.v & 1 and I.connected_in_GD(D):
            return True
    return False


def random_downsets(I, rng, k):
    out = []
    for _ in range(k):
        S = 0
        for x in range(I.m):
            if rng.random() < 0.3:
                S |= 1 << x
        out.append(I.dn(S))
    return out


def main():
    seed, secs, log = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
    kmax = int(sys.argv[4]) if len(sys.argv) > 4 else 2
    rng = random.Random(seed)
    t0 = time.time()
    while time.time() - t0 < secs:
        I = random_general(rng, k=rng.randint(3, 6), pedge=rng.choice([0.3, 0.5]), pdag=rng.choice([0.2, 0.4]))
        if not I.p2() or I.m > 16:
            bump("skip")
            continue
        try:
            F = all_closures(I)
        except OverflowError:
            bump("closure_cap")
            continue
        if not F:
            bump("no_instance")
            continue
        bump("instances")
        PF = pareto(F)
        # 1.2: kh_core.frontier
        front, _ = kh_core.frontier(I)
        if set(front) != PF:
            FAIL.append(("frontier differs", len(front), len(PF)))
            bump("1.2:FRONTIER_DIFF")
        else:
            bump("1.2:frontier_equal")
        MA, MB = own_meets(I)
        if MA != I.MA or MB != I.MB:
            bump("MEETS_DIFF")
        # 1.1 with random families and with atom families
        fams = [random_downsets(I, rng, rng.randint(1, 4)) for _ in range(3)]
        for _ in range(3):
            X = rng.sample(range(I.m), rng.randint(1, 2))
            fams.append(own_atoms(I, X, MA, MB))
        for G in fams:
            try:
                L = closure(G)
            except OverflowError:
                bump("lattice_cap")
                continue
            lhs = connecting(I, L)
            rhs_all = any(cond(I, p, G) for p in F)
            rhs_par = any(cond(I, p, G) for p in PF)
            bump("1.1:families")
            bump("1.1:yes" if lhs else "1.1:no")
            if lhs != rhs_all:
                FAIL.append(("1.1", lhs, rhs_all))
                bump("1.1:FAIL")
            if rhs_all != rhs_par:
                FAIL.append(("1.2", rhs_all, rhs_par))
                bump("1.2:FAIL")
        # Lemma 3 on a shortest walk
        S = I.shortest_walk()
        WI = WalkInfo(I, S)
        for G in fams:
            try:
                L = closure(G)
            except OverflowError:
                continue
            lhs = any((D & WI.Bm) == WI.Bm and (D & WI.Am) == 0 for D in L)
            rhs = all(any(g >> b & 1 and not g >> a & 1 for g in G) for b in WI.B for a in WI.A)
            bump("L3:families")
            if lhs != rhs:
                FAIL.append(("L3", lhs, rhs))
                bump("L3:FAIL")
        # 1.3: Tester vs brute force, least k
        T = kh_core.Tester(I)
        reps = kh_core.all_reps(T)
        least_bf = None
        least_rep = None
        for k in range(1, kmax + 1):
            for X in itertools.combinations(range(I.m), k):
                try:
                    L = closure(own_atoms(I, X, MA, MB))
                except OverflowError:
                    bump("lattice_cap")
                    continue
                bf = connecting(I, L)
                tw = T.works(X)
                bump("1.3:sets")
                if bf != tw:
                    FAIL.append(("works", X, bf, tw))
                    bump("1.3:WORKS_DIFF")
                if bf and least_bf is None:
                    least_bf = k
            if least_rep is None and any(T.works(X) for X in itertools.combinations(reps, k)):
                least_rep = k
        if least_bf != least_rep:
            FAIL.append(("least k", least_bf, least_rep))
            bump("1.3:LEAST_DIFF")
        else:
            bump("1.3:least_equal_%s" % least_bf)
    with open(log, "w", encoding="utf-8") as fh:
        fh.write("seed %d secs %.0f kmax %d\n" % (seed, secs, kmax))
        for k in sorted(STATS):
            fh.write("%s %d\n" % (k, STATS[k]))
        fh.write("failures %d\n" % len(FAIL))
        for f in FAIL[:20]:
            fh.write(repr(f) + "\n")
    print(open(log).read())


if __name__ == "__main__":
    main()
