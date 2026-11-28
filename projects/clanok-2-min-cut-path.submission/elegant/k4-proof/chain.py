"""Chain constraint (Lemma 4 of k4-proof.md) for abstract block matrices, with forced meets only:
two columns (A_P) at distance >= 6 meet above, two rows (B_P) at distance >= 6 meet below; nothing else meets.

chain_violation(rows, cols, cell, maxr=3) -> None if no shortcut of Lemma 4 exists, else a description.
"""
import itertools
import os

FARD = int(os.environ.get("FARD", "4"))  # Lemma 5: distance >= 4 forces the meet (was 6 by lem:pa-one)


def _chains(starts, targets, nodes, far, maxr):
    """All node sequences (as tuples) of length 1..maxr from starts to targets through nodes, consecutive pairs far."""
    out = []
    frontier = [(x,) for x in starts if x in nodes]
    for r in range(1, maxr + 1):
        nxt = []
        for ch in frontier:
            if ch[-1] in targets:
                out.append(ch)
            if r < maxr:
                for y in nodes:
                    if far(ch[-1], y) and y not in ch:
                        nxt.append(ch + (y,))
        frontier = nxt
    return out


def _bfs(starts, targets, nodes, far, maxs):
    """Least number of nodes of a chain, or None."""
    dist = {x: 1 for x in starts if x in nodes}
    frontier = list(dist)
    while frontier:
        best = [x for x in frontier if x in targets]
        if best:
            return dist[best[0]]
        nxt = []
        for x in frontier:
            if dist[x] >= maxs:
                continue
            for y in nodes:
                if y not in dist and far(x, y):
                    dist[y] = dist[x] + 1
                    nxt.append(y)
        frontier = nxt
    return None


def chain_violation(rows, cols, cell, maxr=3):
    n, m = len(rows), len(cols)
    CA = [set(i for i in range(n) if "A" in cell[i][j]) for j in range(m)]
    CB = [set(j for j in range(m) if "B" in cell[i][j]) for i in range(n)]
    pure = not any("s" in c for r in cell for c in r)
    farc = lambda x, y: abs(cols[x] - cols[y]) >= FARD
    farr = lambda x, y: abs(rows[x] - rows[y]) >= FARD
    for b, b2 in itertools.combinations(range(n), 2):
        inner_r = [h for h in range(n) if rows[b] < rows[h] < rows[b2]]
        if not inner_r:
            continue
        for a, a2 in itertools.combinations(range(m), 2):
            inner_c = [y for y in range(m) if cols[a] < cols[y] < cols[a2]]
            if not inner_c:
                continue
            span = (rows[b2] - rows[b]) + (cols[a2] - cols[a])
            # least possible length 2 + 2 + 2 + 2 = 8
            if span <= 8:
                continue
            ys = [y for y in inner_c if b in CA[y]]
            yt = set(y for y in inner_c if b2 in CA[y])
            hs = [h for h in inner_r if a in CB[h]]
            ht = set(h for h in inner_r if a2 in CB[h])
            if not ys or not yt or not hs or not ht:
                continue
            if pure:
                r = _bfs(ys, yt, inner_c, farc, maxr)
                s = _bfs(hs, ht, inner_r, farr, maxr)
                if r and s and 2 * (r + 1) + 2 * (s + 1) < span:
                    return ("pure", b, b2, a, a2, r, s, span)
            else:
                for ch in _chains(ys, yt, inner_c, farc, maxr):
                    okrows = [h for h in inner_r if all("s" not in cell[h][y] for y in ch)]
                    s = _bfs([h for h in hs if h in okrows], ht, okrows, farr, maxr)
                    if s and 2 * (len(ch) + 1) + 2 * (s + 1) < span:
                        return ("strict", b, b2, a, a2, ch, s, span)
    return None
