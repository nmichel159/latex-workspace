"""Long-run calibration of the agents. python agents_calib.py <talk> -> agents_calib.json
s: scale of the moves (a part of a daily move of the market returns within days, the agents' moves do not), rho: yearly return to the trend,
W: years of the past from which the growth is estimated (0 = all since 1871, -1 = half all, half the last 30).
Two folds: chosen on origins 1936-1975 and tested on 1976-2025 and the other way round; the deck uses the choice on all origins.
Score fixed before the run: mean CRPS relative to Monte Carlo (growth, bottom, time under water; 1, 5, 10, 30 years) + 1/2 mean |coverage of the 90 % band - 0.9|."""
import itertools
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import agents_curve as C
import agents_fit as A
import agents_long as L
import numpy as np
from scipy.signal import lfilter

GRID = list(itertools.product((0.75, 0.8, 0.85, 0.9, 0.95, 1.0), (0.0, 0.03, 0.06, 0.1), (0, 50, 30, -1)))


def growth(past, w):
    if w == -1:
        a, b = growth(past, 0), growth(past, 30)
        return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    p = past[-12 * w:] if w else past
    return p.mean() * 12, p.std() / np.sqrt(len(p)) * 12


def origin(a):
    o, B, SH, ph = a
    D, R = C.market()
    i = int(np.searchsorted(D, f"{o}-01-01"))
    past = np.array([x for m, x in SH if m < f"{o}-01"])
    k = ph.get(f"{o - 1}-12")
    start = -1 if k is None or k >= 2 else int(k == 1)
    g = np.random.default_rng(o)
    v, _ = C.vec()
    E = L.sim(v, 7560, np.zeros(L.N), B, start, 0.5, g).astype(float)
    z1, res = g.standard_normal(L.N), {}
    real = {y: L.stats(R[i:i + 252 * y, None])[:, 0] for y in L.YEARS if i + 252 * y <= len(R)}

    def add(name, W):
        res[name] = {y: [(A.crps(q, w), float((q < w).mean()), float(np.median(q)), float(w)) for q, w in zip(L.stats(W[:252 * y]), real[y])] for y in real}
    add("MC", past.mean() / 21 + R[:i].std() * g.standard_normal((7560, L.N)))
    for s, rho in itertools.product(*({x[j] for x in GRID} for j in (0, 1))):
        e = s * E
        if rho:
            c = lfilter([1], [1, -(1 - rho / 252)], e, axis=0)                 # deviation from the trend
            e = np.diff(c, axis=0, prepend=0)
        for w in {x[2] for x in GRID}:
            m, se = growth(past, w)
            add((s, rho, w), (m + se * z1) / 252 + e)
    return o, res


def table(rs, n):
    out = {}
    for y in L.YEARS:
        z = np.array([r[n][y] for _, r in rs if y in r[n]])
        out[y] = {"n": len(z), **{q: {"crps": z[:, j, 0].mean(), "v90": float(((z[:, j, 1] > 0.05) & (z[:, j, 1] < 0.95)).mean()), "odhad": float(z[:, j, 2].mean()), "skutocnost": float(np.median(z[:, j, 3])), "priemer": float(z[:, j, 3].mean())} for j, q in enumerate(("rast", "dno", "pod vrcholom"))}}
    return out


def score(rs, n, ref):
    t = table(rs, n)
    c = [(t[y][q]["crps"] / ref[y][q]["crps"], abs(t[y][q]["v90"] - 0.9)) for y in L.YEARS for q in ("rast", "dno", "pod vrcholom")]
    return float(np.mean([a for a, _ in c]) + 0.5 * np.mean([b for _, b in c]))


def show(lab, t):
    for y, o in t.items():
        print(lab, f"{y:2} r. n {o['n']}", *(f"{q}: odhad {o[q]['odhad']:.1f} skut. {o[q]['skutocnost']:.1f} (priem. {o[q]['priemer']:.1f}) v90 {o[q]['v90']:.2f} crps {o[q]['crps']:.2f}" for q in ("rast", "dno", "pod vrcholom")), sep=" | ", flush=True)


if __name__ == "__main__":
    SH = [x for x in L.shiller() if x[0] < "2026-10"]
    B, ph = L.build(sys.argv[1])
    with ProcessPoolExecutor(20) as ex:
        R = list(ex.map(origin, [(o, B, SH, ph) for o in range(1936, 2026)]))
    old = (1.0, 0.0, 0)
    F = {"early": [r for r in R if r[0] < 1976], "late": [r for r in R if r[0] >= 1976], "all": R}
    out = {"folds": {}}
    for a, b in (("early", "late"), ("late", "early"), ("all", "all")):
        ref = table(F[a], "MC")
        sc = {n: score(F[a], n, ref) for n in GRID}
        top = sorted(GRID, key=sc.get)
        print("choice on", a, [(n, round(sc[n], 3)) for n in top[:5]], "old", round(sc[old], 3))
        rb = table(F[b], "MC")
        t = table(F[b], top[0])
        print("test on", b, "new", round(score(F[b], top[0], rb), 3), "old", round(score(F[b], old, rb), 3), "MC", round(score(F[b], "MC", rb), 3))
        show("  MC ", rb), show("  old", table(F[b], old)), show("  new", t)
        out["folds"][a] = {"choice": top[0], "test": t, "MC": rb, "old": table(F[b], old)}
    past = np.array([x for _, x in SH])
    s, rho, w = out["folds"]["all"]["choice"]
    out.update(s=s, rho=rho, w=w, mu=float(growth(past, w)[0]), se=float(growth(past, w)[1]))
    print("today", {w: np.round(growth(past, w), 2).tolist() for w in (0, 50, 30, -1)}, out["mu"])
    json.dump(out, open(os.path.join(A.HERE, "agents_calib.json"), "w", encoding="utf-8"), ensure_ascii=False)
