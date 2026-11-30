"""Independent check of the numbers in the charts: a second implementation that imports nothing from the programs that made them. It reads
the raw files and the data files of the deck, recomputes the results and compares. python verify.py <talk folder>; exit code = failures."""
import io
import json
import os
import sys
import zipfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RAW, TALK = os.path.join(HERE, "nn2000", "raw"), sys.argv[1]
CACHE = os.path.join(HERE, "..", "..", "..", "outputs", "prezentacie", "predmety", "projekt-datovej-analyzy-2", "investovanie", "cache")
if not os.path.isdir(CACHE):
    CACHE = "cache"                                                            # the unpacked package
fails = []


def js(name):
    s = open(os.path.join(TALK, name), encoding="utf-8").read()
    return json.loads(s[s.index("=") + 1:].strip().rstrip(";"))


def check(what, got, want, tol):
    ok = np.isfinite(got) and abs(got - want) <= tol
    if not ok:
        fails.append(what)
    print("ok  " if ok else "FAIL", f"{what}: recomputed {got:.4f}, deck {want:.4f}")


def french(name, start):
    z = zipfile.ZipFile(os.path.join(RAW, name))
    rows, on = [], False
    for x in z.read(z.namelist()[0]).decode("latin1").splitlines():
        if x.replace(" ", "").startswith(start):
            on, head = True, [q.strip() for q in x.split(",")[1:]]
        elif on and x.strip()[:8].isdigit():
            rows.append([q.strip() for q in x.split(",")])
        elif on:
            break
    d = pd.DataFrame([r[1:] for r in rows], columns=head, index=pd.to_datetime([r[0] for r in rows])).astype(float)
    return d / 100


ind, fac = french("ff_ind10_daily.zip", ",NoDur"), french("ff_factors_daily.zip", ",Mkt-RF")
mkt = (fac["Mkt-RF"] + fac["RF"]).rename("mkt")
gap = pd.Series(mkt.index, index=mkt.index).diff().dt.days
ib = np.expm1(np.log(1.043) * gap / 365)

# 1. networks (slide 57): the stored weights of each network, own simulation with euro holdings
import torch                                                                    # noqa: E402  only to read the stored weights

art = js("data-articles.js")
res = torch.load(os.path.join(RAW, "growth.pt"), weights_only=True)
days = list(ind.index)


def invest(W):
    """W: {position of the day: 11 weights}; money in 11 pots, every trade pays 0.1 % of bought and sold money"""
    start, pots, path = min(W), None, []
    for t in range(start, len(days)):
        if pots is not None:
            pots = pots * (1 + np.append(ind.iloc[t].to_numpy(), ib.iloc[t]))
        if t in W and t < len(days) - 1 or pots is None:
            total = 1.0 if pots is None else pots.sum()
            old = np.zeros(11) if pots is None else pots
            fee = 0.001 * (total if pots is None else np.abs(total * W[t] - old).sum())
            pots = (total - fee) * W[t]
        path.append(pots.sum())
    return np.array(path)


def measures(p, rf):
    r = p[1:] / p[:-1] - 1
    return {"end": p[-1] / p[0], "vol": r.std(ddof=1) * 252 ** 0.5, "mdd": min(p / np.maximum.accumulate(p) - 1), "sharpe": (r - rf).mean() / (r - rf).std(ddof=1) * 252 ** 0.5}


for mode, years in (("zmrazené 1999", [1999]), ("doučené 2009 a 2019", [1999, 2009, 2019])):
    for arch in ("MLP", "CNN", "TCN", "LSTM", "GRU", "Transformer"):
        for kind in sorted({r["set"] for r in res}):
            W = {}
            for y in years:
                R = [r for r in res if (r["arch"], r["set"], r["year"]) == (arch, kind, y)]
                w = sum(r["W"].double().numpy() for r in R) / len(R)
                W.update({i: w[k] for k, i in enumerate(R[0]["i"])})
            p = invest(W)
            m, n = measures(p, ib.iloc[min(W) + 1:].to_numpy()), arch + ("" if kind == "výnosy" else " + P/E a krivka")
            for q, tol in (("end", 2e-2), ("vol", 1e-4), ("mdd", 1e-4), ("sharpe", 1e-3)):
                check(f"46 {mode} {n} {q}", m[q], art["modes"][mode]["stats"]["2000–2026"][n][q], tol)
