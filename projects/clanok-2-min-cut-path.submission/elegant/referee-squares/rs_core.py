"""Referee's own primitives for checking the proposed Sections 3 and 4 (independent of the solver's code).

Graphs: n vertices 0..n-1, E a list of pairs (a, b) with a < b, index = edge id.
Vertex sets are bitmasks. Cut values by brute force over all vertex sets (small n only).
"""
import random
from collections import deque


class G:
    def __init__(self, n, E):
        self.n = n
        self.E = [tuple(sorted(e)) for e in E]
        self.eid = {e: i for i, e in enumerate(self.E)}
        self.adj = [[] for _ in range(n)]
        for i, (a, b) in enumerate(self.E):
            self.adj[a].append((b, i))
            self.adj[b].append((a, i))
        self.emask = [(1 << a) | (1 << b) for (a, b) in self.E]
        self._dsize = None
        self._dist = None

    def edge(self, a, b):
        return self.eid.get((a, b) if a < b else (b, a))

    # boundary of a vertex set
    def delta(self, A):
        out = []
        for i, (a, b) in enumerate(self.E):
            if ((A >> a) & 1) != ((A >> b) & 1):
                out.append(i)
        return out

    def dsize_all(self):
        """|delta(A)| for every bitmask A (n <= 14)."""
        if self._dsize is None:
            n = self.n
            ds = [0] * (1 << n)
            for A in range(1 << n):
                c = 0
                for (a, b) in self.E:
                    if ((A >> a) & 1) != ((A >> b) & 1):
                        c += 1
                ds[A] = c
            self._dsize = ds
        return self._dsize

    def cut(self, x, y, limit=None):
        if self.n > 12:
            return cut_flow(self, x, y, limit if limit is not None else len(self.E))
        ds = self.dsize_all()
        bx, by = 1 << x, 1 << y
        return min(ds[A] for A in range(1 << self.n) if (A & bx) and not (A & by))

    def all_cuts(self):
        """matrix c[x][y] by brute force (n <= 12), else by flows truncated at 4"""
        n = self.n
        INF = 10 ** 9
        if n > 12:
            c = [[INF] * n for _ in range(n)]
            for x in range(n):
                for y in range(x + 1, n):
                    c[x][y] = c[y][x] = cut_flow(self, x, y, 4)
            return c
        ds = self.dsize_all()
        c = [[INF] * n for _ in range(n)]
        for A in range(1 << n):
            d = ds[A]
            ins = [x for x in range(n) if (A >> x) & 1]
            outs = [y for y in range(n) if not (A >> y) & 1]
            for x in ins:
                cx = c[x]
                for y in outs:
                    if d < cx[y]:
                        cx[y] = d
        return c

    def bfs(self, s, removed=(), allowed=None):
        rem = set(removed)
        dist = {s: 0}
        par = {s: None}
        dq = deque([s])
        while dq:
            x = dq.popleft()
            for y, i in self.adj[x]:
                if y in dist or i in rem:
                    continue
                if allowed is not None and not (allowed >> y) & 1:
                    continue
                dist[y] = dist[x] + 1
                par[y] = x
                dq.append(y)
        return dist, par

    def dist(self, x, y):
        if self._dist is None:
            self._dist = [self.bfs(s)[0] for s in range(self.n)]
        return self._dist[x].get(y, 10 ** 9)

    def conn(self, x, y, removed=(), allowed=None):
        return y in self.bfs(x, removed, allowed)[0]

    def connected_graph(self):
        return len(self.bfs(0)[0]) == self.n

    def comp_mask(self, s, removed=(), allowed=None):
        d, _ = self.bfs(s, removed, allowed)
        m = 0
        for x in d:
            m |= 1 << x
        return m

    def induced_connected(self, X):
        vs = [x for x in range(self.n) if (X >> x) & 1]
        if not vs:
            return True
        return self.comp_mask(vs[0], allowed=X) == X


def path_edge_ids(g, P):
    return [g.edge(P[k], P[k + 1]) for k in range(len(P) - 1)]


