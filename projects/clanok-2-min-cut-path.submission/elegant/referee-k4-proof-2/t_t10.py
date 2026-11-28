"""Test of Lemma 9 and Theorem 10 (k4-proof.md Section 15) on the real instance.

Designs: pure block matrices with Lemma-4 shortcuts removed by contact deletion (k4-proof/tstrict2.repair, pfix = 0), realised
by k4-proof/real.realize (word F^n E^m), then ties at index distance <= W; mode 'post': full repair first (as the solver
did); mode 'pre': only a partial repair (0-40 steps), so shortness may depend on a tie.  Kept: P2, planted walk
shortest (exact solver), block, pure.  Own checks on the real instance (meets from Inst.MA/MB, order from Inst):
  - Lemma 9 on EVERY sub-block [i, i'] x [j, j'] with at least L rows and L columns (L from the real tie span);
  - the peeling of Theorem 10 and its set (FR(e_y, e_y') | dn f ... or ER(f_h, f_h') & nup e ...) as a real down-set.
Usage: t_t10.py SEED SECONDS NMIN NMAX W MODE LOG
"""
import json
import random
import sys
import time

from r2_core import WI, separates, Budget


def lemma9_all(I, wi, w):
    A, B = wi.A, wi.B
    n, m = len(B), len(A)
    wp = max(w, 1)
    L = 2 * w + 3 * wp + 4
    C = [[bool(I.MA[A[y]] >> B[i] & 1) for y in range(m)] for i in range(n)]   # f_i in C(e_y)
    Cp = [[bool(I.MB[B[h]] >> A[j] & 1) for j in range(m)] for h in range(n)]  # e_j in C'(f_h)
    cnt = bad = 0
    for i in range(n):
        for i2 in range(i + L - 1, n):
            H = range(i + w + 1, i2 - w)
            for j in range(m):
                for j2 in range(j + L - 1, m):
                    Y = range(j + w + 1, j2 - w)
                    cnt += 1
                    S = not any(C[i][y] for y in Y)
                    T = not any(C[i2][y] for y in Y)
                    S2 = not any(Cp[h][j] for h in H)
                    T2 = not any(Cp[h][j2] for h in H)
                    if not (S or T or S2 or T2):
                        bad += 1
    return cnt, bad, L, C, Cp


def peel10(I, wi, w, L, C, Cp):
    A, B = wi.A, wi.B
    n, m = len(B), len(A)
    if min(n, m) <= L + 1:
        return None, "trivial"
    i, i2, j, j2 = 0, n - 1, 0, m - 1
    while i2 - i + 1 >= L and j2 - j + 1 >= L:
        Y = range(j + w + 1, j2 - w)
        H = range(i + w + 1, i2 - w)
        if not any(C[i][y] for y in Y):
            i += 1
        elif not any(C[i2][y] for y in Y):
            i2 -= 1
        elif not any(Cp[h][j] for h in H):
            j += 1
        elif not any(Cp[h][j2] for h in H):
            j2 -= 1
        else:
            return None, "FAIL"
    if i2 - i + 1 == L - 1:
        y, y2 = j + w + 1, j + w + 4
        assert wi.pos[A[y2]] - wi.pos[A[y]] >= 6
        D = I.FR(A[y], A[y2])
        for h in range(i, i2 + 1):
            D |= I.DN[B[h]]
        return (D, 2 + (i2 - i + 1)), "rows"
    h, h2 = i + w + 1, i + w + 4
    assert wi.pos[B[h2]] - wi.pos[B[h]] >= 6
    D = I.ER(B[h], B[h2])
    for y in range(j, j2 + 1):
        D &= I.ALL & ~I.UP[A[y]]
    return (D, 2 + (j2 - j + 1)), "cols"


def make(rng, n, m, W, mode):
    from real import realize
    from tstrict2 import repair
    pa = rng.uniform(0.3, 0.7)
    cell = [[("AB" if x < 0.1 else ("A" if x < 0.1 + 0.9 * pa else "B")) for x in [rng.random() for _ in range(m)]]
            for _ in range(n)]
    rows = [2 * i + 2 for i in range(n)]
    cols = [2 * n + 3 + 2 * j for j in range(m)]
    if mode == "post":
        if not repair(cell, rows, cols, rng, 0.0, 3, maxit=800):
            return None
    else:
        repair(cell, rows, cols, rng, 0.0, 3, maxit=rng.randint(0, 40))
    d = realize(cell)
    for _ in range(rng.randint(1, 5)):
        if W == 0:
            break
        if rng.random() < 0.5:
            p = rng.randrange(n - 1)
            q = min(n - 1, p + rng.randint(1, W))
            d.tie(p, q)
        else:
            p = rng.randrange(m - 1)
            q = min(m - 1, p + rng.randint(1, W))
            d.tie(n + p, n + q)
    return d


def main():
    seed, secs, nmin, nmax, W, mode, log = (int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]),
                                            int(sys.argv[5]), sys.argv[6], sys.argv[7])
    rng = random.Random(seed)
    f = open(log, "w", encoding="utf-8")
    st = {}
    t0 = time.time()

    def inc(k, v=1):
        st[k] = st.get(k, 0) + v

    while time.time() - t0 < secs:
        n, m = rng.randint(nmin, nmax), rng.randint(nmin, nmax)
        d = make(rng, n, m, W, mode)
        if d is None:
            inc("norepair")
            continue
        I, P = d.build()
        if not I.p2():
            inc("nop2")
            continue
        try:
            if I.shortest_walk(bound=len(P) - 1, budget=300000) is not None:
                inc("notshort")
                continue
        except Budget:
            inc("budget")
            continue
        wi = WI(I, P)
        if wi.orient() != "BA" or not wi.pure() or not wi.distinct:
            inc("shape")
            continue
        w = wi.tie_span()
        inc("short_w%d" % w)
        cnt, bad, L, C, Cp = lemma9_all(I, wi, w)
        inc("subblocks", cnt)
        if bad:
            inc("LEMMA9_FAIL")
            print("LEMMA9 FAIL", bad, json.dumps(d.to_json()), file=f, flush=True)
        res, how = peel10(I, wi, w, L, C, Cp)
        inc("peel_" + how)
        if res is not None:
            D, k = res
            ok = separates(I, wi, D)
            inc("cover_ok" if ok else "COVER_WRONG")
            inc("maxk_%d" % k, 0)
            if not ok:
                print("COVER WRONG", json.dumps(d.to_json()), file=f, flush=True)
    print("%s W=%d %d..%d %.0f s stats %s" % (mode, W, nmin, nmax, time.time() - t0, sorted(st.items())), file=f, flush=True)


if __name__ == "__main__":
    main()
