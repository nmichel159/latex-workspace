"""Tests of the statements of sec4-v2.tex and prelim-v2.tex. Usage: run_v2.py SEED COUNT

For every random instance with c(u,v) = 2 and at most 13 vertices (the generators of core.py), with a flow of
value two changed along random cycles of D and a random admissible numbering of the layers:
 V1  lem:residual: A (u in A, v not in A) has |delta(A)| = 2 iff no arc of D leads out of A; then both edges
     of delta(A) are in H and leave A                                          (all subsets A)
 V2  lem:layers (i), (ii)                                                      (all minimum sides)
 V3  def:squares: delta(A_{j-1}) and delta(A_j) disjoint  <=>  two edges of H enter X_j (old proposal)
     <=>  the piece is a square of the article (components of G - F, F = union of all minimum cuts,
     square = contains u or v or entered by two edges of F)
 V4  the heads of delta(A_{j-1}) and the tails of delta(A_j) lie in the square X_j
 V5  running time: X_j (0<j<t) is a square iff exactly two edges have their end of the larger index in X_j;
     the end of the smaller index of an edge between layers is its tail
 V6  lem:zz-sides(b) for c = 2: every Y in V-{u,v} with |delta(Y)| <= 2 and every minimum side A: k <= 1, and
     k = 1 gives the minimum sides A-Y and A+Y                                  (all subsets Y)
 V7  lem:terminals: entry x, exit y of a square, x != y: c(x,y) >= 3
 V8  lem:criterion for up to 400 u-v paths R, with alpha_j, beta_j read from R
 V9  thm:characterization against brute-force cp
 V10 the algorithm of core.py (= alg:cut-two) against brute force and against checks/algorithm.py (article):
     same cp when no pair is recorded; in DC the same square vertex sets as the article's squares
"""
import json
import os
import random
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
CHECKS = os.path.abspath(os.path.join(HERE, '..', '..', 'checks'))
sys.path.append(CHECKS)

from core import (make_layers, sample_instance, ek, edges_of, connected, bfs, simple_paths, path_edges, flow,
                  brute_cp, residual_out, solve, in_dc)
from run_lemmas import delta, all_min_sides, alpha_beta
import algorithm as art_alg  # read-only import of the article's reference implementation
from mcp import Gr


