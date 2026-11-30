"""Long horizon (1, 5, 10, 30 years): growth, depth of the bottom, time under water. python agents_long.py <talk> -> agents_long.json
Phases of the economy: normal, inversion (last 18 months, no recession), recession first half (6 months), rest of the recession. Transitions are counted from FRED 1953 on;
the value of firms grows at the pace of the phase (mean of the market in the phase minus the overall mean, half of it: shrinkage), recession moves agents to
chartists (d, likelihood). Long-run growth: mean of the S&P since 1871 known at the origin, uncertain with its standard error.
Test: origins every January 1936-2025, outcomes of the daily US market; growth only from the past; phases (1953-2026) and agents (SPY to 2015) are in sample for part of them."""
import csv
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import agents_curve as C
import agents_fit as A
import numpy as np

YEARS, N = (1, 5, 10, 30), 400


def shiller():
    """monthly total log return of the S&P composite, % (price averages of the month and dividends)"""
    R, p = [], None
    for x in csv.reader(open(os.path.join(C.RAW, "shiller.csv"), encoding="latin-1")):
        try:
            d, P, D = float(x[0]), float(x[1]), float(x[2]) if x[2] else None
        except (ValueError, IndexError):
            continue
        D = D if D else last
        last = D
        if p:
            R.append((f"{int(d)}-{round(100 * (d % 1)):02d}", 100 * np.log((P + D / 12) / p)))
        p = P
    return R


def phases():
    rec, (_, s) = C.fred("USREC"), C.signal(["2000-01"])
    M = [m for m in sorted(s) if m >= "1954-10"]
    out, age = {}, 0
    for m in M:
        k = [x for x in s if x <= m][-18:]
        age = age + 1 if rec.get(m) == 1 else 0
        out[m] = 2 if 0 < age <= 6 else 3 if age > 6 else 1 if min(s[x] for x in k) < 0 else 0
    return out


def build(talk):
    ph = phases()
    M = sorted(ph)
    dd, r, _ = C.data(talk)
    mon = np.array([x[:7] for x in dd])
    tot = {m: r[mon == m].sum() for m in M if (mon == m).any()}
    P = np.zeros((4, 4))
    for a, b in zip(M, M[1:]):
        P[ph[a], ph[b]] += 1
    P += 0.0
    cnt = P.sum(1)
    P /= cnt[:, None]
    mean = np.array([np.mean([tot[m] for m in tot if ph[m] == k]) for k in range(4)])
    w = np.ones(4) / 4
    for _ in range(5000):
        w = w @ P
    f = 0.5 * (mean - w @ mean)
    return {"P": P.tolist(), "months": cnt.tolist(), "mean": mean.tolist(), "stationary": w.tolist(), "drift": f.tolist(), "now": ph[M[-1]], "last": M[-1]}, ph


def phase_ll(a):
    d, seed, talk = a
    dd, r, _ = C.data(talk)
    ph = phases()
    u = np.array([float(ph.get(x[:7], 0) >= 2) for x in dd])
    v, mu = C.vec(d, 0)
    k = dd < "2016"
    return A.filt(v, r[k], mu, 1500, np.random.default_rng(seed), u=u[k])[0].sum()


def sim(v, days, mu, B, start, cyc, g, n=N, parts=None, rho=0.0):
    """mu: daily drift of every path in %; cyc: strength of the phases (0 = no curve); rho: yearly speed of the return to the trend"""
    dev = np.zeros(n)
    if parts is None:
        parts = (np.full(n, 0.85), np.zeros(n), np.zeros(n), np.zeros(n), np.full(n, 0.8))
    s0, x, dx, m, k = (np.array(q, float) for q in parts)
    P, f = np.cumsum(np.array(B["P"]), 1), 2 * cyc * np.array(B["drift"]) / 21
    S = np.full(n, start) if start >= 0 else g.choice(4, n, p=B["stationary"])
    out = np.empty((days, n), np.float32)
    for t in range(days):
        if cyc and t and t % 21 == 0:
            S = np.minimum((g.random(n)[:, None] > P[S]).sum(1), 3)
        u = 0.0                                                                # the likelihood chose d = 0: recessions act through the value only
        s0, mean, var = A.step(v, s0, x, dx, m, k, g, u)
        dx = np.clip(mean + np.sqrt(var) * g.standard_normal(n), -60, 60)
        x = np.clip((1 - v[9]) * x + dx / 100, -3, 3)
        e = dx + v[8] * g.standard_normal(n)
        m, k = 0.95 * m + 0.05 * e, 0.95 * k + 0.05 * np.minimum(np.abs(e), 20)
        c = e + f[S] - rho / 252 * dev
        dev += c
        out[t] = mu + c
    return out


def stats(R):
    """growth % p.a. (log), deepest fall %, longest time below the previous top (years)"""
    c = np.cumsum(R, 0, dtype=float)
    top = np.maximum(np.maximum.accumulate(c, 0), 0)
    dd = 100 * (np.exp((c - top).min(0) / 100) - 1)
    under, run, best = c < top - 1e-9, np.zeros(R.shape[1]), np.zeros(R.shape[1])
    for row in under:
        run = np.where(row, run + 1, 0)
        best = np.maximum(best, run)
    return np.array([c[-1] / (len(R) / 252), dd, best / 252])


