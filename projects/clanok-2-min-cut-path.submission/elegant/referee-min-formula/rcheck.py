"""Referee checks of min-formula.md, Lemma 3.1 and Lemma 3.3, on one ZZ instance and one shortest valid walk.

Written from the statements in min-formula.md and the definitions of main.tex (sec:pa-detours, def:pa-atoms); independent of zz_proof.Walk.
The walk P is a list of elements, either from u to v or from v to u; labels follow def:zz-valid (the end u is low).
check() raises Fail when a claim fails under its hypothesis, and records counts (how often the claim was non-vacuous) in a Counter.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKS = os.path.normpath(os.path.join(HERE, "..", "..", "checks"))
if CHECKS not in sys.path:
    sys.path.insert(0, CHECKS)
from zz_core import Inst, bits  # noqa: E402,F401


class Fail(Exception):
    pass


def chk(c, msg):
    if not c:
        raise Fail(msg)


def mask(S):
    r = 0
    for x in S:
        r |= 1 << x
    return r


def check(I, P, st, tag="", examples=None):
    """Lemma 3.1 and Lemma 3.3 of min-formula.md for the walk P, assumed shortest (the caller verifies that)."""
    q = len(P) - 1
    labels = I.label_of(P)
    chk(I.is_valid_walk(P, labels), "P not valid")
    pos = {}
    for i, x in enumerate(P):
        chk(x not in pos, "repeated element on P")
        pos[x] = i
    lows = [P[i] for i in range(q + 1) if labels[i] == "L"]
    highs = [P[i] for i in range(q + 1) if labels[i] == "H"]
    A = [h for h in highs if not any(I.lt(e, h) for e in highs)]
    B = [f for f in lows if not any(I.lt(f, g) for g in lows)]
    LP = I.dn(mask(lows))
    UP = I.up(mask(highs))
    NU = I.ALL & ~UP
    st[tag + "walks checked"] += 1

    # ---------------- Lemma 3.1
    D1 = I.dn(mask(B))
    D2 = I.ALL & ~I.up(mask(A))
    chk(D1 == LP, "L3.1: dn B_P != L_P")
    chk(D2 == NU, "L3.1: Q - up A_P != Q - U_P")
    for D in (D1, D2):
        chk(I.is_downset(D), "L3.1: not a down-set")
        chk(LP & ~D == 0 and D & UP == 0, "L3.1: not between L_P and Q - U_P")
        chk(D >> I.u & 1 and not D >> I.v & 1, "L3.1: u, v")
        chk(I.connected_in_GD(D), "L3.1: u, v not connected in G_D")

    def far(S):
        return any(abs(pos[x] - pos[y]) >= 6 for x in S for y in S if x != y)

    for nm, S in (("A_P", A), ("B_P", B)):
        if far(S):
            st[tag + "L3.1b %s has a far pair" % nm] += 1
        else:
            chk(len(S) <= 3, "L3.1b: %s has no far pair but %d elements" % (nm, len(S)))
            st[tag + "L3.1b %s no far pair, |%s| = %d" % (nm, nm, len(S))] += 1
    tiefree = (not any(I.tied(x, y) for x in A for y in A if x != y)) and (not any(I.tied(x, y) for x in B for y in B if x != y))
    st[tag + ("P tie-free (A_P, B_P)" if tiefree else "P with ties in A_P or B_P")] += 1

    # ---------------- Lemma 3.3 and its dual
    for side, S, T, M, same in (("C(a)", A, B, I.MA, highs), ("C'(b)", B, A, I.MB, lows)):
        for a in S:
            tied_others = [e for e in same if e != a and I.tied(e, a)]
            hyp = not tied_others                 # weakest hypothesis used by the proof: a is tied with no other high (low)
            Pos = {pos[e] for e in same if I.tied(e, a)}
            if hyp:
                chk(Pos == {pos[a]}, "L3.3: Pos[a] != {pos a} in the tie-free case")
            C = [b for b in T if M[a] >> b & 1]
            left = [pos[b] for b in C if pos[b] < pos[a]]
            right = [pos[b] for b in C if pos[b] > pos[a]]
            if not (left and right):
                if C:
                    st[tag + "L3.3 %s one-sided, nonempty" % side] += 1
                continue
            span = max(right) - min(left)        # largest distance of a pair on opposite sides
            if hyp:
                st[tag + "L3.3 %s two-sided (hypothesis holds)" % side] += 1
                chk(span <= 4, "L3.3: two-sided contacts at distance %d" % span)
                chk(all(abs(pos[b] - pos[a]) in (1, 3) for b in C), "L3.3: a contact outside pos +- 1, 3")
                chk(len(C) <= 4, "L3.3: |C| > 4")
                st[tag + "L3.3 %s two-sided |C| = %d" % (side, len(C))] += 1
                st[tag + "L3.3 %s two-sided span = %d" % (side, span)] += 1
                if not tiefree:
                    st[tag + "L3.3 %s two-sided, element tie-free but P has ties" % side] += 1
            else:
                st[tag + "L3.3 %s two-sided, hypothesis fails" % side] += 1
                if span > 4:
                    st[tag + "L3.3 %s conclusion fails without hypothesis" % side] += 1
                    k = tag + "L3.3 %s conclusion fails without hypothesis, largest span" % side
                    st[k] = max(st[k], span)
                    if examples is not None and len(examples) < 5:
                        examples.append(dict(tag=tag, side=side, a=a, posa=pos[a], C=[(b, pos[b]) for b in C],
                                             tied=[(e, pos[e]) for e in tied_others]))
    return dict(A=A, B=B, pos=pos, tiefree=tiefree)
