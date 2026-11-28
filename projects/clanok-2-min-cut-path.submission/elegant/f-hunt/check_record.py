"""Re-verify a saved instance of f-hunt from scratch.

Usage: check_record.py INST.json [INST.json ...] [--lk]

For each instance (keys m, UP, edges, u, v, P as written by fh_core.save_instance):
  1. the preorder and the edges satisfy def:zz-zz (zz_core.Inst.validate), P2 holds, P is a valid walk;
  2. no valid walk is shorter than P (exact solver zz_core.Inst.shortest_walk, large budget);
  3. the frame value of (I, P) and of (I^rev, P) is recomputed by an implementation written here from the definitions of
     f-hunt.md, Section 1 (independent of general-peeling/gp_core.py and checks/zz_proof.py): row thresholds, row mode,
     column mode with two and with three middle rows, extended row mode, trivial formula; every formula of each mode is
     checked to be a down-set that contains B_P and misses A_P;
  4. with --lk, the least number of distinct elements over all atoms of the article (k5-hunt/kh_core.py frontier test).
Prints F-value (larger frame) and E-value (smaller frame) and compares them with the values stored in the file.
"""
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKS = os.path.normpath(os.path.join(HERE, "..", "..", "checks"))
sys.path.insert(0, CHECKS)
from zz_core import Inst, bits  # noqa: E402

INF = 10 ** 9


def load(path):
    o = json.load(open(path, encoding="utf-8"))
    up = [int(x, 16) if isinstance(x, str) else x for x in o["UP"]]
    vv = o["v"] if isinstance(o["v"], int) else o["P"][-1]  # early files stored the frame values under "v"
    I = Inst(o["m"], up, [tuple(e) for e in o["edges"]], o["u"], vv, o.get("names"))
    return I, list(o["P"]), o


def classes(I, xs):
    out, seen = [], set()
    for x in xs:
        if x in seen:
            continue
        c = [y for y in xs if I.CL[x] >> y & 1]
        seen.update(c)
        out.append(c)
    return out