me = [i for i in range(len(days) - 1) if days[i].month != days[i + 1].month and days[i] >= pd.Timestamp("1999-12-31")]
p = invest({i: np.append(np.full(10, 0.1), 0.0) for i in me})
check("46 1/10 end", p[-1] / p[0], art["modes"]["zmrazené 1999"]["stats"]["2000–2026"]["1/10 mesačne"]["end"], 1e-3)

# 2. P/E groups (slides 58, 59): monthly, rules written as money per decile
ep = js("data-ep.js")
z = zipfile.ZipFile(os.path.join(RAW, "Portfolios_Formed_on_E-P.zip"))
L = z.read(z.namelist()[0]).decode("latin1").splitlines()
i = next(k for k, x in enumerate(L) if "Value Weight Returns -- Monthly" in " ".join(x.split()))
head = [q.strip() for q in L[i + 1].split(",")]
rows = []
for x in L[i + 2:]:
    if not x.strip()[:6].isdigit():
        break
    rows.append([float(q) for q in x.split(",")])
E = pd.DataFrame(rows, columns=["m"] + head[1:]).set_index("m")
dec = E[["Lo 10", "2-Dec", "3-Dec", "4-Dec", "5-Dec", "6-Dec", "7-Dec", "8-Dec", "9-Dec", "Hi 10"]] / 100
dec = dec[dec.index >= 200001]


def group_rule(w):
    w, v, pots = np.array(w, float) / sum(w), 1.0, None
    for m, r in dec.iterrows():
        fee = 0.001 * (1.0 if pots is None else np.abs(w - pots / v).sum()) + (0.002 if m % 100 == 7 and pots is not None else 0)
        v *= 1 - fee
        pots = v * w * (1 + r.to_numpy())
        v = pots.sum()
    return v


S = ep["periods"]["2000–2026 (po vývoji)"]["stats"]
for n, w in (("Rovnako v každej z 10 skupín", [1] * 10), ("Kúp 20 % najlacnejších, predaj 20 % najdrahších", [0, 0, 1, 1, 1, 1, 1, 1, 2, 2]), ("Len 20 % najlacnejších", [0] * 8 + [1, 1]),
             ("20 % najdrahších", [1, 1] + [0] * 8), ("Natrénované hranice", [0] * 5 + [1] * 3 + [3, 3]), ("Natrénované: len najlacnejšie", [0] * 9 + [1])):
    check(f"48/48 {n} end", group_rule(w), S[n]["end"], 0.02)
check("48/48 market end", 0.999 * float((1 + mkt["2000":]).prod()), S["Trh (všetky firmy)"]["end"], 1e-2)

# 3. inverted curve (slides 60, 61): rules, training each January, own loops
inv = js("data-inv.js")
fr = lambda n: pd.read_csv(os.path.join(RAW, f"fred_{n}.csv"), index_col=0, parse_dates=True).iloc[:, 0]
d = fr("TB3MS") / 100
curve = (fr("GS10") - 100 * 365 * d / (360 - 91 * d)).dropna()
curve.index = curve.index.to_period("M")
M = (1 + mkt).groupby(mkt.index.to_period("M")).prod() - 1
lev = (1 + mkt).cumprod().groupby(mkt.index.to_period("M")).last()
below = lev < lev.rolling(10).mean()
months = [m for m in M.index if m >= pd.Period("1953-05")]
cash = {m: 1.043 ** (m.days_in_month / 365) - 1 for m in months}


def position(th, k, kind):
    out = {}
    for m in months:
        past = [curve.get(m - 1 - j, np.nan) for j in range(k)]
        hit = any(x < th for x in past if np.isfinite(x))
        out[m] = 0 if hit and (kind == "inv" or below[m]) else 1
    return out


def play(pos, a, b):
    prev, out = pos.get(pd.Period(f"{a}-01") - 2, 1), []
    for m in months:
        if a <= m.year <= b:
            p = pos.get(m - 1, 1)
            out.append((1 + (M[m] if p else cash[m])) * (1 - (0.002 if p != prev else 0)) - 1)
            prev = p
    return np.array(out)


