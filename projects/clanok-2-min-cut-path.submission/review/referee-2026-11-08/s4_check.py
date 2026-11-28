"""Referee 2026-11-08: Section 4 of the integrated text (layers of a flow of value two) on small random graphs.

Checks lem:residual, lem:layers, def:squares (entries and exits inside the square), lem:criterion for every u-v path,
thm:characterization against a brute-force cut-path value, lem:terminals, cor:two-edges, Algorithm 1 as written
(both outcomes), with a random flow of value two and a random admissible numbering of the layers.

Usage: python s4_check.py SEED SECONDS LOG
"""
import itertools
import json
import random
import sys
import time
from collections import Counter, deque


class Fail(Exception):
    pass


def ok(c, msg):
    if not c:
        raise Fail(msg)


def E(x, y):
    return (x, y) if x < y else (y, x)


def comps(n, adj, removed=frozenset(), verts=None):
    verts = set(range(n)) if verts is None else set(verts)
    lab = {}
    k = 0
    for s in verts:
        if s in lab:
            continue
        lab[s] = k
        st = [s]
        while st:
            x = st.pop()
            for y in adj[x]:
                if y in verts and y not in lab and E(x, y) not in removed:
                    lab[y] = k
                    st.append(y)
        k += 1
    return lab


def dist_from(n, adj, s):
    d = [None] * n
    d[s] = 0
    dq = deque([s])
    while dq:
        x = dq.popleft()
        for y in adj[x]:
            if d[y] is None:
                d[y] = d[x] + 1
                dq.append(y)
    return d


def maxflow(n, adj, s, t, removed=frozenset(), limit=99, rng=None):
    """Unit-capacity undirected flow; returns (value, flow dict f[(x,y)] in {-1,0,1} meaning x->y)."""
    f = Counter()
    val = 0
    while val < limit:
        par = {s: None}
        dq = deque([s])
        while dq and t not in par:
            x = dq.popleft()
            nb = list(adj[x])
            if rng:
                rng.shuffle(nb)
            for y in nb:
                if y in par or E(x, y) in removed:
                    continue
                if f[(x, y)] < 1:
                    par[y] = x
                    dq.append(y)
        if t not in par:
            break
        y = t
        while par[y] is not None:
            x = par[y]
            f[(x, y)] += 1
            f[(y, x)] -= 1
            y = x
        val += 1
    return val, f


def cval(n, adj, x, y, limit=99):
    return maxflow(n, adj, x, y, limit=limit)[0]


def simple_paths(adj, s, t):
    out = []
    path = [s]
    seen = {s}

    def rec(x):
        if x == t:
            out.append(list(path))
            return
        for y in adj[x]:
            if y not in seen:
                seen.add(y)
                path.append(y)
                rec(y)
                path.pop()
                seen.discard(y)

    rec(s)
    return out


def pedges(p):
    return frozenset(E(p[i], p[i + 1]) for i in range(len(p) - 1))


def delta(edges, A):
    return {e for e in edges if (e[0] in A) != (e[1] in A)}


def scc(n, arcs):
    out = {x: [] for x in range(n)}
    for x, y in arcs:
        out[x].append(y)
    idx, low, on, st, res = {}, {}, set(), [], []
    c = [0]

    def dfs(x):
        idx[x] = low[x] = c[0]
        c[0] += 1
        st.append(x)
        on.add(x)
        for y in out[x]:
            if y not in idx:
                dfs(y)
                low[x] = min(low[x], low[y])
            elif y in on:
                low[x] = min(low[x], idx[y])
        if low[x] == idx[x]:
            comp = set()
            while True:
                z = st.pop()
                on.discard(z)
                comp.add(z)
                if z == x:
                    break
            res.append(frozenset(comp))

    for x in range(n):
        if x not in idx:
            dfs(x)
    return res