def check(adj, u, v, rng, st):
    n = len(adj)
    val, L = make_layers(adj, u, v, rng, shuffle_order=True, cycles=rng.randint(0, 3))
    assert val == 2
    H = L.H
    out = residual_out(adj, H)
    others = [x for x in range(n) if x not in (u, v)]
    subsets = []
    for r in range(1 << len(others)):
        subsets.append({others[i] for i in range(len(others)) if r >> i & 1})
    # V1
    sides = []
    for Y in subsets:
        A = Y | {u}
        closed = all(y in A for x in A for y in out[x])
        dA = delta(adj, A)
        assert closed == (len(dA) == 2), "V1"
        if closed:
            for a, b in dA:
                t, h = H[ek(a, b)]
                assert t in A and h not in A, "V1 leave"
            sides.append(frozenset(A))
    st['V1'] += 1
    # V2
    t = L.t
    assert t >= 1 and u in L.comps[0] and v in L.comps[t], "V2 i"
    Aj = [frozenset()] + [frozenset(L.side(j)) for j in range(t + 1)]  # Aj[j+1] = A_j, Aj[0] = A_{-1}
    for j in range(t):
        assert Aj[j + 1] in sides, "V2 A_j"
    for c in L.comps:
        cs = set(c)
        assert all(connected(adj, c[0], y, allowed=cs) for y in c), "V2 connected"
        for a in sides:
            assert cs <= a or not (cs & a), "V2 split"
    # V3, V4, V5
    dl = [set(ek(*e) for e in delta(adj, Aj[j])) for j in range(t + 2)]  # dl[j+1] = delta(A_j)
    F = set()
    for a in sides:
        F |= {ek(*e) for e in delta(adj, a)}
    seen, pieces = set(), []
    for x in range(n):
        if x not in seen:
            dist, _ = bfs(adj, x, frozenset(F))
            pieces.append(frozenset(dist))
            seen |= set(dist)
    art_square = {}
    for P in pieces:
        ent = [e for e in F if (e[0] in P) != (e[1] in P) and H[e][1] in P]
        art_square[P] = (u in P) or (v in P) or len(ent) == 2
    assert set(pieces) == {frozenset(c) for c in L.comps}, "V3 pieces"
    for j in range(t + 1):
        Xj = frozenset(L.comps[j])
        sq = not (dl[j] & dl[j + 1])
        assert sq == L.is_square(j) == art_square[Xj], "V3 square"
        bigger = [e for e in edges_of(adj) if (e[0] in Xj) != (e[1] in Xj)
                  and L.cid[e[0] if e[0] not in Xj else e[1]] < j]
        if 0 < j < t:
            assert sq == (len(bigger) == 2), "V5 square count"
        if sq:
            st['squares'] += 1
            if j >= 1:
                heads = sorted(H[e][1] for e in dl[j])
                assert all(h in Xj for h in heads), "V4 heads"
                assert sorted(heads) == sorted(L.entries(j)[0]), "V4 entries"
            if j < t:
                tails = sorted(H[e][0] for e in dl[j + 1])
                assert all(x in Xj for x in tails), "V4 tails"
                assert sorted(tails) == sorted(L.exits(j)[0]), "V4 exits"
    for a, b in edges_of(adj):
        i, i2 = L.cid[a], L.cid[b]
        if i != i2:
            lo = a if i < i2 else b
            assert H[ek(a, b)][0] == lo, "V5 tail"
            for j in range(t):
                assert (ek(a, b) in dl[j + 1]) == (min(i, i2) <= j < max(i, i2)), "V5 span"
    st['layers'] += t + 1
    # V6
    smalls = [Y for Y in subsets if Y and len(delta(adj, Y)) <= 2]
    for Y in smalls:
        for A in sides:
            k = sum(1 for a, b in delta(adj, A) if a in Y or b in Y)
            assert k <= 1, "V6 k"
            if k == 1:
                assert len(delta(adj, A - Y)) == 2 and len(delta(adj, A | Y)) == 2, "V6 sides"
                st['V6_k1'] += 1
    st['V6_Y'] += len(smalls)
    # V7
    for j in L.squares():
        for x, _ in L.entries(j):
            for y, _ in L.exits(j):
                if x != y:
                    assert flow(adj, x, y, 3)[0] >= 3, "V7"
                    st['V7'] += 1
    # V8
    du, pu = bfs(adj, u)
    dv, _ = bfs(adj, v)
    d = du[v]
    cnt = 0
    for R in simple_paths(adj, u, v, n):
        cnt += 1
        if cnt > 400:
            break
        rem = frozenset(path_edges(R))
        conn = connected(adj, u, v, rem)
        crit = True
        for j in L.squares():
            al, be = alpha_beta(L, R, j)
            if not connected(adj, al, be, rem, set(L.comps[j])):
                crit = False
        assert conn == crit, ("V8", R)
        st['V8'] += 1
    # V9
    found = False
    for j in L.squares():
        X = set(L.comps[j])
        Xadj = [adj[i] & X if i in X else set() for i in range(n)]
        for (x, al) in L.entries(j):
            for (y, be) in L.exits(j):
                for p in (simple_paths(Xadj, x, y, len(X)) if x != y else [[x]]):
                    if du[x] + len(p) - 1 + dv[y] != d:
                        continue
                    if not connected(adj, al, be, frozenset(path_edges(p)), X):
                        found = True
    cp = brute_cp(adj, u, v)
    assert found == (cp == d), ("V9", found, cp, d)
    st['V9_yes' if found else 'V9_no'] += 1
    # V10
    res = solve(adj, u, v, rng=rng, shuffle_order=True, cycles=rng.randint(0, 3))
    g = Gr(n, edges_of(adj))
    art = art_alg.solve(g, u, v)
    dc = in_dc(adj)
    if res['outcome'] == 'found':
        assert cp == d, "V10 found"
    elif res['outcome'] == 'none':
        assert cp == d + 1, "V10 none"
    else:
        assert res['outcome'] == 'record' and not dc, "V10 record"
    if dc:
        assert res['outcome'] != 'record' and art['cp'] == res['value'] == cp, "V10 article"
        art_sq = {frozenset(x for x in range(n) if art['comp'][x] == p) for p in art['squares']}
        assert art_sq == {frozenset(L.comps[j]) for j in L.squares()}, "V10 squares"
        st['V10_dc'] += 1
    st['V10_' + res['outcome']] += 1
    st['n'] += 1


def worked_example():
    """ex:worked: G_1 and G_1' with the flow along the two paths of the text."""
    names = ['u', 'v'] + [str(i) for i in range(1, 10)]
    idx = {s: i for i, s in enumerate(names)}
    E = 'u1 u2 12 13 23 36 24 45 57 67 68 7v 8v'.split()
    out = {}
    for extra in ([], ['69', '79']):
        n = 10 if not extra else 11
        adj = [set() for _ in range(n)]
        for e in E + extra:
            a, b = idx[e[0]], idx[e[1]]
            adj[a].add(b)
            adj[b].add(a)
        u, v = idx['u'], idx['v']
        val, L = make_layers(adj, u, v)
        comps = [sorted(names[x] for x in c) for c in L.comps]
        squares = [comps[j] for j in L.squares()]
        out['G1' if not extra else "G1'"] = dict(layers=comps, squares=squares, cp=brute_cp(adj, u, v),
                                                 d=bfs(adj, u)[0][v], c=flow(adj, u, v, 9)[0])
    return out


def main():
    seed = int(sys.argv[1])
    count = int(sys.argv[2])
    rng = random.Random(seed)
    print(json.dumps(worked_example()))
    st = Counter()
    t0 = time.time()
    while st['n'] < count:
        s = sample_instance(rng, nmax=10)
        if s is None:
            continue
        g, adj, u, v = s
        if len(adj) > 13:
            continue
        try:
            check(adj, u, v, rng, st)
        except AssertionError as e:
            print("FAILURE", e)
            print(json.dumps(dict(n=len(adj), edges=edges_of(adj), u=u, v=v)))
            raise
        if st['n'] % 1000 == 0:
            print(st['n'], "done", round(time.time() - t0), "s", flush=True)
    print(json.dumps(dict(sorted(st.items()))))
    print("seconds", round(time.time() - t0))


if __name__ == '__main__':
    main()
