"""Referee 2026-11-08: the proof of thm:pa-formulas of the integrated text (strict down-sets, crossing ranges, at most 24 elements),
implemented step by step with an assert per claim, on planted instances of checks/zz_design.py (imported read-only).

Usage: python s6_proof.py SEED SECONDS LOG
"""
import json
import os
import random
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKS = os.path.normpath(os.path.join(HERE, "..", "..", "checks"))
sys.path.insert(0, CHECKS)
from zz_core import Budget, ClaimFail, bits, popcnt, rev_walk  # noqa: E402
from zz_design import BASES  # noqa: E402
from run_planted import design_move, inst_move  # noqa: E402

INF = 10 ** 9
BUDGET = 60_000


class Fail(Exception):
    pass


def ok(c, msg):
    if not c:
        raise Fail(msg)


def strict_dn(I, x):
    return I.DN[x] & ~I.CL[x]


def setup(I, P):
    lab = I.label_of(P)
    q = len(P) - 1
    pos = {}
    for i, x in enumerate(P):
        ok(x not in pos, "lem:zz-valid(d): repeated element")
        pos[x] = i
    highs = [x for i, x in enumerate(P) if lab[i] == "H"]
    lows = [x for i, x in enumerate(P) if lab[i] == "L"]
    HM = sum(1 << x for x in highs)
    LM = sum(1 << x for x in lows)
    AP = [x for x in highs if not any(I.lt(y, x) for y in highs)]
    BP = [x for x in lows if not any(I.lt(x, y) for y in lows)]
    UP = I.up(HM)
    LP = I.dn(LM)
    ok(UP & LP == 0, "U_P and L_P disjoint")
    ok(I.up(sum(1 << a for a in AP)) == UP and I.dn(sum(1 << b for b in BP)) == LP, "lem:pa-basic(a)")
    return dict(q=q, pos=pos, highs=highs, lows=lows, AP=AP, BP=BP, UP=UP, LP=LP,
                APm=sum(1 << a for a in AP), BPm=sum(1 << b for b in BP))


def lemma_checks(I, W, st):
    """lem:pa-one(c) and lem:pa-atoms(a)-(c) for all far pairs."""
    pos, AP, BP, UP, LP = W["pos"], W["AP"], W["BP"], W["UP"], W["LP"]
    for x in range(I.m):
        if not LP >> x & 1:
            S = [a for a in AP if I.MB[x] >> a & 1]
            for a in S:
                for b in S:
                    ok(abs(pos[a] - pos[b]) <= 4, "lem:pa-one(c)")
        if not UP >> x & 1:
            S = [b for b in BP if I.MA[x] >> b & 1]
            for a in S:
                for b in S:
                    ok(abs(pos[a] - pos[b]) <= 4, "lem:pa-one(c) dual")
    for i, a1 in enumerate(AP):
        D = strict_dn(I, a1)
        ok(D & UP == 0, "lem:pa-atoms(c) misses U_P")
        for b in BP:
            if I.lt(b, a1):
                ok(D >> b & 1, "lem:pa-atoms(c) contains b < a")
        for a2 in AP[i + 1:]:
            if abs(pos[a1] - pos[a2]) >= 6:
                F = I.FR(a1, a2)
                ok(F & UP == 0, "lem:pa-atoms(a) misses U_P")
                for b in BP:
                    if not (I.MA[a1] >> b & 1 or I.MA[a2] >> b & 1):
                        ok(F >> b & 1, "lem:pa-atoms(a) contains b")
                st["far pairs A checked"] += 1
    for i, b1 in enumerate(BP):
        for b2 in BP[i + 1:]:
            if abs(pos[b1] - pos[b2]) >= 6:
                E = I.ER(b1, b2)
                ok(E & LP == LP, "lem:pa-atoms(b) contains L_P")
                for a in AP:
                    if not (I.MB[b1] >> a & 1 or I.MB[b2] >> a & 1):
                        ok(not E >> a & 1, "lem:pa-atoms(b) misses a")
                st["far pairs B checked"] += 1


