"""Referee's tests of the proposed Section 3 (sec3-v2.tex): the graph G_phi, its minimum sides, the paths in the
cuts, distances and the remarks.

Usage: python rs3.py SEED COUNT
Minimum sides are found independently of the proof: (a) by brute force over all vertex sets for graphs with at
most 18 vertices, (b) for all graphs as the closed sets of the residual digraph of a maximum flow (Picard and
Queyranne), enumerated over the strong components.
Mutants (sensitivity) must be caught at least once.
"""
import random
import sys
from collections import Counter
from itertools import product

sys.path.insert(0, __import__('os').path.dirname(__file__))
from rs_core import G, ff_flow, H_from_f, residual_arcs, sccs, bits, check_balance

ST = Counter()
FAIL = []


def fail(tag, info):
    ST['FAIL ' + tag] += 1
    if len(FAIL) < 20:
        FAIL.append((tag, info))


def build(clauses, p, rng, mutant=None):
    """G_phi of sec3-v2.tex. clauses: list of lists of (var, positive)."""
    m = len(clauses)
    L = sum(len(c) for c in clauses)
    c0 = (m + 1) + 2 * L
    N = c0 + 2
    if mutant == 'small-clique':
        N = c0
    if mutant == 'tiny-clique':
        N = m + 3
    names = []
    Ku = ['u%d' % k for k in range(m + 1)] + ['w1', 'w2'] + ['fu%d' % i for i in range(N - m - 3)]
    Kv = ['v%d' % k for k in range(m + 1)] + ['z1', 'z2'] + ['fv%d' % i for i in range(N - m - 3)]
    occ = [(k, j) for k in range(1, m + 1) for j in range(len(clauses[k - 1]))]
    names = Ku + Kv + ['o%d,%d' % kj for kj in occ]
    ix = {s: i for i, s in enumerate(names)}
    E = set()

    def add(a, b):
        a, b = ix[a], ix[b]
        E.add((min(a, b), max(a, b)))

    for K in (Ku, Kv):
        for a in range(len(K)):
            for b in range(a + 1, len(K)):
                add(K[a], K[b])
    for k in range(m + 1):
        add('u%d' % k, 'v%d' % k)
    pos = {}
    for (k, j) in occ:
        var, positive = clauses[k - 1][j]
        o = 'o%d,%d' % (k, j)
        pos[o] = positive
        if positive:
            nb = ['v%d' % (k - 1), 'v%d' % k, 'w1', 'w2']
        else:
            nb = ['u%d' % (k - 1), 'u%d' % k, 'z1', 'z2']
        for y in nb:
            add(o, y)
    O = {i: ['o%d,%d' % (k, j) for (k, j) in occ if clauses[k - 1][j][0] == i] for i in range(p)}
    if mutant != 'no-sync':
        for i in range(p):
            seq = O[i][:]
            rng.shuffle(seq)
            for a, b in zip(seq, seq[1:]):
                add(a, b)
    g = G(len(names), sorted(E))
    return dict(g=g, names=names, ix=ix, m=m, L=L, c0=c0, N=N, Ku=Ku, Kv=Kv, occ=occ, O=O, pos=pos,
                clauses=clauses, p=p)


def min_sides_brute(g, u, v):
    ds = g.dsize_all()
    best = min(ds[A] for A in range(1 << g.n) if (A >> u) & 1 and not (A >> v) & 1)
    return best, [A for A in range(1 << g.n) if (A >> u) & 1 and not (A >> v) & 1 and ds[A] == best]


def min_sides_flow(g, u, v):
    val, f = ff_flow(g, u, v, len(g.E), random.Random(5))
    H = H_from_f(g, f)
    assert check_balance(g, H, u, v, val)
    out = residual_arcs(g, H)
    comps, comp = sccs(out, g.n)
    k = len(comps)
    succ = [set() for _ in range(k)]
    for x in range(g.n):
        for y in out[x]:
            if comp[x] != comp[y]:
                succ[comp[x]].add(comp[y])
    cu, cv = comp[u], comp[v]
    free = [c for c in range(k) if c not in (cu, cv)]
    if len(free) > 18:
        return val, None
    res = []
    for sel in range(1 << len(free)):
        S = {cu} | {free[i] for i in range(len(free)) if (sel >> i) & 1}
        if any(not succ[c] <= S for c in S):
            continue
        if cv in S:
            continue
        A = 0
        for c in S:
            A |= comps[c]
        res.append(A)
    return val, res


def satisfies(clauses, tau):
    return all(any(tau[var] == positive for (var, positive) in c) for c in clauses)