GRID = [(c, r) for c in (0.0, 0.5, 1.0) for r in (0.0, 0.03, 0.06, 0.1, 0.15, 0.2, 0.3)]


def origin(a):
    o, talk, B, SH, ph, models = a
    D, R = C.market()
    i = int(np.searchsorted(D, f"{o}-01-01"))
    past = np.array([x for m, x in SH if m < f"{o}-01"])
    k = [ph[m] for m in (f"{o - 1}-12",) if m in ph]
    start = (1 if k[0] == 1 else 0) if k and k[0] < 2 else -1                   # what was known: the curve; a recession is announced late
    res = {}
    v, _ = C.vec()
    for name in models:
        g = np.random.default_rng(o)
        mu = past.mean() / 21 + past.std() / np.sqrt(len(past)) / 21 * g.standard_normal(N)
        if name == "Monte Carlo":                                              # the textbook: one mean, one sigma of the past daily returns
            W = past.mean() / 21 + R[:i].std() * g.standard_normal((7560, N))
        else:
            W = sim(v, 7560, mu, B, start if name[0] else -1, name[0], g, rho=name[1])
        for y in YEARS:
            n = 252 * y
            if i + n <= len(R):
                s, z = stats(W[:n]), stats(R[i:i + n, None])[:, 0]
                res[name, y] = [[A.crps(q, w), float((q < w).mean()), float(np.median(q)), float(w)] for q, w in zip(s, z)]
    return o, res


def main(talk):
    SH = shiller()
    SH = [x for x in SH if x[0] < "2026-10"]
    B, ph = build(talk)
    with ProcessPoolExecutor(24) as ex:
        early = list(ex.map(origin, [(o, talk, B, SH, ph, ["Monte Carlo", *GRID]) for o in range(1936, 1976)]))
        def score(nm, rs):
            q = []
            for y in (1, 5, 10, 30):
                for j in range(3):
                    q.append(np.mean([r[nm, y][j][0] for _, r in rs if (nm, y) in r]) / np.mean([r["Monte Carlo", y][j][0] for _, r in rs if ("Monte Carlo", y) in r]))
            return float(np.mean(q))
        # added after the first test, where the best score meant too narrow bands of growth: the 90 % band must hold at least 85 % in the choice years
        cov = {n: min(np.mean([0.05 < r[n, y][0][1] < 0.95 for _, r in early if (n, y) in r]) for y in (5, 10, 30)) for n in GRID}
        sc = {n: score(n, early) + (9 if cov[n] < 0.85 else 0) for n in GRID}
        for n in GRID:
            print(n, round(sc[n], 4), "growth coverage", round(cov[n], 2))
        best = min(GRID, key=sc.get)
        nocurve = min((n for n in GRID if n[0] == 0), key=sc.get)
        curve = min((n for n in GRID if n[0] > 0), key=sc.get)
        print("chosen", best, "curve", curve, "without", nocurve, flush=True)
        late = list(ex.map(origin, [(o, talk, B, SH, ph, ["Monte Carlo", nocurve, curve, (0.0, 0.0)]) for o in range(1976, 2026)]))
    out = {"B": B, "chosen": best, "curve": curve, "nocurve": nocurve, "mu_year": float(np.mean([x for _, x in SH]) * 12), "se_year": float(np.std([x for _, x in SH]) / len(SH) ** 0.5 * 12), "test": {}}
    for per, rs in (("výber 1936–1975", early), ("test 1976–2025", late)):
        for nm, lab in (("Monte Carlo", "Monte Carlo"), (nocurve, "agenti"), (curve, "agenti + krivka")):
            for y in YEARS:
                z = np.array([r[nm, y] for _, r in rs if (nm, y) in r])
                o = {"n": len(z)}
                for j, q in enumerate(("rast", "dno", "pod vrcholom")):
                    o[q] = {"crps": z[:, j, 0].mean(), "v90": float(((z[:, j, 1] > 0.05) & (z[:, j, 1] < 0.95)).mean()), "odhad": float(z[:, j, 2].mean()), "skutocnost": float(np.median(z[:, j, 3])), "mae": float(np.abs(z[:, j, 2] - z[:, j, 3]).mean())}
                out["test"][f"{per}|{lab}|{y}"] = o
                print(per, y, f"{lab:16s}", o["n"], *(f"{q}: crps {w['crps']:.2f} v90 {w['v90']:.2f} odhad {w['odhad']:.1f} skut. {w['skutocnost']:.1f} chyba {w['mae']:.1f}" for q, w in o.items() if q != "n"), sep=" | ")
        print("score", per, {str(n): round(score(n, rs), 3) for n in (nocurve, curve)}, flush=True)
    json.dump(out, open(os.path.join(A.HERE, "agents_long.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
