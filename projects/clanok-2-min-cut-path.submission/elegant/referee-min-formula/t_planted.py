"""Planted families of checks/zz_design.py with hill climbing; every accepted state is checked by rcheck.check on P, on P reversed, on the
reversed instance, and on other shortest walks.  Moves: design_move / near_move and inst_move of checks/run_planted.py (imported, read only),
and own attack moves aimed at Lemma 3.3:
  far2S: two contacts b, b' in C(a) on opposite sides of a high a, at walk distance >= 6 (accepted only if P stays shortest);
  far2T: the dual, two elements of C'(b) on opposite sides of a low b;
  tieS / tieT: first tie a with a high (b with a low) outside the interval, then the same attack (shows whether the tie-free hypothesis is needed).
Usage: t_planted.py SEED SECONDS MOVES LOG [BASES comma separated]
"""
import json
import os
import random
import sys
import time
from collections import Counter

import rcheck
from rcheck import Fail

sys.path.insert(0, rcheck.CHECKS)
from zz_core import Budget, ClaimFail  # noqa: E402
from zz_design import BASES, near_move  # noqa: E402
from run_planted import design_move, inst_move  # noqa: E402

BUDGET = 60_000


def walkpos(d, I, P):
    """Word position -> walk position, for core members."""
    wp = {}
    idx = {x: i for i, x in enumerate(P)}
    for p, x in I.el.items():
        if d.role[p - 1] == "core":
            wp[p] = idx[x]
    return wp


def attack(d, rng, kind):
    I, P = d.build()
    wp = walkpos(d, I, P)
    Es = [p for p in wp if d.word[p - 1] == "E"]
    Fs = [p for p in wp if d.word[p - 1] == "F"]
    if kind in ("far2S", "tieS", "near2S"):
        mid, oth = Es, Fs
    else:
        mid, oth = Fs, Es
    if not mid or len(oth) < 2:
        return "none"
    for _ in range(30):
        a = rng.choice(mid)
        L = [b for b in oth if wp[b] < wp[a]]
        Rr = [b for b in oth if wp[b] > wp[a]]
        if kind.startswith("near"):
            L = [b for b in L if wp[a] - wp[b] <= 3]
            Rr = [b for b in Rr if wp[b] - wp[a] <= 3]
        if not L or not Rr:
            continue
        b, b2 = rng.choice(L), rng.choice(Rr)
        if kind.startswith("near"):
            if wp[b2] - wp[b] > 4:
                continue
        elif wp[b2] - wp[b] < 6:
            continue
        if kind in ("tieS", "tieT"):
            out = [p for p in mid if p != a and (wp[p] < wp[b] or wp[p] > wp[b2]) and d.cls[p - 1] != d.cls[a - 1]]
            if not out:
                continue
            d.tie(a, rng.choice(out))
        if kind in ("far2S", "tieS", "near2S"):
            d.S[a] |= {b, b2}
        else:
            d.T[a] |= {b, b2}
        return kind
    return "none"


def run_checks(I, P, st, tag, ex):
    J = I.reversed_instance()
    for nm, K, Q in (("id", I, P), ("rev", I, P[::-1]), ("op", J, P), ("oprev", J, P[::-1])):
        rcheck.check(K, Q, st, "", ex)


def shortest_ok(I, P):
    try:
        return I.shortest_walk(bound=len(P) - 1, budget=BUDGET) is None
    except Budget:
        return None


def main():
    seed, secs, moves, logf = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    bases = sys.argv[5].split(",") if len(sys.argv) > 5 and sys.argv[5] != "every" else [b for b in BASES if b != "all"]
    notie = len(sys.argv) > 6 and sys.argv[6] == "notie"
    attacks = ["far2S", "far2T", "near2S", "near2T"] + ([] if notie else ["tieS", "tieT"])
    rng = random.Random(seed)

    def has_ties(I, P):
        q = len(P) - 1
        lab = I.label_of(P)
        hs = [P[i] for i in range(q + 1) if lab[i] == "H"]
        ls = [P[i] for i in range(q + 1) if lab[i] == "L"]
        A = [h for h in hs if not any(I.lt(e, h) for e in hs)]
        B = [f for f in ls if not any(I.lt(f, g) for g in ls)]
        return any(I.tied(x, y) for S in (A, B) for x in S for y in S if x != y)
    st, acc, rej = Counter(), Counter(), Counter()
    ex = []
    fails = []
    t0 = time.time()
    rounds = 0

    def save():
        with open(logf, "w", encoding="utf-8") as lg:
            print("seed", seed, "rounds", rounds, "time", round(time.time() - t0, 1), file=lg)
            print("accepted", dict(sorted(acc.items())), file=lg)
            print("rejected", dict(sorted(rej.items())), file=lg)
            for k in sorted(st):
                print(k, st[k], file=lg)
            print("examples (hypothesis fails):", json.dumps(ex), file=lg)
            print("FAILURES:", fails[:8] if fails else "none", file=lg)

    def checked(I, P, tag):
        try:
            run_checks(I, P, st, tag, ex)
        except (Fail, ClaimFail) as e:
            fails.append((tag, str(e)))
            with open(logf + ".fail%d.json" % len(fails), "w", encoding="utf-8") as f:
                json.dump(dict(m=I.m, up=[hex(x) for x in I.UP], edges=sorted(I.edges), u=I.u, v=I.v, P=P, fail=str(e)), f)

    while time.time() - t0 < secs:
        base = bases[rounds % len(bases)]
        rounds += 1
        d = BASES[base](rng)
        I, P = d.build()
        I.validate()
        if not I.p2():
            st["base: P2 fails"] += 1
            continue
        ok = shortest_ok(I, P)
        if not ok:
            st["base: not shortest or budget"] += 1
            continue
        st["base verified " + base] += 1
        checked(I, P, "base")
        for mv in range(moves):
            if time.time() - t0 > secs:
                break
            d2 = d.copy()
            r = rng.random()
            if r < 0.35:
                kind = attack(d2, rng, rng.choice(attacks))
            else:
                kind = design_move(d2, rng)
            if kind == "none":
                continue
            I2, P2 = d2.build()
            if not I2.p2():
                rej["D " + kind + " (P2)"] += 1
                continue
            if notie and has_ties(I2, P2):
                rej["D " + kind + " (ties, notie mode)"] += 1
                continue
            ok = shortest_ok(I2, P2)
            if ok is None:
                rej["D " + kind + " (budget)"] += 1
                continue
            if not ok:
                rej["D " + kind] += 1
                continue
            acc["D " + kind] += 1
            d, I, P = d2, I2, P2
            checked(I, P, "dmove")
        for mv in range(moves):
            if time.time() - t0 > secs:
                break
            try:
                kind, J = inst_move(I, P, rng)
            except ClaimFail:
                continue
            if J is None:
                continue
            if notie and has_ties(J, P):
                rej["I " + kind + " (ties, notie mode)"] += 1
                continue
            ok = shortest_ok(J, P)
            if not ok:
                rej["I " + kind] += 1
                continue
            acc["I " + kind] += 1
            I = J
            checked(I, P, "imove")
        try:
            others = I.all_shortest(len(P) - 1, cap=8)
        except RecursionError:
            others = []
        for Q in others:
            if Q != P:
                st["other shortest walks"] += 1
                checked(I, Q, "other")
        save()
    save()


if __name__ == "__main__":
    main()
