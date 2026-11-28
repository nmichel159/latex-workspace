"""Find planted instances (ties on both sides) where the primal column mode needs many elements, and show why.

Usage: inspect_big.py SEED SECONDS LOG
For each instance with primal k > 12: positions of the classes of A_P, the thresholds, the chosen middle rows, the
uncovered classes with their positions and, for each uncovered class with a regular element c, l(c), r(c) and whether
Fact 2.2 (configurations 1, 2 with a common C'(t)) applies with t, t' of the formula.
"""
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gp_core  # noqa: E402,F401
from gp_core import analyse, classes, T_atom, INF  # noqa: E402
from zz_core import Budget, bits  # noqa: E402
from zz_design import BASES  # noqa: E402
from zz_proof import Walk  # noqa: E402
from run_planted import design_move, inst_move  # noqa: E402

BUDGET = 60_000


def detail(I, P, res, out):
    W = Walk(I, P)
    pos = W.pos
    A = sorted(W.A, key=lambda a: pos[a])
    B = sorted(W.B, key=lambda b: pos[b])
    out.write("q %d  l* %s r* %s  nA %d nB %d\n" % (len(P) - 1, res["l*"], res["r*"], len(A), len(B)))
    cA = classes(I, A)
    out.write("A classes: %s\n" % [[pos[a] for a in c] for c in cA if len(c) > 1])
    cB = classes(I, B)
    out.write("B classes: %s\n" % [[pos[b] for b in c] for c in cB if len(c) > 1])
    k, good, nreg, pt, pt2 = res["col_first"]
    t = W.W[pt]
    t2 = W.W[pt2]
    out.write("middle pair positions %d %d; Pos[t] %s Pos[t'] %s\n" % (pt, pt2, W.Pos(t), W.Pos(t2)))
    D = I.ER(t, t2) & T_atom(I, t) & T_atom(I, t2)
    inside = [a for a in A if D >> a & 1]
    ls, rs = res["l*"], res["r*"]
    for c in classes(I, inside):
        info = []
        for a in c:
            ps = [pos[b] for b in bits(W.C(a))]
            la = min(ps) if ps else INF
            ra = max(ps) if ps else -INF
            reg = la <= ls and ra >= rs
            info.append("%d%s(l=%s,r=%s,Ct=%d,Ct'=%d)" % (pos[a], "R" if reg else "", la if la < INF else "inf",
                                                       ra if ra > -INF else "-inf", W.Cp(t) >> a & 1, W.Cp(t2) >> a & 1))
        out.write("  uncovered class: %s\n" % " ".join(info))
    out.flush()


def main():
    seed, secs, log = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
    rng = random.Random(seed)
    out = open(log, "w", encoding="utf-8")
    t0 = time.time()
    found = 0
    while time.time() - t0 < secs and found < 4:
        b = rng.choice(["B", "A", "stair", "ties", "small", "mix", "cross", "allstrict", "kappa", "two", "margin2", "far2"])
        d = BASES[b](rng)
        for step in range(60):
            if step:
                d2 = d.copy()
                if design_move(d2, rng) == "none":
                    continue
            else:
                d2 = d
            I, P = d2.build()
            if not I.p2():
                continue
            try:
                if I.shortest_walk(bound=len(P) - 1, budget=BUDGET) is not None:
                    continue
            except Budget:
                continue
            d = d2
            for _ in range(rng.randint(0, 30)):
                try:
                    kind, J = inst_move(I, P, rng)
                except Exception:  # noqa: BLE001
                    continue
                if J is None or not J.p2():
                    continue
                try:
                    if J.shortest_walk(bound=len(P) - 1, budget=BUDGET) is not None:
                        continue
                except Budget:
                    continue
                I = J
            for JJ, Pw, tag in ((I, P, "P"), (I, list(P)[::-1], "Prev"), (I.reversed_instance(), P, "dual")):
                res = analyse(JJ, Pw)
                if res.get("mode") == "column" and res["k"] > 12:
                    found += 1
                    out.write("=== base %s %s k %d (primal k %s, dual k %s)\n" % (
                        b, tag, res["k"], analyse(I, P).get("k"), analyse(I.reversed_instance(), P).get("k")))
                    detail(JJ, Pw, res, out)
                    json.dump(dict(m=JJ.m, UP=JJ.UP, edges=sorted(JJ.edges), u=JJ.u, v=JJ.v, P=list(Pw), names=JJ.names,
                                   frame=tag), open(log + ".%d.json" % found, "w"))
                    break
            if found >= 4 or time.time() - t0 > secs:
                break
    out.write("END %.0f s found %d\n" % (time.time() - t0, found))


if __name__ == "__main__":
    main()
