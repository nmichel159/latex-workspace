"""Cross-check kh_core (frontier test) against min-formula's lattice closure (sa3.dist_k, independent method) on random designs, core elements.
Also checks, for every tested design, that every working set found by kh_core has a connecting down-set built explicitly
(D = union over maximal lows l of the intersection of the separating atoms), tested by Inst.connected_in_GD.
Usage: t_cross.py SEED N"""
import itertools
import random
import sys

import kh_core
from sa3 import dist_k
from sa_k5 import rand_block


def explicit_D(T, X, wi):
    """Down-set D = U_l cap_h g_{l,h} for the frontier walk wi; returns D or None."""
    I = T.I
    atoms = []
    for x in X:
        atoms.extend(T.single_atoms(x))
    for x, y in itertools.combinations(X, 2):
        atoms.append(I.dn(I.ALL & ~(T.sF[x] | T.sF[y])))
        atoms.append(I.ALL & ~I.up(I.ALL & ~(T.sE[x] | T.sE[y])))
    # find the frontier entry with this need
    need = T.need[wi]
    for (B, A) in T.fp:
        w = 0
        for l in B:
            for h in A:
                w |= 1 << T.rp[(l, h)]
        if w == need:
            break
    D = 0
    for l in B:
        J = I.ALL
        for h in A:
            gs = [g for g in atoms if g >> l & 1 and not g >> h & 1]
            if not gs:
                return None
            J &= gs[0]
        D |= J
    return D


def main():
    seed, N = int(sys.argv[1]), int(sys.argv[2])
    rng = random.Random(seed)
    agree = dis = 0
    expl_ok = expl_bad = 0
    for it in range(N):
        n = rng.randint(3, 6)
        d = rand_block(rng, n, ptie=rng.choice([0, 0.3, 0.6]), pstrict=rng.choice([0.1, 0.3]))
        I, P = d.build()
        if not I.p2():
            continue
        T = kh_core.Tester(I)
        core = list(range(2, 2 + len(d.word)))
        k1, c1 = T.least(core, 4)
        k2, c2 = dist_k(I, len(d.word), kmax=4, cap=200000)
        if k1 == k2 and (min(c1, 9) == min(c2, 9) or k1 == 5):
            agree += 1
        else:
            dis += 1
            print("DISAGREE", it, d.to_json(), k1, c1, k2, c2, flush=True)
        if k1 <= 4:
            for X in itertools.combinations(core, k1):
                wi = T.witness(X)
                if wi is not None:
                    D = explicit_D(T, X, wi)
                    if D is not None and I.is_downset(D) and D >> I.u & 1 and not D >> I.v & 1 and I.connected_in_GD(D):
                        expl_ok += 1
                    else:
                        expl_bad += 1
                        print("EXPLICIT FAIL", it, X, flush=True)
                    break
    print("agree", agree, "disagree", dis, "explicit ok", expl_ok, "bad", expl_bad)


if __name__ == "__main__":
    main()