def simple_paths(g, s, t, allowed=None, maxlen=None, cap=None):
    """all simple s-t paths (vertex lists) inside allowed, at most maxlen edges"""
    out = []
    stack = [(s, [s], 1 << s)]
    while stack:
        x, P, seen = stack.pop()
        if x == t:
            out.append(P)
            if cap is not None and len(out) > cap:
                return None
            continue
        if maxlen is not None and len(P) - 1 >= maxlen:
            continue
        for y, _ in g.adj[x]:
            if (seen >> y) & 1:
                continue
            if allowed is not None and not (allowed >> y) & 1:
                continue
            stack.append((y, P + [y], seen | (1 << y)))
    return out


def shortest_paths(g, s, t):
    d = g.dist(s, t)
    return [P for P in simple_paths(g, s, t, maxlen=d) if len(P) - 1 == d]


def is_cutpath(g, S, u, v):
    S = set(S)
    keep = [i for i in range(len(g.E)) if i not in S]
    if g.conn(u, v, removed=keep):  # u-v path inside S
        pass
    else:
        return False
    return not g.conn(u, v, removed=S)


def brute_cp_small(g, u, v, upto):
    """min |S| over edge sets S that contain a u-v path and a u-v cut, searching sizes <= upto; None if larger"""
    from itertools import combinations
    m = len(g.E)
    for k in range(1, upto + 1):
        for S in combinations(range(m), k):
            if is_cutpath(g, S, u, v):
                return k
    return None


def cp_via_ssp(g, u, v):
    """cp for c(u,v)=2 via the cited Lemma (cp = d iff separating shortest path), else d+1"""
    d = g.dist(u, v)
    for P in shortest_paths(g, u, v):
        if not g.conn(u, v, removed=path_edge_ids(g, P)):
            return d
    return d + 1


# ---------- flows of value two ----------

def ff_flow(g, u, v, limit, rng):
    """Ford-Fulkerson with unit capacities, random search order; returns (value, f) with f[e] in {-1,0,1}
    relative to the orientation (a, b) of E[e]."""
    f = [0] * len(g.E)
    val = 0
    for _ in range(limit):
        par = {u: None}
        dq = deque([u])
        found = False
        while dq and not found:
            x = dq.popleft() if rng.random() < 0.5 else dq.pop()
            nb = list(g.adj[x])
            rng.shuffle(nb)
            for y, i in nb:
                a, b = g.E[i]
                fx = f[i] if x == a else -f[i]  # flow from x to y
                if fx >= 1 or y in par:
                    continue
                par[y] = (x, i)
                if y == v:
                    found = True
                    break
                dq.append(y)
        if not found:
            break
        y = v
        while par[y] is not None:
            x, i = par[y]
            a, b = g.E[i]
            f[i] += 1 if x == a else -1
            y = x
        val += 1
    return val, f


def cut_flow(g, x, y, limit):
    """edge cut-value between x and y by augmenting paths, truncated at limit"""
    val, _ = ff_flow(g, x, y, limit, random.Random(0))
    return val


def random_simple_path(g, s, t, rng, tries=50):
    """a random simple s-t path by randomized depth-first search"""
    for _ in range(tries):
        P = [s]
        seen = {s}
        stack = [None]
        # iterative randomized DFS with backtracking
        it = {s: iter(rng.sample(g.adj[s], len(g.adj[s])))}
        while P:
            x = P[-1]
            if x == t:
                return P
            nxt = None
            for y, _ in it[x]:
                if y not in seen:
                    nxt = y
                    break
            if nxt is None:
                P.pop()
                continue
            seen.add(nxt)
            P.append(nxt)
            it[nxt] = iter(rng.sample(g.adj[nxt], len(g.adj[nxt])))
    return None


def H_from_f(g, f):
    """H as dict edge id -> (tail, head)"""
    H = {}
    for i, (a, b) in enumerate(g.E):
        if f[i] == 1:
            H[i] = (a, b)
        elif f[i] == -1:
            H[i] = (b, a)
    return H


def check_balance(g, H, u, v, val=2):
    bal = [0] * g.n
    for i, (t, h) in H.items():
        bal[t] += 1
        bal[h] -= 1
    for x in range(g.n):
        want = val if x == u else (-val if x == v else 0)
        if bal[x] != want:
            return False
    return True


