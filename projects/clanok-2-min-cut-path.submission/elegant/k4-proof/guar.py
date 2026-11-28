"""Cover number with GUARANTEED atoms only (tie-free).

Guaranteed rectangles on B_P x A_P (each is a full row set or a full column set):
  rows:    dn f -> {f};  S(e) -> {f : f < e};  FR(e, e') for a far pair -> {f : f not in C(e) cup C(e')}
  columns: nup e -> {e}; T(f) -> {e : f < e};  ER(f, f') for a far pair -> {e : e not in C'(f) cup C'(f')}
A set X separates (with these atoms) iff its rows cover B_P or its columns cover A_P.
Abstract matrix: dict with rows (positions), cols (positions), cell[i][j] in {'s','A','B','AB'}.
Usage as module; main: guar.py DESIGN.json  (reads a min-formula design and prints the guaranteed cover number).
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def cover_number(rows, cols, cell, kmax=6, want_sets=False):
    """rows, cols: lists of positions; cell[i][j] string.  Returns (k, list of witness sets) with k = least |X|."""
    n, m = len(rows), len(cols)
    # elements: ('f', i) or ('e', j)
    elts = [("f", i) for i in range(n)] + [("e", j) for j in range(m)]
    fullr = (1 << n) - 1
    fullc = (1 << m) - 1
    rowcov1 = {}
    colcov1 = {}
    for t, i in elts:
        if t == "f":
            rowcov1[(t, i)] = 1 << i
            colcov1[(t, i)] = sum(1 << j for j in range(m) if "s" in cell[i][j])
        else:
            rowcov1[(t, i)] = sum(1 << f for f in range(n) if "s" in cell[f][i])
            colcov1[(t, i)] = 1 << i
    rowcov2 = {}
    colcov2 = {}
    for j1, j2 in itertools.combinations(range(m), 2):
        if abs(cols[j1] - cols[j2]) >= 6:
            rowcov2[(j1, j2)] = sum(1 << f for f in range(n) if "A" not in cell[f][j1] and "A" not in cell[f][j2])
    for i1, i2 in itertools.combinations(range(n), 2):
        if abs(rows[i1] - rows[i2]) >= 6:
            colcov2[(i1, i2)] = sum(1 << e for e in range(m) if "B" not in cell[i1][e] and "B" not in cell[i2][e])
    for k in range(1, kmax + 1):
        sets = []
        for X in itertools.combinations(elts, k):
            r = 0
            c = 0
            for x in X:
                r |= rowcov1[x]
                c |= colcov1[x]
            js = [i for t, i in X if t == "e"]
            fs = [i for t, i in X if t == "f"]
            for p in itertools.combinations(js, 2):
                r |= rowcov2.get(p, 0)
            for p in itertools.combinations(fs, 2):
                c |= colcov2.get(p, 0)
            if r == fullr or c == fullc:
                sets.append(X)
                if not want_sets:
                    return k, sets
        if sets:
            return k, sets
    return None, []


def from_design(path):
    from rect import load, Rect
    d, I, P = load(path)
    R = Rect(I, P)
    rows = [R.W.pos[b] for b in R.B]
    cols = [R.W.pos[a] for a in R.A]
    cell = []
    for b in R.B:
        row = []
        for a in R.A:
            c = ""
            if I.lt(b, a):
                c += "s"
            if I.MA[a] >> b & 1:
                c += "A"
            if I.MB[b] >> a & 1:
                c += "B"
            row.append(c)
        cell.append(row)
    return rows, cols, cell, R


if __name__ == "__main__":
    for path in sys.argv[1:]:
        rows, cols, cell, R = from_design(path)
        k, sets = cover_number(rows, cols, cell, kmax=7, want_sets=True)
        print(path, "n", len(rows), "m", len(cols), "guaranteed cover number", k, "sets", len(sets))
        for X in sets[:10]:
            print("   ", X)