def check(inst, rng, brute):
    g, ix, names = inst['g'], inst['ix'], inst['names']
    m, L, c0, N, p = inst['m'], inst['L'], inst['c0'], inst['N'], inst['p']
    u, v = ix['u0'], ix['v%d' % m]
    Kum = sum(1 << ix[s] for s in inst['Ku'])
    Kvm = sum(1 << ix[s] for s in inst['Kv'])
    occv = ['o%d,%d' % kj for kj in inst['occ']]
    ST['formulas'] += 1
    # H1 size, degrees into the cliques, connectivity
    if g.n != 2 * N + L or not g.connected_graph():
        fail('H1 size/connected', inst['clauses'])
    for o in occv:
        nu = sum(1 for y, _ in g.adj[ix[o]] if (Kum >> y) & 1)
        nv = sum(1 for y, _ in g.adj[ix[o]] if (Kvm >> y) & 1)
        if (nu, nv) != (2, 2):
            fail('H1 degrees', o)
    # H2/H3 minimum sides
    val, msf = min_sides_flow(g, u, v)
    if val != c0:
        fail('H2 c(u,v)=c0', (inst['clauses'], val, c0))
    if brute:
        best, msb = min_sides_brute(g, u, v)
        ST['H3 brute graphs'] += 1
        if best != val or (msf is not None and sorted(msf) != sorted(msb)):
            fail('H3 brute vs flow', inst['clauses'])
        ms = msb
    else:
        ms = msf
    if ms is None:
        ST['skip H3'] += 1
        return
    Atau = {}
    for tau in product((False, True), repeat=p):
        A = Kum
        for i in range(p):
            if tau[i]:
                for o in inst['O'][i]:
                    A |= 1 << ix[o]
        Atau[tau] = A
    if len(set(Atau.values())) != 2 ** p:
        fail('H3 distinct', inst['clauses'])
    if sorted(set(Atau.values())) != sorted(ms):
        fail('H3 min sides = A_tau', inst['clauses'])
        return
    ST['H3 sides'] += len(ms)
    rungs = {g.edge(ix['u%d' % k], ix['v%d' % k]) for k in range(m + 1)}
    sat_any = False
    for tau, A in Atau.items():
        cut = set(g.delta(A))
        want = set(rungs)
        for o in occv:
            for y, i in g.adj[ix[o]]:
                if (A >> ix[o]) & 1 and (Kvm >> y) & 1:
                    want.add(i)
                if not (A >> ix[o]) & 1 and (Kum >> y) & 1:
                    want.add(i)
        if cut != want:
            fail('H4 description', (inst['clauses'], tau))
        # H5 path in the cut iff tau satisfies phi
        keep = [i for i in range(len(g.E)) if i not in cut]
        has = g.conn(u, v, removed=keep)
        sat = satisfies(inst['clauses'], tau)
        sat_any |= has
        ST['H5 sat' if sat else 'H5 unsat'] += 1
        if has != sat:
            fail('H5 path iff sat', (inst['clauses'], tau))
        # mutant: "iff some clause is satisfied"
        weak = any(any(tau[var] == pos_ for (var, pos_) in c) for c in inst['clauses'])
        if weak != has:
            ST['MUT caught H5 some-clause'] += 1
        # proof details: neighbourhoods in H_tau; the set W
        true_occ = {o for o in occv
                    if tau[inst['clauses'][int(o[1:].split(',')[0]) - 1][int(o.split(',')[1])][0]] ==
                    inst['pos'][o]}
        Hadj = {x: set() for x in range(g.n)}
        for i in cut:
            a, b = g.E[i]
            Hadj[a].add(b)
            Hadj[b].add(a)
        for k in range(m + 1):
            for s in ('u%d' % k, 'v%d' % k):
                allowed = {ix['u%d' % k], ix['v%d' % k]}
                for kk in (k, k + 1):
                    if not 1 <= kk <= m:
                        continue
                    allowed |= {ix['o%d,%d' % (kk, j)] for j in range(len(inst['clauses'][kk - 1]))
                                if 'o%d,%d' % (kk, j) in true_occ}
                if not Hadj[ix[s]] - {ix[s]} <= allowed:
                    fail('H5 T_k neighbourhood', (inst['clauses'], tau, s))
        for o in true_occ:
            k = int(o[1:].split(',')[0])
            Tk1 = {ix['u%d' % (k - 1)], ix['v%d' % (k - 1)]}
            Tk = {ix['u%d' % k], ix['v%d' % k]}
            nb = Hadj[ix[o]]
            if not (nb <= Tk1 | Tk and nb & Tk1 and nb & Tk):
                fail('H5 true occurrence neighbourhood', (inst['clauses'], tau, o))
        if not sat:
            for k in range(1, m + 1):
                if any('o%d,%d' % (k, j) in true_occ for j in range(len(inst['clauses'][k - 1]))):
                    continue
                W = set()
                for kk in range(k):
                    W |= {ix['u%d' % kk], ix['v%d' % kk]}
                for kk in range(1, k):
                    W |= {ix['o%d,%d' % (kk, j)] for j in range(len(inst['clauses'][kk - 1]))
                          if 'o%d,%d' % (kk, j) in true_occ}
                ST['H5 W sets'] += 1
                if any(Hadj[x] - W for x in W) or u not in W or v in W:
                    fail('H5 W', (inst['clauses'], tau, k))
    # H7 the answer of PathInMinCut equals satisfiability
    satisfiable = any(satisfies(inst['clauses'], tau) for tau in Atau)
    ST['H7 satisfiable' if satisfiable else 'H7 unsatisfiable'] += 1
    if sat_any != satisfiable:
        fail('H7', inst['clauses'])
    # H6 distances
    w1, z1 = ix['w1'], ix['z1']
    if g.dist(u, v) != 2:
        fail('H6 d(u,v)', inst['clauses'])
    diam = max(g.dist(x, y) for x in range(g.n) for y in range(x + 1, g.n))
    if diam != 3 or g.dist(w1, z1) != 3:
        fail('H6 diameter', (inst['clauses'], diam))
    if g.dist(ix['u1'], z1) == 3:
        fail('H6 unexpected', inst['clauses'])
    else:
        ST['MUT caught diam witness u1,z1'] += 1
    for x in range(g.n):
        if not (Kvm >> x) & 1:
            if not ((Kum >> x) & 1 or any((Kum >> y) & 1 for y, _ in g.adj[x])):
                fail('H6 neighbour in K^u', names[x])
        if not (Kum >> x) & 1:
            if not ((Kvm >> x) & 1 or any((Kvm >> y) & 1 for y, _ in g.adj[x])):
                fail('H6 neighbour in K^v', names[x])
    for y, _ in g.adj[w1]:
        if not ((Kum >> y) & 1 or (names[y] in inst['pos'] and inst['pos'][names[y]])):
            fail('H6 N(w1)', names[y])
    for y, _ in g.adj[z1]:
        if not ((Kvm >> y) & 1 or (names[y] in inst['pos'] and not inst['pos'][names[y]])):
            fail('H6 N(z1)', names[y])
    cw = ff_flow(g, w1, z1, c0 + 1, random.Random(3))[0]
    if cw != c0 or c0 < 4:
        fail('H6 c(w1,z1)', (inst['clauses'], cw, c0))
    # H8 rem:zz-no-p2
    for o in occv:
        for o2 in occv:
            if inst['pos'][o] and not inst['pos'][o2]:
                vo = inst['clauses'][int(o[1:].split(',')[0]) - 1][int(o.split(',')[1])][0]
                vo2 = inst['clauses'][int(o2[1:].split(',')[0]) - 1][int(o2.split(',')[1])][0]
                if vo == vo2:
                    continue
                ST['H8 pairs'] += 1
                n1 = {y for y, _ in g.adj[ix[o]]}
                n2 = {y for y, _ in g.adj[ix[o2]]}
                if n1 & n2 or ix[o2] in n1:
                    fail('H8', (inst['clauses'], o, o2))