def residual_arcs(g, H):
    out = [set() for _ in range(g.n)]
    for i, (a, b) in enumerate(g.E):
        if i in H:
            t, h = H[i]
            out[h].add(t)
        else:
            out[a].add(b)
            out[b].add(a)
    return out


def random_cycle_push(g, H, rng, tries=20):
    """change H along a random directed cycle (length >= 3) of the residual digraph"""
    out = residual_arcs(g, H)
    for _ in range(tries):
        s = rng.randrange(g.n)
        walk = [s]
        pos = {s: 0}
        x = s
        ok = False
        for _ in range(4 * g.n):
            nb = list(out[x])
            if not nb:
                break
            y = rng.choice(nb)
            if y in pos:
                cyc = walk[pos[y]:] + [y]
                if len(cyc) - 1 >= 3:
                    ok = True
                break
            pos[y] = len(walk)
            walk.append(y)
            x = y
        if not ok:
            continue
        H2 = dict(H)
        for k in range(len(cyc) - 1):
            x, y = cyc[k], cyc[k + 1]
            i = g.edge(x, y)
            if i in H2:
                assert H2[i] == (y, x)
                del H2[i]
            else:
                H2[i] = (x, y)
        return H2
    return H


def reach(out, s):
    seen = 1 << s
    st = [s]
    while st:
        x = st.pop()
        for y in out[x]:
            if not (seen >> y) & 1:
                seen |= 1 << y
                st.append(y)
    return seen


def sccs(out, n):
    R = [reach(out, s) for s in range(n)]
    comp = [-1] * n
    comps = []
    for x in range(n):
        if comp[x] >= 0:
            continue
        m = 0
        for y in range(n):
            if (R[x] >> y) & 1 and (R[y] >> x) & 1:
                m |= 1 << y
                comp[y] = len(comps)
        comps.append(m)
    return comps, comp


def numberings(out, n, comps, comp, rng, cap=12):
    """admissible numberings: no arc from X_i to X_j with i < j (arcs go to lower or equal index).
    Returns up to cap lists of component masks, random linear extensions."""
    k = len(comps)
    succ = [set() for _ in range(k)]
    for x in range(n):
        for y in out[x]:
            if comp[x] != comp[y]:
                succ[comp[x]].add(comp[y])
    res = set()
    for _ in range(cap * 3):
        placed = []
        done = set()
        while len(placed) < k:
            # a component may get the next index once all its successors are placed
            avail = [c for c in range(k) if c not in done and succ[c] <= done]
            c = rng.choice(avail)
            placed.append(c)
            done.add(c)
        res.add(tuple(placed))
        if len(res) >= cap:
            break
    return [[comps[c] for c in order] for order in res]


def tarjan_order(out, n):
    """Tarjan's algorithm (iterative); returns components in output order (masks)."""
    index = {}
    low = {}
    onst = set()
    st = []
    res = []
    counter = [0]
    for s in range(n):
        if s in index:
            continue
        work = [(s, iter(sorted(out[s])))]
        index[s] = low[s] = counter[0]
        counter[0] += 1
        st.append(s)
        onst.add(s)
        while work:
            x, it = work[-1]
            adv = False
            for y in it:
                if y not in index:
                    index[y] = low[y] = counter[0]
                    counter[0] += 1
                    st.append(y)
                    onst.add(y)
                    work.append((y, iter(sorted(out[y]))))
                    adv = True
                    break
                elif y in onst:
                    low[x] = min(low[x], index[y])
            if adv:
                continue
            work.pop()
            if work:
                p = work[-1][0]
                low[p] = min(low[p], low[x])
            if low[x] == index[x]:
                m = 0
                while True:
                    w = st.pop()
                    onst.discard(w)
                    m |= 1 << w
                    if w == x:
                        break
                res.append(m)
    return res


def in_dc(g, cmat=None):
    if cmat is None:
        cmat = g.all_cuts()
    for x in range(g.n):
        for y in range(x + 1, g.n):
            if g.dist(x, y) > 2 and cmat[x][y] > 2:
                return False
    return True


def bits(m):
    out = []
    x = 0
    while m:
        if m & 1:
            out.append(x)
        m >>= 1
        x += 1
    return out