def frame_value(I, P):
    lab = I.label_of(P)
    pos = {x: i for i, x in enumerate(P)}
    assert len(pos) == len(P), "an element repeats on P"
    highs = [x for i, x in enumerate(P) if lab[i] == "H"]
    lows = [x for i, x in enumerate(P) if lab[i] == "L"]
    hm = sum(1 << x for x in highs)
    lm = sum(1 << x for x in lows)
    A = [h for h in highs if I.DSTR[h] & hm == 0]
    B = [b for b in lows if I.USTR[b] & lm == 0]
    Am = sum(1 << a for a in A)
    Bm = sum(1 << b for b in B)

    def good(D):
        return I.dn(D) == D and Bm & ~D == 0 and D & Am == 0

    clA, clB = classes(I, A), classes(I, B)
    triv = min(len(clA), len(clB))
    out = {"clA": len(clA), "clB": len(clB), "trivial": triv}
    if len(clA) <= 3 or len(clB) <= 3 or len(A) < 4:
        out["value"] = triv
        return out
    lpos, rpos = {}, {}
    for a in A:
        ps = [pos[b] for b in B if I.MA[a] >> b & 1]
        lpos[a] = min(ps) if ps else INF
        rpos[a] = max(ps) if ps else -INF
    ol = sorted(A, key=lambda a: (lpos[a], pos[a]), reverse=True)
    orr = sorted(A, key=lambda a: (rpos[a], pos[a]))
    ls, rs = lpos[ol[3]], rpos[orr[3]]
    f4 = sorted(ol[:4], key=lambda a: pos[a])
    g4 = sorted(orr[:4], key=lambda a: pos[a])
    thr = {f4[0], f4[-1], g4[0], g4[-1]}
    assert pos[f4[-1]] - pos[f4[0]] >= 6 and pos[g4[-1]] - pos[g4[0]] >= 6
    Fst = I.FR(f4[0], f4[-1]) | I.FR(g4[0], g4[-1])
    left = [b for b in B if not Fst >> b & 1]
    D = Fst
    for c in classes(I, left):
        D |= I.DN[c[0]]
    assert good(D), "row mode"
    row_k = len(thr) + len(classes(I, left))
    vals = [row_k]
    # extended row mode
    rowx = row_k
    if left:
        As = sorted(A, key=lambda a: pos[a])
        for a, a2 in itertools.combinations(As, 2):
            if pos[a2] - pos[a] < 6:
                continue
            G = Fst | I.FR(a, a2) | I.DSTR[a] | I.DSTR[a2]
            rest = classes(I, [b for b in B if not G >> b & 1])
            kk = len(thr | {a, a2}) + len(rest)
            if kk < rowx:
                for c in rest:
                    G |= I.DN[c[0]]
                assert good(G), "extended row mode"
                rowx = kk
    vals.append(rowx)
    # column modes
    def Pos(t):
        return [pos[y] for y in lows if I.CL[t] >> y & 1]
    middle = sorted([t for t in B if all(ls < p < rs for p in Pos(t))], key=lambda t: pos[t])
    T = {t: I.ALL & ~I.USTR[t] for t in middle}
    col2 = col3 = INF
    ER = {}
    for t, t2 in itertools.combinations(middle, 2):
        if pos[t2] - pos[t] >= 6:
            ER[(t, t2)] = I.ER(t, t2)
            Dc = ER[(t, t2)] & T[t] & T[t2]
            inside = classes(I, [a for a in A if Dc >> a & 1])
            for c in inside:
                Dc &= ~I.UP[c[0]]
            assert good(Dc), "column mode"
            col2 = min(col2, 2 + len(inside))
    for t, t2, t3 in itertools.combinations(middle, 3):
        if (t, t2) in ER and (t, t3) in ER and (t2, t3) in ER:
            Dc = ER[(t, t2)] & ER[(t, t3)] & ER[(t2, t3)] & T[t] & T[t2] & T[t3]
            inside = classes(I, [a for a in A if Dc >> a & 1])
            if 3 + len(inside) < col3:
                for c in inside:
                    Dc &= ~I.UP[c[0]]
                assert good(Dc), "column mode, three rows"
                col3 = 3 + len(inside)
    vals += [col2, col3]
    out.update(row=row_k, rowx=rowx, col2=col2 if col2 < INF else None, col3=col3 if col3 < INF else None,
               nmiddle=len(middle), wA=sum(1 for c in clA if len(c) > 1), wB=sum(1 for c in clB if len(c) > 1))
    out["best"] = min(vals)
    out["value"] = min(out["best"], triv)
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    lk = "--lk" in sys.argv
    for path in args:
        I, P, o = load(path)
        I.validate()
        assert I.p2(), "P2 fails"
        assert I.is_valid_walk(P, I.label_of(P)), "P is not a valid walk"
        shorter = I.shortest_walk(bound=len(P) - 1, budget=5_000_000)
        assert shorter is None, "a shorter valid walk exists: %s" % (shorter,)
        f1 = frame_value(I, P)
        f2 = frame_value(I.reversed_instance(), P)
        Fv, Ev = max(f1["value"], f2["value"]), min(f1["value"], f2["value"])
        msg = "%s: m %d, |P| - 1 = %d, P2 ok, P valid and shortest; F-value %d, E-value %d; primal %s; dual %s" % (
            os.path.basename(path), I.m, len(P) - 1, Fv, Ev, f1, f2)
        st = o.get("vals", o["v"] if isinstance(o["v"], list) else None)
        if st is not None:
            msg += "; stored %s %s" % (st, "MATCH" if sorted(st) == sorted([f1["value"], f2["value"]]) else
                                         "DIFFERS")
        print(msg, flush=True)
        if lk:
            sys.path.insert(0, HERE)
            from fh_core import least_k
            print("   least k over all atoms of the article: %s" % (least_k(I, 6, "article"),), flush=True)


if __name__ == "__main__":
    main()