def structure(n, adj, edges, u, v, rng):
    val, f = maxflow(n, adj, u, v, limit=3, rng=rng)
    ok(val == 2, "c = 2")
    H = {}  # edge -> (tail, head)
    for (x, y), w in f.items():
        if w == 1:
            H[E(x, y)] = (x, y)
    for x in range(n):
        out_ = sum(1 for e, (a, b) in H.items() if a == x)
        in_ = sum(1 for e, (a, b) in H.items() if b == x)
        ok(out_ - in_ == (2 if x == u else -2 if x == v else 0), "flow of value two")
    arcs = []
    for e in edges:
        if e in H:
            a, b = H[e]
            arcs.append((b, a))
        else:
            arcs.append(e)
            arcs.append((e[1], e[0]))
    comps_ = scc(n, arcs)
    cid = {}
    for i, c in enumerate(comps_):
        for x in c:
            cid[x] = i
    # random admissible numbering: no arc from X_i to X_j with i < j, i.e. a component comes after all it reaches
    succ = {i: set() for i in range(len(comps_))}
    for x, y in arcs:
        if cid[x] != cid[y]:
            succ[cid[x]].add(cid[y])
    order = []
    placed = set()
    while len(order) < len(comps_):
        cand = [i for i in range(len(comps_)) if i not in placed and succ[i] <= placed]
        i = rng.choice(cand)
        order.append(i)
        placed.add(i)
    X = [comps_[i] for i in order]
    return H, arcs, X


def check_instance(n, adj, edges, u, v, rng, st):
    H, arcs, X = structure(n, adj, edges, u, v, rng)
    t = len(X) - 1
    others = [x for x in range(n) if x not in (u, v)]
    minsides = []
    for r in range(len(others) + 1):
        for comb in itertools.combinations(others, r):
            A = frozenset(comb) | {u}
            dA = delta(edges, A)
            out_arc = any(x in A and y not in A for x, y in arcs)
            ok((len(dA) == 2) == (not out_arc), "lem:residual")
            if len(dA) == 2:
                minsides.append(A)
                for e in dA:
                    ok(e in H and H[e][0] in A, "lem:residual: both edges in H and leave A")
    st["min sides"] += len(minsides)
    ok(t >= 1 and u in X[0] and v in X[t], "lem:layers(i) ends")
    Aj = [frozenset().union(*X[:j + 1]) for j in range(t + 1)]

    def A(j):
        return frozenset() if j < 0 else Aj[j]

    for j in range(t):
        ok(len(delta(edges, A(j))) == 2 and u in A(j) and v not in A(j), "lem:layers(i) A_j min side")
    for j in range(t + 1):
        lab = comps(n, adj, verts=X[j])
        ok(len(set(lab.values())) == 1, "lem:layers(ii) G[X_j] connected")
        for M in minsides:
            ok(len(X[j] & M) in (0, len(X[j])), "lem:layers(ii) no min side splits a layer")
    squares = []
    for j in range(t + 1):
        d1, d2 = delta(edges, A(j - 1)), delta(edges, A(j))
        if d1 & d2:
            continue
        ents = [(u, u)] if j == 0 else None
        exs = [(v, v)] if j == t else None
        if j >= 1:
            hs = [H[e][1] for e in d1]
            ok(len(hs) == 2 and all(h in X[j] for h in hs), "entries in the square")
            ents = [(hs[0], hs[1]), (hs[1], hs[0])]
        if j < t:
            ts = [H[e][0] for e in d2]
            ok(len(ts) == 2 and all(y in X[j] for y in ts), "exits in the square")
            exs = [(ts[0], ts[1]), (ts[1], ts[0])]
        squares.append((j, ents, exs))
    ok(squares[0][0] == 0 and squares[-1][0] == t, "X_0 and X_t are squares")
    st["squares"] += len(squares)
    du = dist_from(n, adj, u)
    dv = dist_from(n, adj, v)
    d = du[v]
    # lem:terminals
    for j, ents, exs in squares:
        for (x, a) in ents:
            for (y, b) in exs:
                if x != y:
                    ok(cval(n, adj, x, y, limit=3) >= 3, "lem:terminals")
                    st["terminal pairs"] += 1
    # lem:criterion for every u-v path
    allp = simple_paths(adj, u, v)
    sep_short = False
    for R in allp:
        RE = pedges(R)
        lab = comps(n, adj, removed=RE)
        sep = lab[u] != lab[v]
        if sep and len(R) - 1 == d:
            sep_short = True
        found = False
        for j, ents, exs in squares:
            if j >= 1:
                s1 = [e for e in delta(edges, A(j - 1)) if e not in RE]
                ok(len(s1) == 1, "R has one edge of delta(A_{j-1})")
                aj = H[s1[0]][1]
            else:
                aj = u
            if j < t:
                s2 = [e for e in delta(edges, A(j)) if e not in RE]
                ok(len(s2) == 1, "R has one edge of delta(A_j)")
                bj = H[s2[0]][0]
            else:
                bj = v
            labj = comps(n, adj, removed=RE, verts=X[j])
            if labj[aj] != labj[bj]:
                found = True
        ok(sep == found, "lem:criterion")
        st["criterion paths"] += 1
    # brute-force cp
    cp = min(len(R) - 1 + maxflow(n, adj, u, v, removed=pedges(R))[0] for R in allp)
    ok(cp in (d, d + 1), "prop:easy-pairs(iii)")
    ok((cp == d) == sep_short, "lem:basic-bounds equality")
    # thm:characterization
    char = False
    for j, ents, exs in squares:
        G_X = {x: [y for y in adj[x] if y in X[j]] for x in X[j]}
        for (x, a) in ents:
            for (y, b) in exs:
                for p in simple_paths(G_X, x, y):
                    if du[x] + len(p) - 1 + dv[y] != d:
                        continue
                    lab = comps(n, adj, removed=pedges(p), verts=X[j])
                    if lab[a] != lab[b]:
                        char = True
    ok(char == (cp == d), "thm:characterization")
    st["characterization cp=d" if char else "characterization cp=d+1"] += 1
    return H, X, squares, du, dv, d, cp