def stage0(I, P, keys, swap):
    """Thresholds, E_0, H_0, F*, E*, R_0, C_0.  keys: four tie-breaking dicts; swap: the reversal reading of the text."""
    W = setup(I, P)
    pos, AP, BP, UP, LP = W["pos"], W["AP"], W["BP"], W["UP"], W["LP"]
    C = {a: [b for b in BP if I.MA[a] >> b & 1] for a in AP}
    Cp = {b: [a for a in AP if I.MB[b] >> a & 1] for b in BP}
    ell = {a: min([pos[b] for b in C[a]], default=INF) for a in AP}
    r = {a: max([pos[b] for b in C[a]], default=-INF) for a in AP}
    sig = {b: min([pos[a] for a in Cp[b]], default=INF) for b in BP}
    tau = {b: max([pos[a] for a in Cp[b]], default=-INF) for b in BP}
    kL, kR, kS, kT = keys
    if swap:
        kL, kR, kS, kT = kR, kL, kT, kS
    ordL = sorted(AP, key=lambda a: (-ell[a], kL[a]))
    ordR = sorted(AP, key=lambda a: (r[a], kR[a]))
    ordS = sorted(BP, key=lambda b: (-sig[b], kS[b]))
    ordT = sorted(BP, key=lambda b: (tau[b], kT[b]))

    def pair(first4):
        s = sorted(first4, key=lambda x: pos[x])
        ok(pos[s[-1]] - pos[s[0]] >= 6, "far pair from four elements")
        return s[0], s[-1]

    ls, rs, ss, ts = ell[ordL[3]], r[ordR[3]], sig[ordS[3]], tau[ordT[3]]
    aL, aR, bS, bT = pair(ordL[:4]), pair(ordR[:4]), pair(ordS[:4]), pair(ordT[:4])
    FRl, FRr = I.FR(*aL), I.FR(*aR)
    ERs, ERt = I.ER(*bS), I.ER(*bT)
    for b in BP:
        if pos[b] < ls:
            ok(FRl >> b & 1, "FR_l contains b with pos < l*")
        if pos[b] > rs:
            ok(FRr >> b & 1, "FR_r contains b with pos > r*")
    for a in AP:
        if pos[a] < ss:
            ok(not ERs >> a & 1, "ER_s misses a with pos < s*")
        if pos[a] > ts:
            ok(not ERt >> a & 1, "ER_t misses a with pos > t*")
    ok(FRl & UP == 0 and FRr & UP == 0 and ERs & LP == LP and ERt & LP == LP, "atoms of the thresholds")
    Apos = {pos[a]: a for a in AP}
    Bpos = {pos[b]: b for b in BP}
    E0 = set(ordL[:3]) | set(ordR[:3]) | {Apos[p] for p in (ss, ss + 2, ss + 4, ts - 4, ts - 2, ts) if p in Apos}
    H0 = set(ordS[:3]) | set(ordT[:3]) | {Bpos[p] for p in (ls, ls + 2, ls + 4, rs - 4, rs - 2, rs) if p in Bpos}
    ok(len(E0) <= 12 and len(H0) <= 12, "|E_0|, |H_0| <= 12")
    E0m = sum(1 << x for x in E0)
    H0m = sum(1 << x for x in H0)
    Fs = FRl | FRr | I.dn(H0m)
    Es = ERs & ERt & ~I.up(E0m)
    ok(Fs & UP == 0 and Es & LP == LP, "F* misses U_P, E* contains L_P")
    R0 = [a for a in AP if Es >> a & 1]
    C0 = [b for b in BP if not Fs >> b & 1]
    return dict(W=W, C=C, Cp=Cp, ell=ell, r=r, sig=sig, tau=tau, ls=ls, rs=rs, ss=ss, ts=ts, aL=aL, aR=aR, bS=bS, bT=bT,
                E0=E0, H0=H0, Fs=Fs, Es=Es, R0=R0, C0=C0, E0m=E0m, H0m=H0m)


def classes(I, elems, W, high):
    """Classes (frozensets) of the given elements; a class holds the highs (or lows) tied with an element."""
    pool = W["highs"] if high else W["lows"]
    out = {}
    for x in elems:
        out[x] = frozenset(y for y in pool if I.tied(x, y))
    return out


def check_result(I, W, D, kind, nelem, st):
    ok(I.is_downset(D), kind + ": down-set")
    ok(D & W["BPm"] == W["BPm"], kind + ": contains B_P")
    ok(D & W["APm"] == 0, kind + ": misses A_P")
    ok(D & W["LP"] == W["LP"] and D & W["UP"] == 0, kind + ": between L_P and Q - U_P")
    ok(I.connected_in_GD(D), kind + ": u, v connected in G_D")
    lim = 22 if kind.startswith("F") else 24
    ok(nelem <= lim, kind + ": at most %d elements" % lim)
    st["result " + kind] += 1
    st["max elements " + kind[0]] = max(st["max elements " + kind[0]], nelem)