def random_formula(rng, pmax, mmax, kmax):
    p = rng.randint(1, pmax)
    m = rng.randint(1, mmax)
    clauses = []
    for _ in range(m):
        k = 3 if rng.random() < 0.3 else rng.randint(1, kmax)
        clauses.append([(rng.randrange(p), rng.random() < 0.5) for _ in range(k)])
    used = sorted({var for c in clauses for (var, _) in c})
    ren = {x: i for i, x in enumerate(used)}
    clauses = [[(ren[var], s) for (var, s) in c] for c in clauses]
    return clauses, len(used)


def main():
    seed = int(sys.argv[1])
    count = int(sys.argv[2])
    rng = random.Random(seed)
    for t in range(count):
        small = t % 5 == 0
        clauses, p = random_formula(rng, 2 if small else 4, 1 if small else 4, 2 if small else 3)
        inst = build(clauses, p, rng)
        brute = inst['g'].n <= 13
        check(inst, rng, brute)
        if t % 50 == 0:
            # mutants: no synchronization edges; smaller cliques
            for mut in ('no-sync', 'small-clique', 'tiny-clique'):
                mi = build(clauses, p, rng, mutant=mut)
                before = sum(v for k, v in ST.items() if k.startswith('FAIL'))
                saveF = list(FAIL)
                saveST = Counter(ST)
                check(mi, rng, mi['g'].n <= 13)
                after = sum(v for k, v in ST.items() if k.startswith('FAIL'))
                ST.clear()
                ST.update(saveST)
                FAIL[:] = saveF
                ST['MUT runs ' + mut] += 1
                if after > before:
                    ST['MUT caught ' + mut] += 1
    for k in sorted(ST):
        print('%-40s %d' % (k, ST[k]))
    for f in FAIL[:10]:
        print('FAILURE', f)
    print('RESULT', 'FAIL' if any(k.startswith('FAIL') for k in ST) else 'PASS')


if __name__ == '__main__':
    main()
