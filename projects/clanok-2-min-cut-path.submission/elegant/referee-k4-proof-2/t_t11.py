"""Test of Theorem 11 (k4-proof.md Section 17) on the real instance.

Designs: non-pure block matrices from k4-proof/tstrict2.repair (strict cells block Lemma-4 shortcuts; env TARGET or MATCH
selects the solver's adversaries), realised by k4-proof/real.realize; kept: P2, planted walk shortest (exact solver),
tie-free, block.  Own implementation of the procedure on the real instance (order, meets from Inst):
  - at every blocker step, EVERY admissible pair of chains (column chain from y_S to y_T, row chain from h_S to h_T, middle
    elements at active-index distance >= 2) is checked: consecutive chain elements must meet (Lemma 5 + P2) and some chain
    row must be strictly below some chain column (else Lemma 4 would give a shorter walk: refutation);
  - the blockers must form an induced matching of the strict graph;
  - the final set (rows mode: FR(e_y, e_y') | S(e_y) | S(e_y') | S(e_yk) ... | dn f ...; columns mode dual) must be a
    down-set containing B_P and missing A_P; its number of distinct elements is compared with 8 + t and 8 + 2t.
Usage: t_t11.py SEED SECONDS NMIN NMAX ADV LOG     ADV in target, match, plain
"""
import itertools
import os
import random
import sys
import time

from r2_core import WI, separates, S_atom, T_atom, Budget


def chains(idx, a, b, act):
    """Chains from a to b in the active order act (list of indices); idx maps index -> active rank."""
    if a == b:
        return [(a,)]
    if abs(idx[a] - idx[b]) >= 2:
        return [(a, b)]
    return [(a, c, b) for c in act if abs(idx[c] - idx[a]) >= 2 and abs(idx[c] - idx[b]) >= 2]


def run(I, wi, st, rng):
    A, B = wi.A, wi.B
    n, m = len(B), len(A)
    lt = [[I.lt(B[i], A[j]) for j in range(m)] for i in range(n)]
    Cc = [[bool(I.MA[A[j]] >> B[i] & 1) for j in range(m)] for i in range(n)]    # f_i in C(e_j)
    Cpc = [[bool(I.MB[B[i]] >> A[j] & 1) for j in range(m)] for i in range(n)]   # e_j in C'(f_i)
    rC = [[Cc[i][j] and not lt[i][j] for j in range(m)] for i in range(n)]
    rCp = [[Cpc[i][j] and not lt[i][j] for j in range(m)] for i in range(n)]
    actR, actC = set(range(n)), set(range(m))
    lr, hr, lc, hc = 0, n - 1, 0, m - 1
    blockers = []
    last = None
    while True:
        R = [i for i in range(lr, hr + 1) if i in actR]
        C = [j for j in range(lc, hc + 1) if j in actC]
        if len(R) < 7 or len(C) < 7:
            break
        last = (R, C)
        fi, fi2, ej, ej2 = R[0], R[-1], C[0], C[-1]
        iR, iC = R[1:-1], C[1:-1]
        if not any(rC[fi][y] for y in iC):
            lr = fi + 1
            continue
        if not any(rC[fi2][y] for y in iC):
            hr = fi2 - 1
            continue
        if not any(rCp[h][ej] for h in iR):
            lc = ej + 1
            continue
        if not any(rCp[h][ej2] for h in iR):
            hc = ej2 - 1
            continue
        # blocker step: check every admissible chain pair
        rkC = {j: k for k, j in enumerate(C)}
        rkR = {i: k for k, i in enumerate(R)}
        ySs = [y for y in iC if rC[fi][y]]
        yTs = [y for y in iC if rC[fi2][y]]
        hSs = [h for h in iR if rCp[h][ej]]
        hTs = [h for h in iR if rCp[h][ej2]]
        colch = [c for ys in ySs for yt in yTs for c in chains(rkC, ys, yt, iC)]
        rowch = [c for hs in hSs for ht in hTs for c in chains(rkR, hs, ht, iR)]
        if not colch or not rowch:
            st["NOCHAIN"] = st.get("NOCHAIN", 0) + 1
            return
        for c in colch:
            for k in range(len(c) - 1):
                if not (I.MA[A[c[k]]] >> A[c[k + 1]] & 1):
                    st["MEET_FAIL"] = st.get("MEET_FAIL", 0) + 1
        for c in rowch:
            for k in range(len(c) - 1):
                if not (I.MB[B[c[k]]] >> B[c[k + 1]] & 1):
                    st["MEET_FAIL"] = st.get("MEET_FAIL", 0) + 1
        crosses = None
        npairs = 0
        for cc in colch:
            for rc in rowch:
                npairs += 1
                x = [(h, y) for h in rc for y in cc if lt[h][y]]
                if not x:
                    st["LEMMA4_REFUTED"] = st.get("LEMMA4_REFUTED", 0) + 1
                    return
                if crosses is None:
                    crosses = x
        st["chainpairs"] = st.get("chainpairs", 0) + npairs
        h, y = rng.choice(crosses)
        blockers.append((h, y))
        for i in list(actR):
            if lt[i][y]:
                actR.discard(i)
        for j in list(actC):
            if lt[h][j]:
                actC.discard(j)
    t = len(blockers)
    st["t%d" % t] = st.get("t%d" % t, 0) + 1
    # induced matching
    for k, (hk, yk) in enumerate(blockers):
        for l, (hl, yl) in enumerate(blockers):
            if (k == l) != lt[hk][yl]:
                st["NOT_INDUCED"] = st.get("NOT_INDUCED", 0) + 1
    if last is None:
        st["trivial"] = st.get("trivial", 0) + 1
        return
    R = [i for i in range(lr, hr + 1) if i in actR]
    C = [j for j in range(lc, hc + 1) if j in actC]
    R0, C0 = last
    if len(R) <= 6:
        y, y2 = C0[1], C0[4]
        if wi.pos[A[y2]] - wi.pos[A[y]] < 6:
            st["NOTFAR"] = st.get("NOTFAR", 0) + 1
        D = I.FR(A[y], A[y2]) | S_atom(I, A[y]) | S_atom(I, A[y2])
        for (_, yk) in blockers:
            D |= S_atom(I, A[yk])
        for i in R:
            D |= I.DN[B[i]]
        els = {("e", y), ("e", y2)} | {("e", yk) for _, yk in blockers} | {("f", i) for i in R}
        mode = "rows"
    else:
        h, h2 = R0[1], R0[4]
        if wi.pos[B[h2]] - wi.pos[B[h]] < 6:
            st["NOTFAR"] = st.get("NOTFAR", 0) + 1
        D = I.ER(B[h], B[h2]) & T_atom(I, B[h]) & T_atom(I, B[h2])
        for (hk, _) in blockers:
            D &= T_atom(I, B[hk])
        for j in C:
            D &= I.ALL & ~I.UP[A[j]]
        els = {("f", h), ("f", h2)} | {("f", hk) for hk, _ in blockers} | {("e", j) for j in C}
        mode = "cols"
    ok = separates(I, wi, D)
    st["cover_ok_" + mode if ok else "COVER_WRONG"] = st.get("cover_ok_" + mode if ok else "COVER_WRONG", 0) + 1
    k = len(els)
    if k > 8 + t:
        st["OVER_8+t"] = st.get("OVER_8+t", 0) + 1
    st["maxk"] = max(st.get("maxk", 0), k)
    st["max_t"] = max(st.get("max_t", 0), t)