TH = (-0.5, -0.25, 0, 0.25, 0.5)
for name, kind, KS in (("Inverzia → IB01 na K mesiacov", "inv", (1, 3, 6, 12, 18, 24)), ("Inverzia do K mesiacov A trh pod priemerom", "and", (6, 12, 18, 24, 30, 36))):
    P = {(a, k): position(a, k, kind) for a in TH for k in KS}
    R = {q: pd.Series(play(v, 1953, 2026), index=months) for q, v in P.items()}
    for goal in ("rast po nákladoch", "Sharpe"):
        final, diff = {}, 0
        for y in range(1970, 2027):
            sc = {}
            for q, r in R.items():
                x = r[[m.year < y for m in months]].to_numpy()
                c = np.array([cash[m] for m in months if m.year < y])
                sc[q] = np.log1p(x).mean() * 12 if goal[0] == "r" else (x - c).mean() / (x - c).std() * 12 ** 0.5
            cl = lambda i, n: min(max(i, 0), n - 1)
            best = max(sorted(sc), key=lambda q: round(np.mean([sc[(TH[cl(TH.index(q[0]) + i, 5)], KS[cl(KS.index(q[1]) + j, 6)])] for i in (-1, 0, 1) for j in (-1, 0, 1)]), 12))
            diff += list(best) != list(inv["par"][goal][name][str(y)])
            final.update({m: P[best][m] for m in months if m.year == y})
        r = play(final, 2000, 2026)
        check(f"49 {name} / {goal} end", float(np.prod(1 + r)), inv["periods"]["2000–2026"]["goal"][goal]["stats"][name]["end"], 1e-2)
        check(f"49 {name} / {goal} years with other parameters", diff, 0, 0)
check("49 buy and hold end", float(np.prod(1 + M[M.index.year >= 2000])), inv["periods"]["2000–2026"]["goal"]["Sharpe"]["stats"]["Kúp a drž"]["end"], 1e-3)
# the table of slide 60, states of the curve
rec = fr("USREC")
rec.index = rec.index.to_period("M")
X = [m for m in pd.PeriodIndex(inv["m"], freq="M") if m + 12 <= rec.index[-1]]
flag = lambda m, k: any(curve.get(m - 1 - j, 1) < 0 for j in range(k))
now = [m for m in X if flag(m, 1)]
calm = [m for m in X if not flag(m, 18)]
yes = lambda m: max(rec[m + j] for j in range(1, 13))
check("49 recession within 12 months, inverted now", np.mean([yes(m) for m in now]), inv["rate"]["inverzia práve teraz"]["rec"], 2e-3)
check("49 recession within 12 months, normal", np.mean([yes(m) for m in calm]), inv["rate"]["normálna krivka"]["rec"], 2e-3)

# 4. S&P 500 sectors (slides 56, 111): euro amounts, all schedules and the network, from 2000 and 2007
sp = js("data-sp500.js")
T = ["XLK", "XLF", "XLE", "XLV", "XLP", "XLY", "XLI", "XLB", "XLU"]
C = np.array([sp["c"][t] for t in T]).T
D = pd.to_datetime(sp["d"])
refs = json.load(open(os.path.join(HERE, "verify-js.json"), encoding="utf-8")) if os.path.exists(os.path.join(HERE, "verify-js.json")) else {}


def sector(sched, src, y0, share=0.2, rate=0.043, band=0.05):
    i0 = max(i for i in range(len(D)) if D[i].year < y0)
    goal = lambda i: np.append(0.8 * (np.full(9, 1 / 9) if src == "1/N" else np.array(sp["w"][src][str(i)])), 0) + 0.0
    full = lambda i: np.append(goal(i)[:9], 1 - goal(i)[:9].sum())
    base = full(i0)
    m = 100000 * 0.999 * base
    for i in range(i0 + 1, len(D)):
        m = m * np.append(C[i] / C[i - 1], (1 + rate) ** ((D[i] - D[i - 1]).days / 365))
        if i == len(D) - 1 or sched == "none":
            continue
        nxt = D[i + 1]
        end_m, end_q, end_y = nxt.month != D[i].month, (nxt.quarter, nxt.year) != (D[i].quarter, D[i].year), nxt.year != D[i].year
        off = np.abs(m / m.sum() - base).max() > band
        if {"M": end_m, "Q": end_q, "Y": end_y, "band": off, "Qband": off and end_q}[sched]:
            w = full(i) if sched == "M" else base
            v = m.sum()
            m = (v - 0.001 * np.abs(w * v - m).sum()) * w
    return m.sum()


for y0, d0 in refs.items():
    for n, (sched, src, want) in d0.items():
        check(f"44/38 {n} from {y0}", sector(sched, src, int(y0)), want, 1.0)