def proof(I, P, rng, st):
    W = setup(I, P)
    lemma_checks(I, W, st)
    AP, BP = W["AP"], W["BP"]
    if len(AP) <= 3:
        check_result(I, W, I.ALL & ~I.up(W["APm"]), "E |A_P|<=3", len(AP), st)
        return
    if len(BP) <= 3:
        check_result(I, W, I.dn(W["BPm"]), "F |B_P|<=3", len(BP), st)
        return
    elems = set(AP) | set(BP)
    keys = [{x: rng.random() for x in elems} for _ in range(4)]
    s = stage0(I, P, keys, False)
    W = s["W"]
    pos, q = W["pos"], W["q"]
    if not s["C0"]:
        check_result(I, W, s["Fs"], "F C_0 empty", 4 + len(s["H0"]), st)
        return
    if not s["R0"]:
        check_result(I, W, s["Es"], "E R_0 empty", 4 + len(s["E0"]), st)
        return
    ls, rs, ss, ts = s["ls"], s["rs"], s["ss"], s["ts"]
    ok(max(abs(ls), abs(rs), abs(ss), abs(ts)) < INF, "thresholds are positions")
    R0, C0 = s["R0"], s["C0"]
    clR = classes(I, R0, W, True)
    clC = classes(I, C0, W, False)
    R0s, C0s = set(R0), set(C0)
    for a in R0:
        ok(clR[a] <= R0s, "class of a in R_0")
        for e in clR[a]:
            ok(ss + 6 <= pos[e] <= ts - 6, "eq:pa-ranges-r Pos")
        ok(s["ell"][a] <= ls and s["r"][a] >= rs, "eq:pa-ranges-r l, r")
    for h in C0:
        ok(clC[h] <= C0s, "class of h in C_0")
        for f in clC[h]:
            ok(ls + 6 <= pos[f] <= rs - 6, "eq:pa-ranges-c Pos")
        ok(s["sig"][h] <= ss and s["tau"][h] >= ts, "eq:pa-ranges-c sigma, tau")
    ok(ts - ss >= 12 and rs - ls >= 12, "ranges have length >= 12")
    for h in C0:
        ok(any(not (ss <= pos[f] <= ts) for f in clC[h]), "crossing: class of C_0 outside [s*, t*]")
    for a in R0:
        ok(any(not (ls <= pos[e] <= rs) for e in clR[a]), "crossing: class of R_0 outside [l*, r*]")
    first = ss < ls and ts < rs
    second = ls < ss and rs < ts
    ok(first or second, "crossing ranges: one of the two cases")
    if second:
        st["second case (reversed)"] += 1
        P2 = rev_walk(P)
        s2 = stage0(I, P2, keys, True)
        for k in ("E0", "H0", "Fs", "Es"):
            ok(s2[k] == s[k], "reversal keeps " + k)
        ok(set(s2["R0"]) == R0s and set(s2["C0"]) == C0s, "reversal keeps R_0, C_0")
        ok((s2["ls"], s2["rs"], s2["ss"], s2["ts"]) == (q - rs, q - ls, q - ts, q - ss), "reversal maps thresholds")
        s, P = s2, P2
        W = s["W"]
        pos = W["pos"]
        ls, rs, ss, ts = s["ls"], s["rs"], s["ss"], s["ts"]
        ok(ss < ls and ts < rs, "reversal gives the first case")
    else:
        st["first case"] += 1
    for h in C0:
        ok(any(pos[f] > ts for f in clC[h]), "class of C_0 has a position > t*")
    # property (star), brute force
    C, Cp = s["C"], s["Cp"]
    for a in R0:
        for h in C0:
            if I.leq(h, a):
                continue
            Z = {pos[e] for e in clR[a]} | {pos[f] for f in clC[h]}
            for x in Cp[h]:
                if x not in R0s:
                    continue
                for y in C[a]:
                    if y not in C0s:
                        continue
                    lo, hi = sorted((pos[x], pos[y]))
                    ok(any(lo <= z <= hi for z in Z), "property (star)")
                    st["star instances"] += 1
    # one more far pair
    reps = {}
    for a in R0:
        reps.setdefault(clR[a], a)
    cls = sorted(reps, key=lambda c: max(pos[e] for e in c))
    if len(cls) <= 4:
        Ak = sum(1 << reps[c] for c in cls)
        D = s["Es"] & ~I.up(Ak)
        check_result(I, W, D, "E R_0 <= 4 classes", 4 + len(s["E0"]) + len(cls), st)
        return
    kap = cls[:4]
    Ak = sum(1 << reps[c] for c in kap)
    pstar = max(pos[e] for e in kap[3])
    for h in C0:
        ok(any(pos[f] > pstar for f in clC[h]), "class of C_0 in the tail")
    a1 = max(kap[0], key=lambda e: pos[e])
    a2 = max(kap[3], key=lambda e: pos[e])
    ok(pos[a2] - pos[a1] >= 6, "a_1, a_2 far pair")
    F1 = s["Fs"] | I.FR(a1, a2) | strict_dn(I, a1) | strict_dn(I, a2)
    ok(F1 & W["UP"] == 0, "F^1 misses U_P")
    C1 = {}
    for h in C0:
        c = clC[h]
        inside = [f for f in c if F1 >> f & 1]
        ok(len(inside) in (0, len(c)), "class of C_0 wholly in or out of F^1")
        if not inside:
            C1.setdefault(c, h)
    for c in C1:
        for h in c:
            ok(I.MA[a1] >> h & 1 or I.MA[a2] >> h & 1, "class of C_1 in C(a_1) or C(a_2)")
            ok(not I.leq(h, a1) and not I.leq(h, a2), "eq:pa-not-below")
    if len(C1) <= 4:
        H1 = sum(1 << C1[c] for c in C1)
        D = F1 | I.dn(H1)
        check_result(I, W, D, "F Shape A", 6 + len(s["H0"]) + len(C1), st)
        return
    st["Shape B: |C_1|"] = max(st["Shape B: |C_1|"], len(C1))
    for trial in range(3):
        five = rng.sample(list(C1), 5)
        hs = sorted((rng.choice(sorted(c)) for c in five), key=lambda x: pos[x])
        h1, h3, h0, h2, h4 = hs
        ok(pos[h2] - pos[h1] >= 6 and pos[h4] - pos[h3] >= 6, "Shape B far pairs")
        D = s["Es"] & I.ER(h1, h2) & I.ER(h3, h4) & ~I.up(Ak)
        check_result(I, W, D, "E Shape B", 8 + len(s["E0"]) + 4, st)


