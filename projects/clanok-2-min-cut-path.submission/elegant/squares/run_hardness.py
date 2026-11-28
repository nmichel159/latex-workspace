"""Tests of sec3-v2.tex (the graph G_phi). Usage: run_hardness.py SEED COUNT

Random CNF formulas (1-4 variables, 1-4 clauses of 1-3 literals with repetitions; every variable occurs),
the synchronization paths in random order. For each G_phi:
 H1  2N + L vertices, N > m + 3, every occurrence vertex has two neighbours in K^u and two in K^v, connected
 H2  c(u,v) = c_0 (maximum flow)
 H3  the minimum sides are exactly the sets A_tau, distinct for distinct tau; they are enumerated
     independently of the lemma, as the closed sets of the residual digraph of a maximum flow
     (Picard-Queyranne), and for |V| <= 19 also by brute force over all sets
 H4  delta(A_tau) = rungs + for every occurrence vertex o the two edges to K^v if o in A_tau, else to K^u
 H5  delta(A_tau) contains a u-v path iff tau satisfies phi; the set W of the proof has no leaving edge in
     H_tau for every clause C_k without a true literal
 H6  d(u,v) = 2, diameter 3, d(w_1, z_1) = 3, c(w_1, z_1) = c_0 >= 4
 H7  PathInMinCut(G_phi, u, v) (over the enumerated minimum sides) = satisfiability of phi (brute force)
 H8  rem:zz-no-p2: a positive and a negative occurrence vertex of different variables have no common neighbour
"""
import itertools
import json
import os
import random
import sys
import time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import bfs, connected, flow, residual_out, tarjan, ek, edges_of


def random_formula(rng):
    while True:
        p = rng.randint(1, 4)
        m = rng.randint(1, 4)
        three = rng.random() < 0.3
        clauses = []
        for _ in range(m):
            size = 3 if three else rng.randint(1, 3)
            clauses.append([(rng.randrange(p), rng.random() < 0.5) for _ in range(size)])  # (var, negated)
        if {x for c in clauses for x, _ in c} == set(range(p)) and sum(map(len, clauses)) <= 10:
            return p, clauses


def build(p, clauses, rng):
    m = len(clauses)
    L = sum(map(len, clauses))
    c0 = (m + 1) + 2 * L
    N = c0 + 2
    names = []

    def new(name):
        names.append(name)
        return len(names) - 1

    Ku = [new('u%d' % k) for k in range(m + 1)] + [new('w1'), new('w2')]
    Ku += [new('fu%d' % i) for i in range(N - (m + 3))]
    Kv = [new('v%d' % k) for k in range(m + 1)] + [new('z1'), new('z2')]
    Kv += [new('fv%d' % i) for i in range(N - (m + 3))]
    occ = {}
    for k, c in enumerate(clauses, start=1):
        for j, lit in enumerate(c, start=1):
            occ[(k, j)] = new('o%d,%d' % (k, j))
    n = len(names)
    adj = [set() for _ in range(n)]

    def add(a, b):
        adj[a].add(b)
        adj[b].add(a)

    for K in (Ku, Kv):
        for a, b in itertools.combinations(K, 2):
            add(a, b)
    for k in range(m + 1):
        add(Ku[k], Kv[k])
    w1, w2, z1, z2 = Ku[m + 1], Ku[m + 2], Kv[m + 1], Kv[m + 2]
    pos = set()
    for (k, j), o in occ.items():
        var, neg = clauses[k - 1][j - 1]
        if not neg:
            pos.add(o)
            for x in (Kv[k - 1], Kv[k], w1, w2):
                add(o, x)
        else:
            for x in (Ku[k - 1], Ku[k], z1, z2):
                add(o, x)
    O = [[] for _ in range(p)]
    for (k, j), o in occ.items():
        O[clauses[k - 1][j - 1][0]].append(o)
    for Oi in O:
        rng.shuffle(Oi)
        for a, b in zip(Oi, Oi[1:]):
            add(a, b)
    return dict(adj=adj, n=n, m=m, L=L, c0=c0, N=N, Ku=Ku, Kv=Kv, occ=occ, O=O, pos=pos, u=Ku[0], v=Kv[m],
                w1=w1, z1=z1, clauses=clauses, p=p)


def delta(adj, A):
    return {ek(x, y) for x in A for y in adj[x] if y not in A}


def min_sides_pq(adj, u, v, c):
    """All minimum u-v sides as the closed sets of the residual digraph of a maximum flow."""
    val, H = flow(adj, u, v, 10 ** 9)
    assert val == c
    out = residual_out(adj, H)
    comps = tarjan(out)
    cid = {}
    for i, comp in enumerate(comps):
        for x in comp:
            cid[x] = i
    succ = [set() for _ in comps]
    for x in range(len(adj)):
        for y in out[x]:
            if cid[x] != cid[y]:
                succ[cid[x]].add(cid[y])
    cu, cv = cid[u], cid[v]
    free = [i for i in range(len(comps)) if i not in (cu, cv)]
    assert len(free) <= 16
    res = []
    for r in range(1 << len(free)):
        S = {cu} | {free[i] for i in range(len(free)) if r >> i & 1}
        if all(succ[i] <= S for i in S):
            res.append(frozenset(x for i in S for x in comps[i]))
    return res