def in_dc(n, adj):
    for x in range(n):
        dx = dist_from(n, adj, x)
        for y in range(x + 1, n):
            if dx[y] >= 3 and cval(n, adj, x, y, limit=3) >= 3:
                return False
    return True


def algorithm1(n, adj, edges, u, v, H, X, squares, du, dv, d):
    """Algorithm 1 as written; returns ('found', set) / ('pair', (x, y), set) / ('none', set)."""
    t = len(X) - 1
    recorded = None
    for j, ents, exs in squares:
        S = X[j]
        G_S = {x: [y for y in adj[x] if y in S] for x in S}
        for (x, a) in ents:
            for (y, b) in exs:
                if x == y or a == b:
                    continue
                ell = d - du[x] - dv[y]
                if ell >= 3:
                    recorded = (x, y)
                cands = []
                if ell == 1 and y in adj[x]:
                    cands = [[x, y]]
                elif ell == 2:
                    q = simple_paths(G_S, a, b)[0]
                    qE = pedges(q)
                    for w in S:
                        if w in (x, y):
                            continue
                        if w in adj[x] and w in adj[y] and (E(x, w) in qE or E(w, y) in qE):
                            cands.append([x, w, y])
                for p in cands:
                    lab = comps(n, adj, removed=pedges(p), verts=S)
                    if lab[a] != lab[b]:
                        return ("found", len(p) - 1)
    if recorded:
        return ("pair", recorded)
    return ("none", None)


def random_graph(rng):
    n = rng.randint(5, 10)
    p = rng.choice([0.2, 0.3, 0.4])
    while True:
        edges = set()
        for x in range(n):
            for y in range(x + 1, n):
                if rng.random() < p:
                    edges.add((x, y))
        adj = [[] for _ in range(n)]
        for x, y in edges:
            adj[x].append(y)
            adj[y].append(x)
        if len(set(comps(n, adj).values())) == 1:
            return n, adj, edges, (list(range(n)), list(range(n)))