def test_all(I, P, rng, st, fails, tag):
    J = I.reversed_instance()
    for name, (K, W) in {"I,P": (I, P), "I,revP": (I, rev_walk(P)), "J,revP": (J, rev_walk(P)), "J,P": (J, P)}.items():
        try:
            proof(K, W, rng, st)
            st["proof runs"] += 1
        except Fail as e:
            fails.append((tag, name, str(e)))
            st["FAIL " + str(e)] += 1


def main():
    seed, secs, logf = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
    rng = random.Random(seed)
    st = Counter()
    fails = []
    t0 = time.time()
    bases = ["B", "A", "stair", "ties", "small", "mix", "cross", "allstrict", "kappa", "two"]
    bases = [b for b in bases if b in BASES]
    last = 0
    while time.time() - t0 < secs:
        base = rng.choice(bases)
        d = BASES[base](rng)
        I, P = d.build()
        I.validate()
        if not I.p2():
            st["base: P2 fails"] += 1
            continue
        try:
            if I.shortest_walk(bound=len(P) - 1, budget=BUDGET) is not None:
                st["base: not shortest"] += 1
                continue
        except Budget:
            st["base: budget"] += 1
            continue
        st["instances " + base] += 1
        test_all(I, P, rng, st, fails, base)
        for mv in range(40):
            if time.time() - t0 > secs:
                break
            d2 = d.copy()
            kind = design_move(d2, rng)
            if kind == "none":
                continue
            I2, P2 = d2.build()
            if not I2.p2():
                continue
            try:
                if I2.shortest_walk(bound=len(P2) - 1, budget=BUDGET) is not None:
                    continue
            except Budget:
                continue
            d, I, P = d2, I2, P2
            if mv % 5 == 0:
                test_all(I, P, rng, st, fails, base + "+d")
        for mv in range(40):
            if time.time() - t0 > secs:
                break
            try:
                kind, J = inst_move(I, P, rng)
            except ClaimFail:
                continue
            if J is None:
                continue
            try:
                if J.shortest_walk(bound=len(P) - 1, budget=BUDGET) is not None:
                    continue
            except Budget:
                continue
            I = J
            if mv % 5 == 0:
                test_all(I, P, rng, st, fails, base + "+i")
        test_all(I, P, rng, st, fails, base + "+end")
        if time.time() - last > 30:
            last = time.time()
            with open(logf, "w") as f:
                json.dump({"seed": seed, "secs": round(time.time() - t0), "stats": dict(st), "fails": fails[:20]}, f, indent=1)
    with open(logf, "w") as f:
        json.dump({"seed": seed, "secs": round(time.time() - t0), "done": True, "stats": dict(st), "fails": fails[:20]}, f, indent=1)


if __name__ == "__main__":
    main()