def min_sides_brute(adj, u, v, c):
    others = [x for x in range(len(adj)) if x not in (u, v)]
    res = []
    for r in range(1 << len(others)):
        A = {u} | {others[i] for i in range(len(others)) if r >> i & 1}
        if len(delta(adj, A)) == c:
            res.append(frozenset(A))
    return res


def check(G, st):
    adj, n, u, v, c0, N, m = G['adj'], G['n'], G['u'], G['v'], G['c0'], G['N'], G['m']
    Ku, Kv, occ, O, pos, clauses, p = G['Ku'], G['Kv'], G['occ'], G['O'], G['pos'], G['clauses'], G['p']
    sKu, sKv = set(Ku), set(Kv)
    # H1
    assert n == 2 * N + G['L'] and N > m + 3, "H1 size"
    for o in occ.values():
        assert len(adj[o] & sKu) == 2 and len(adj[o] & sKv) == 2, "H1 degrees"
    assert len(bfs(adj, u)[0]) == n, "H1 connected"
    # H2
    c = flow(adj, u, v, 10 ** 9)[0]
    assert c == c0, "H2"
    # H3
    Atau = {}
    for tau in itertools.product([False, True], repeat=p):
        A = set(Ku)
        for i in range(p):
            if tau[i]:
                A |= set(O[i])
        Atau[tau] = frozenset(A)
    assert len(set(Atau.values())) == 2 ** p, "H3 distinct"
    sides = min_sides_pq(adj, u, v, c)
    assert set(sides) == set(Atau.values()), "H3 PQ"
    if n <= 19:
        assert set(min_sides_brute(adj, u, v, c)) == set(Atau.values()), "H3 brute"
        st['H3_brute'] += 1
    # H4, H5
    rungs = {ek(Ku[k], Kv[k]) for k in range(m + 1)}
    sat_any = False
    for tau, A in Atau.items():
        want = set(rungs)
        for o in occ.values():
            want |= {ek(o, x) for x in adj[o] & (sKv if o in A else sKu)}
        dA = delta(adj, A)
        assert dA == want, "H4"
        hadj = [set() for _ in range(n)]
        for a, b in dA:
            hadj[a].add(b)
            hadj[b].add(a)
        sat = all(any(tau[x] != neg for x, neg in cl) for cl in clauses)
        assert connected(hadj, u, v) == sat, "H5"
        sat_any = sat_any or sat
        true_occ = {o for (k, j), o in occ.items() if tau[clauses[k - 1][j - 1][0]] != clauses[k - 1][j - 1][1]}
        for k in range(1, m + 1):
            if not any(occ[(k, j)] in true_occ for j in range(1, len(clauses[k - 1]) + 1)):
                W = set()
                for i in range(k):
                    W |= {Ku[i], Kv[i]}
                W |= {occ[(i, j)] for (i, j) in occ if i < k and occ[(i, j)] in true_occ}
                assert all(y in W for x in W for y in hadj[x]), "H5 W"
                assert u in W and v not in W, "H5 W ends"
                st['H5_W'] += 1
        st['H5_sat' if sat else 'H5_unsat'] += 1
    # H6
    du = bfs(adj, u)[0]
    assert du[v] == 2, "H6 d(u,v)"
    diam = max(max(bfs(adj, x)[0].values()) for x in range(n))
    assert diam == 3, "H6 diameter"
    w1, z1 = G['w1'], G['z1']
    assert bfs(adj, w1)[0][z1] == 3, "H6 anchors"
    assert all(y in sKu or y in pos for y in adj[w1]), "H6 w1"
    assert all(y in sKv or (y in occ.values() and y not in pos) for y in adj[z1]), "H6 z1"
    assert flow(adj, w1, z1, 10 ** 9)[0] == c0 >= 4, "H6 c(w1,z1)"
    # H7
    path_in_min_cut = False
    for A in sides:
        dA = delta(adj, A)
        hadj = [set() for _ in range(n)]
        for a, b in dA:
            hadj[a].add(b)
            hadj[b].add(a)
        if connected(hadj, u, v):
            path_in_min_cut = True
    sat_brute = any(all(any(t[x] != neg for x, neg in cl) for cl in clauses)
                    for t in itertools.product([False, True], repeat=p))
    assert path_in_min_cut == sat_brute == sat_any, "H7"
    st['H7_yes' if sat_brute else 'H7_no'] += 1
    # H8
    var_of = {occ[(k, j)]: clauses[k - 1][j - 1][0] for (k, j) in occ}
    for a in pos:
        for b in occ.values():
            if b not in pos and var_of[a] != var_of[b]:
                assert not (adj[a] & adj[b]), "H8"
                st['H8'] += 1
    st['n'] += 1
    st['max_n'] = max(st['max_n'], n)


def main():
    seed = int(sys.argv[1])
    count = int(sys.argv[2])
    rng = random.Random(seed)
    st = Counter()
    t0 = time.time()
    while st['n'] < count:
        p, clauses = random_formula(rng)
        G = build(p, clauses, rng)
        try:
            check(G, st)
        except AssertionError as e:
            print("FAILURE", e, json.dumps(dict(p=p, clauses=clauses)))
            raise
        if st['n'] % 200 == 0:
            print(st['n'], "done", round(time.time() - t0), "s", flush=True)
    print(json.dumps(dict(sorted(st.items()))))
    print("seconds", round(time.time() - t0))


if __name__ == '__main__':
    main()