def chain_graph(rng):
    """Blobs joined by two edges, so that several layers and squares appear."""
    k = rng.randint(3, 5)
    sizes = [rng.randint(1, 3) for _ in range(k)]
    n = sum(sizes)
    blobs = []
    c = 0
    for s in sizes:
        blobs.append(list(range(c, c + s)))
        c += s
    edges = set()
    for b in blobs:
        for i in range(1, len(b)):
            edges.add(E(b[i], rng.choice(b[:i])))
        for x, y in itertools.combinations(b, 2):
            if rng.random() < 0.3:
                edges.add(E(x, y))
    for i in range(k - 1):
        for _ in range(2):
            edges.add(E(rng.choice(blobs[i]), rng.choice(blobs[i + 1])))
    for _ in range(rng.randint(0, 2)):
        x, y = rng.sample(range(n), 2)
        edges.add(E(x, y))
    adj = [[] for _ in range(n)]
    for x, y in edges:
        adj[x].append(y)
        adj[y].append(x)
    return n, adj, edges, (blobs[0], blobs[-1])


def example_g1(extra):
    names = ["u", "v"] + [str(i) for i in range(1, 10 if extra else 9)]
    ix = {s: i for i, s in enumerate(names)}
    es = "u1 u2 12 13 23 36 24 45 57 67 68 7v 8v".split()
    if extra:
        es += ["69", "79"]
    edges = {E(ix[e[0]], ix[e[1]]) for e in es}
    n = len(names)
    adj = [[] for _ in range(n)]
    for x, y in edges:
        adj[x].append(y)
        adj[y].append(x)
    return n, adj, edges, names


def main():
    seed, secs, logf = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
    rng = random.Random(seed)
    st = Counter()
    fails = []
    # ex:worked
    for extra in (False, True):
        n, adj, edges, names = example_g1(extra)
        H, X, squares, du, dv, d, cp = check_instance(n, adj, edges, 0, 1, rng, st)
        st["ex:worked %s: d=%d cp=%d layers=%s squares=%s" % (
            "G1'" if extra else "G1", d, cp, [sorted(names[x] for x in L) for L in X], [sorted(names[x] for x in X[j]) for j, _, _ in squares])] += 1
    t0 = time.time()
    while time.time() - t0 < secs:
        n, adj, edges, (Bu, Bv) = (random_graph if rng.random() < 0.3 else chain_graph)(rng)
        if n < 4 or len(set(comps(n, adj).values())) != 1:
            continue
        u, v = rng.choice(Bu), rng.choice(Bv)
        if u == v or dist_from(n, adj, u)[v] < 2 or cval(n, adj, u, v, limit=3) != 2:
            continue
        dc = in_dc(n, adj)
        st["graphs"] += 1
        try:
            H, X, squares, du, dv, d, cp = check_instance(n, adj, edges, u, v, rng, st)
            res = algorithm1(n, adj, edges, u, v, H, X, squares, du, dv, d)
            if res[0] == "found":
                ok(cp == d and res[1] >= 1, "Algorithm 1 found")
            elif res[0] == "pair":
                x, y = res[1]
                ok(not dc, "Algorithm 1: no pair recorded in DC")
                ok(cval(n, adj, x, y, limit=3) >= 3 and dist_from(n, adj, x)[y] >= 3, "Algorithm 1: recorded pair")
                st["Algorithm 1 pair (not DC)"] += 1
            else:
                ok(cp == d + 1, "Algorithm 1: d+1 when nothing found and no pair")
            if dc:
                ok(res[0] != "pair" and (res[0] == "found") == (cp == d), "Algorithm 1 exact on DC")
                st["DC graphs, algorithm checked"] += 1
            st["layers max"] = max(st["layers max"], len(X))
        except Fail as e:
            fails.append((str(e), n, sorted(edges), u, v))
            st["FAIL " + str(e)] += 1
        if st["graphs"] % 200 == 0:
            with open(logf, "w") as f:
                json.dump({"seed": seed, "secs": round(time.time() - t0), "stats": dict(st), "fails": fails[:10]}, f, indent=1)
    with open(logf, "w") as f:
        json.dump({"seed": seed, "secs": round(time.time() - t0), "done": True, "stats": dict(st), "fails": fails[:10]}, f, indent=1)


if __name__ == "__main__":
    main()