# weights themselves: momentum, trend, volatility target and inverse volatility at some dates, from prices only
for i in (int(k) for k in list(sp["w"]["Momentum"])[10::60]):
    P = C[i - 250:i]                                                            # up to the day before
    o = np.argsort(-(P[-1 - 21] / P[-1 - 249]), kind="stable")
    w = np.zeros(9)
    w[o] = [2 * (8 - r) / 72 for r in range(9)]
    check(f"44 momentum weights {D[i].date()}", np.abs(w - sp["w"]["Momentum"][str(i)]).max(), 0, 2e-5)
    check(f"44 trend weights {D[i].date()}", np.abs((P[-1] > P[-200:].mean(0)) / 9 - sp["w"]["Trend SMA 200"][str(i)]).max(), 0, 2e-5)
    r = P[1:] / P[:-1] - 1
    s = 1 / r[-249:].std(0, ddof=1)
    check(f"44 inverse volatility weights {D[i].date()}", np.abs(s / s.sum() - sp["w"]["Inverzná volatilita"][str(i)]).max(), 0, 2e-4)
    cov = np.cov(r.T)
    w = np.array(sp["w"]["Risk parity"][str(i)])
    check(f"44 risk parity: equal contributions {D[i].date()}", np.ptp(w * (cov @ w)) / (w @ cov @ w), 0, 2e-3)
    w = np.array(sp["w"]["Min. rozptyl"][str(i)])
    g = cov @ w
    check(f"44 minimum variance: optimality {D[i].date()}", (g[w > 1e-3].max() - g.min()) / (w @ cov @ w), 0, 2e-2)

# 5. eighteen stocks (slides 27, 51): rules and portfolios from the cached prices
wc = json.load(open(os.path.join(CACHE, "widget-cache.json"), encoding="utf-8"))
al = json.load(open(os.path.join(CACHE, "data-cache.json"), encoding="utf-8"))["all"]
A = pd.DataFrame(al["c"], index=pd.to_datetime(al["d"]))
r = A.pct_change()
for t in ("AAPL", "JPM", "INTC", "KO"):
    pos = (A[t].rolling(50).mean() > A[t].rolling(200).mean()).astype(float)
    a = A.index.get_loc(A.index[A.index.year >= 2007][0])
    q = pos.shift(1).iloc[a + 1:]
    cst = 0.002 * q.diff().abs().fillna(q.iloc[0])
    c = np.expm1(np.log(1.043) * pd.Series(A.index, index=A.index).diff().dt.days / 365)
    s = (q * r[t] + (1 - q) * c).reindex(q.index) - cst
    v = np.r_[1, (1 + s).cumprod()]
    w = wc["scan"]["2007–2026"][t]["SMA 50/200"]["s"]
    check(f"27 {t} SMA 50/200 return", v[-1] ** (252 / len(s)) - 1, w[0], 2e-4)
    check(f"27 {t} SMA 50/200 Sharpe", (s.mean() - (1.043 ** (1 / 252) - 1)) / s.std() * 252 ** 0.5, w[2], 2e-3)
    check(f"27 {t} SMA 50/200 drawdown", min(v / np.maximum.accumulate(v) - 1), w[3], 2e-4)
R = r.iloc[1:].to_numpy()
idx = r.index[1:]
first = max(756, int(np.flatnonzero(idx.year >= 2008)[0]))
for n, f in (("1/N", lambda X: np.full(18, 1 / 18)), ("Inverzná volatilita", lambda X: (1 / X.std(0)) / (1 / X.std(0)).sum())):
    v, pots, path = 1.0, np.zeros(18), [1.0]
    for t in range(first, len(R)):
        if (t - first) % 21 == 0:
            w = f(R[t - 756:t])
            v -= 0.001 * np.abs(w * v - pots).sum() if t > first else 0.001 * v
            pots = w * v
        pots = pots * (1 + R[t])
        v = pots.sum()
        path.append(v)
    pa = np.array(path)
    check(f"42 {n} return p.a.", pa[-1] ** (252 / (len(pa) - 1)) - 1, wc["pf"]["3 roky"][n]["perf"][0], 3e-4)
    check(f"42 {n} drawdown", min(pa / np.maximum.accumulate(pa) - 1), wc["pf"]["3 roky"][n]["perf"][3], 3e-4)

print(len(fails), "failures", fails)
sys.exit(len(fails) > 0)