def main():
    seed, secs, nmin, nmax, adv, log = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6]
    if adv == "target":
        os.environ["TARGET"] = "1"
    elif adv == "match":
        os.environ["MATCH"] = "1"
    from real import realize
    from tstrict2 import repair
    rng = random.Random(seed)
    f = open(log, "w", encoding="utf-8")
    st = {}
    t0 = time.time()
    while time.time() - t0 < secs:
        n, m = rng.randint(nmin, nmax), rng.randint(nmin, nmax)
        pa = rng.uniform(0.2, 0.8)
        cell = []
        for i in range(n):
            row = []
            for j in range(m):
                x = rng.random()
                c = "AB" if x < 0.1 else ("A" if x < 0.1 + 0.9 * pa else "B")
                if adv != "match" and rng.random() < 0.05:
                    c = "s" + c
                row.append(c)
            cell.append(row)
        rows = [2 * i + 2 for i in range(n)]
        cols = [2 * n + 3 + 2 * j for j in range(m)]
        if not repair(cell, rows, cols, rng, 0.7, 4):
            st["norepair"] = st.get("norepair", 0) + 1
            continue
        d = realize(cell)
        I, P = d.build()
        if not I.p2():
            st["nop2"] = st.get("nop2", 0) + 1
            continue
        try:
            if I.shortest_walk(bound=len(P) - 1, budget=300000) is not None:
                st["notshort"] = st.get("notshort", 0) + 1
                continue
        except Budget:
            st["budget"] = st.get("budget", 0) + 1
            continue
        wi = WI(I, P)
        if wi.orient() != "BA" or not wi.tie_free() or not wi.distinct:
            st["shape"] = st.get("shape", 0) + 1
            continue
        st["short"] = st.get("short", 0) + 1
        if not wi.pure():
            st["nonpure"] = st.get("nonpure", 0) + 1
        run(I, wi, st, rng)
        if any(k in st for k in ("LEMMA4_REFUTED", "COVER_WRONG", "NOT_INDUCED", "MEET_FAIL", "NOCHAIN", "NOTFAR")) and not st.get("_printed"):
            st["_printed"] = 1
            print("FAILURE", sorted(st.items()), d.to_json(), file=f, flush=True)
    print("%s %d..%d %.0f s stats %s" % (adv, nmin, nmax, time.time() - t0, sorted(st.items())), file=f, flush=True)


if __name__ == "__main__":
    main()
