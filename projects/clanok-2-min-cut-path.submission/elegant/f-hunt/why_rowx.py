"""Why is extended row mode small?  For the frame of (I, P) (or of I^rev with --dual): rows outside FR_l | FR_r and, for
the best far pair (a, a') of A_P, how each of them is covered (FR(a, a') or strictly below a or a').
Usage: why_rowx.py INST.json [--dual]
"""
import itertools
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from check_record import load, classes  # noqa: E402
from zz_core import bits  # noqa: E402

INF = 10 ** 9
I, P, o = load(sys.argv[1])
if "--dual" in sys.argv:
    I = I.reversed_instance()
lab = I.label_of(P)
pos = {x: i for i, x in enumerate(P)}
highs = [x for i, x in enumerate(P) if lab[i] == "H"]
lows = [x for i, x in enumerate(P) if lab[i] == "L"]
hm = sum(1 << x for x in highs)
lm = sum(1 << x for x in lows)
A = [h for h in highs if I.DSTR[h] & hm == 0]
B = [b for b in lows if I.USTR[b] & lm == 0]
lpos, rpos = {}, {}
for a in A:
    ps = [pos[b] for b in B if I.MA[a] >> b & 1]
    lpos[a] = min(ps) if ps else INF
    rpos[a] = max(ps) if ps else -INF
ol = sorted(A, key=lambda a: (lpos[a], pos[a]), reverse=True)
orr = sorted(A, key=lambda a: (rpos[a], pos[a]))
f4 = sorted(ol[:4], key=lambda a: pos[a])
g4 = sorted(orr[:4], key=lambda a: pos[a])
ls, rs = lpos[ol[3]], rpos[orr[3]]
Fst = I.FR(f4[0], f4[-1]) | I.FR(g4[0], g4[-1])
left = [b for b in B if not Fst >> b & 1]
print("q", len(P) - 1, "|A_P|", len(A), "classes", len(classes(I, A)), "|B_P|", len(B), "classes", len(classes(I, B)))
print("l*", ls, "r*", rs, "threshold columns", [pos[a] for a in (f4[0], f4[-1], g4[0], g4[-1])])
print("rows outside FR_l | FR_r (positions):", sorted(pos[b] for b in left))
best = None
for a, a2 in itertools.combinations(sorted(A, key=lambda a: pos[a]), 2):
    if pos[a2] - pos[a] < 6:
        continue
    G = Fst | I.FR(a, a2) | I.DSTR[a] | I.DSTR[a2]
    rest = [b for b in B if not G >> b & 1]
    k = len({f4[0], f4[-1], g4[0], g4[-1], a, a2}) + len(classes(I, rest))
    if best is None or k < best[0]:
        best = (k, a, a2, rest)
k, a, a2, rest = best
print("best far pair", pos[a], pos[a2], "k", k, "rows left", sorted(pos[b] for b in rest))
for b in left:
    how = []
    if I.FR(a, a2) >> b & 1:
        how.append("FR (meets a above: %d, a' above: %d)" % (I.MA[a] >> b & 1, I.MA[a2] >> b & 1))
    if I.DSTR[a] >> b & 1:
        how.append("below a")
    if I.DSTR[a2] >> b & 1:
        how.append("below a'")
    print("  row at", pos[b], "class positions", sorted(pos[y] for y in lows if I.CL[b] >> y & 1), "covered by", how or "-")
