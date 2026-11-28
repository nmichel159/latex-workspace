"""Candidate obstruction to column mode with ties: classes {x_j, y_j} of columns with a row L_j between them.

Word: x_1 L_1 y_1 x_2 L_2 y_2 ... x_m L_m y_m  t_1 ... t_k  R_1 ... R_m      (E = column, F = row)
C(x_j) = C(y_j) = {L_j, R_j} (+ middle rows if AMID), every other cross pair: the column is a B-contact of the row.
Prints: shortest or not (exact solver), the construction of gp_core, and the guaranteed cover over all elements of A_P cup B_P.
Usage: tiepairs.py m k AMID
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gp_core  # noqa: E402,F401
from gen import Abs  # noqa: E402
from gp_core import analyse  # noqa: E402
from zz_core import Budget  # noqa: E402


def design(m, k, amid):
    word = []
    X, Y, L, T, R = [], [], [], [], []
    for j in range(m):
        X.append(len(word)); word.append("E")
        L.append(len(word)); word.append("F")
        Y.append(len(word)); word.append("E")
    for i in range(k):
        T.append(len(word)); word.append("F")
    for j in range(m):
        R.append(len(word)); word.append("F")
    d = Abs("".join(word))
    for j in range(m):
        d.tie(X[j], Y[j])
    for j in range(m):
        for e in (X[j], Y[j]):
            for f in d.F():
                if f in (L[j], R[j]) or (amid and f in T):
                    d.mA.add((e, f))
                else:
                    d.mB.add((f, e))
    return d


def main():
    m, k, amid = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    d = design(m, k, amid)
    I, P = d.build()
    print("m", I.m, "len P", len(P) - 1, "P2", I.p2())
    try:
        W = I.shortest_walk(bound=len(P) - 1, budget=400000)
        if W is None:
            print("P is shortest")
        else:
            print("shorter walk, length", len(W) - 1, [I.name(x) for x in W])
            return
    except Budget:
        print("budget")
        return
    res = analyse(I, P)
    print({x: res[x] for x in res})


if __name__ == "__main__":
    main()
