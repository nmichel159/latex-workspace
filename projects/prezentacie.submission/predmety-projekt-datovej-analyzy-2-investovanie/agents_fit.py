"""Agent model fitted to SPY (dividends included) and its test. Fixed before the test was opened: the model, the objective, the benchmarks, the metrics.
python agents_fit.py <talk> fit 2015      learns on days up to the end of 2015   -> agents_2015.json
python agents_fit.py <talk> test          2016-2026 with agents_2015.json        -> agents_test.json
python agents_fit.py <talk> fit 2026      same recipe on all days, for the slide -> agents_2026.json
State: n share of fundamentalists, x = ln(price / value), last move of x, fear m = exponential mean of returns. Returns in %.
Objective: -(log likelihood, particle filter) + 1/2 sum of squared moment errors in bootstrap standard deviations; CMA-ES."""
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[k] = "1"
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = ["phi", "chi", "sf", "sc", "a0", "an", "ap", "c", "sv", "kap", "ner", "d", "e"]
START = np.array([np.log(0.4), 2, np.log(0.3), np.log(4.5), 0.1, 0.6, np.log(3.0), 0.7, np.log(0.4), np.log(0.01), 0.5, 0, 0])   # d, e: yield curve, learned separately
STEP = np.array([0.5, 3.0, 0.2, 0.2, 0.08, 0.1, 0.6, 0.3, 0.3, 0.8, 0.4, 0, 0])
# bounds that keep the meaning of the agents: fundamentalists return to the value, chartists follow the trend, the majority attracts, a fall frightens.
# Set before the test: without them the search gave chartists against the trend (chi = -16) and no herding.
LO, HI = np.array([0.2, 1, 0.15, 1, -1.5, 0.3, 0.1, 0, 0.05, 0.0005, 0, 0, 0]), np.array([3, 25, 2, 12, 1.5, 2, 60, 5, 1.5, 0.3, 3, 2, 2])
LAGS = (1, 5, 10, 25, 50, 100)


def load(talk):
    t = open(os.path.join(talk, "data-sp500.js"), encoding="utf-8").read().strip()
    d = json.loads(t[len("window.SP500 = "):-1])
    return np.array(d["d"][1:]), 100 * np.diff(np.log(np.array(d["c"]["SPY"])))


def unpack(q):
    v = q.copy()
    v[[0, 2, 3, 6, 8, 9]] = np.exp(np.clip(v[[0, 2, 3, 6, 8, 9]], -6, 4))
    return np.clip(v, LO, HI)


def moments(r):
    """r: days x paths; moments of every path. Kurtosis enters through tail quantiles, they are less noisy than the 4th power"""
    z = (r - r.mean(0)) / r.std(0)
    a = np.abs(z)
    b = (a - a.mean(0)) / a.std(0)
    c = np.cumsum(r, 0)
    q = np.quantile(z, [0.005, 0.05, 0.95, 0.995], axis=0)
    out = [np.log(r.std(0)), *q, np.log(np.quantile(a, 0.5, axis=0)), (z[:-1] * z[1:]).mean(0)]
    out += [(b[:-k] * b[k:]).mean(0) for k in LAGS]
    out += [np.mean([(z[:-k] * b[k:]).mean(0) for k in range(1, 11)], 0)]
    out += [np.log((c[k:] - c[:-k]).std(0)) for k in (21, 63, 252)]
    return np.array(out)


def step(v, n, x, dx, m, k, g, u=0.0):
    """choice of the 100 agents, then mean and variance of the move of x (in %)"""
    a = v[4] + v[5] * (2 * n - 1) + v[6] * x * x + v[7] * m - v[10] * (k - 1) - v[11] * u
    n = g.binomial(100, 1 / (1 + np.exp(np.clip(-2 * a, -50, 50)))) / 100
    return n, n * -v[0] * x + (1 - n) * (v[1] * dx / 100 - v[12] * u), (n * v[2]) ** 2 + ((1 - n) * v[3]) ** 2


def simulate(v, days, state, g, mu, u=0.0):
    n, x, dx, m, k = (np.array(s, float) for s in state)
    R = np.empty((days, len(n)))
    for t in range(days):
        n, mean, var = step(v, n, x, dx, m, k, g, u)
        dx = np.clip(mean + np.sqrt(var) * g.standard_normal(len(n)), -60, 60)
        x = np.clip((1 - v[9]) * x + dx / 100, -3, 3)                          # the valuation follows the price with speed kap
        e = dx + v[8] * g.standard_normal(len(n))
        m, k = 0.95 * m + 0.05 * e, 0.95 * k + 0.05 * np.minimum(np.abs(e), 20)
        R[t] = mu + e
    return R


def filt(v, r, mu, N, g, keep=None, u=None):
    """particle filter: log likelihood of every day, optional states before the days in keep, mean share"""
    n, x, dx, m, k = np.full(N, 0.8), 0.1 * g.standard_normal(N), np.zeros(N), np.zeros(N), np.full(N, 0.8)
    ll, states, share = np.empty(len(r)), {}, np.empty(len(r))
    for t, rt in enumerate(r - mu):
        if keep is not None and t in keep:
            states[t] = (n.copy(), x.copy(), dx.copy(), m.copy(), k.copy())
        n, mean, var = step(v, n, x, dx, m, k, g, 0.0 if u is None else u[t])
        s2 = var + v[8] ** 2
        lw = -0.5 * (rt - mean) ** 2 / s2 - 0.5 * np.log(s2)
        top = lw.max()
        w = np.exp(lw - top)
        ll[t] = top + np.log(w.mean()) - 0.9189385
        share[t] = (w * n).sum() / w.sum()
        i = np.minimum(np.searchsorted(np.cumsum(w) / w.sum(), (np.arange(N) + g.random()) / N), N - 1)
        n, x, mean, var = n[i], x[i], mean[i], var[i]
        K = var / (var + v[8] ** 2)
        dx = mean + K * (rt - mean) + np.sqrt(var * (1 - K)) * g.standard_normal(N)
        x = (1 - v[9]) * x + dx / 100
        m, k = np.full(N, 0.95 * m[0] + 0.05 * rt), np.full(N, 0.95 * k[0] + 0.05 * min(abs(rt), 20))
    states[len(r)] = (n, x, dx, m, k)
    return ll, states, share


DATA, REF = {}, {}


def init(r, mu, target, sd):
    DATA.update(r=r, mu=mu, target=target, sd=sd)


def objective(q, detail=False, N=400, seed=7):
    v = unpack(q)
    r, mu = DATA["r"], DATA["mu"]
    u = np.array([np.exp(min(x, 6)) if k in (0, 2, 3, 6, 8, 9) else x for k, x in enumerate(q)])
    pen = 20 * float((((u - v) / np.maximum(STEP, 1e-9)) ** 2).sum())
    ll = filt(v, r, mu, N, np.random.default_rng(seed))[0].sum()
    K = 16
    R = simulate(v, 300 + len(r), (np.full(K, 0.8), np.zeros(K), np.zeros(K), np.zeros(K), np.full(K, 0.8)), np.random.default_rng(seed + 1), mu)[300:]
    M = moments(R).mean(1)
    e = (M - DATA["target"]) / DATA["sd"]
    f = -ll + 0.5 * float(e @ e) + pen
    return (f, ll, float(e @ e), M) if detail else (f if np.isfinite(f) else 1e9)


def fit(r, mu, log=""):
    g = np.random.default_rng(11)
    B = []
    for _ in range(300):                                                       # circular block bootstrap, 250 days
        s = g.integers(0, len(r), len(r) // 250 + 1)
        B.append(moments(r[((s[:, None] + np.arange(250)).ravel() % len(r))[:len(r)], None])[:, 0])
    target, sd = moments(r[:, None])[:, 0], np.std(B, 0) + 1e-3
    init(r, mu, target, sd)
    d, lam, m, s, C = len(START), 24, START.copy(), 0.8, np.eye(len(START))
    w = np.log(lam / 2 + 0.5) - np.log(np.arange(1, lam // 2 + 1))
    w /= w.sum()
    me = 1 / (w**2).sum()
    cs, cc, c1 = (me + 2) / (d + me + 5), (4 + me / d) / (d + 4 + 2 * me / d), 2 / ((d + 1.3) ** 2 + me)
    cm = min(1 - c1, 2 * (me - 2 + 1 / me) / ((d + 2) ** 2 + me))
    ds, cn, ps, pc, best = 1 + cs + 2 * max(0, np.sqrt((me - 1) / (d + 1)) - 1), np.sqrt(d) * (1 - 1 / (4 * d) + 1 / (21 * d * d)), np.zeros(d), np.zeros(d), (np.inf, None)
    with ProcessPoolExecutor(24, initializer=init, initargs=(r, mu, target, sd)) as ex:
        for it in range(90):
            D2, Q = np.linalg.eigh(C)
            D = np.sqrt(np.maximum(D2, 1e-12))
            Y = (g.standard_normal((lam, d)) * D) @ Q.T
            X = [m + s * STEP * y for y in Y]
            f = np.array(list(ex.map(objective, X)))
            o = f.argsort()
            if f[o[0]] < best[0]:
                best = (f[o[0]], X[o[0]])
            yw = w @ Y[o[:lam // 2]]
            m = m + s * STEP * yw
            ps = (1 - cs) * ps + np.sqrt(cs * (2 - cs) * me) * (Q @ ((Q.T @ yw) / D))
            h = float(np.linalg.norm(ps) / np.sqrt(1 - (1 - cs) ** (2 * it + 2)) < (1.4 + 2 / (d + 1)) * cn)
            pc = (1 - cc) * pc + h * np.sqrt(cc * (2 - cc) * me) * yw
            C = (1 - c1 - cm) * C + c1 * np.outer(pc, pc) + cm * (Y[o[:lam // 2]].T * w) @ Y[o[:lam // 2]]
            s *= np.exp(cs / ds * (np.linalg.norm(ps) / cn - 1))
            if it % 15 == 14:
                print(log, it + 1, round(best[0], 1), "step", round(s, 3), unpack(m).round(3), flush=True)
        # the mean of the search, not the luckiest noisy draw, unless it is clearly worse on fresh random numbers
        cand = [m, best[1]]
        val = [np.mean(list(ex.map(objective, [c] * 8, [False] * 8, [1500] * 8, range(50, 58)))) for c in cand]
    q = cand[int(np.argmin(val))]
    f, ll, J, M = objective(q, True, 2000, 99)
    print(log, "final", dict(zip(NAMES, unpack(q).round(4))), "loglik", round(ll, 1), "moments J", round(J, 1), flush=True)
    print(np.c_[target, M, (M - target) / sd].round(2), flush=True)
    return {"v": dict(zip(NAMES, [float(x) for x in unpack(q)])), "mu": float(mu), "loglik": ll, "J": J, "target": target.tolist(), "model": M.tolist(), "sd": sd.tolist(), "days": len(r)}


# ---------- benchmarks ----------
def garch_fit(r, mu):
    from scipy.optimize import minimize
    from scipy.special import gammaln
    e = r - mu

    def nll(p):
        om, a, gj, b, nu = np.exp(p[0]), *(1 / (1 + np.exp(-p[1:4]))), 2.05 + np.exp(p[4])
        if a + gj / 2 + b >= 0.9999:
            return 1e7
        h, s = e.var(), 0.0
        k = gammaln((nu + 1) / 2) - gammaln(nu / 2) - 0.5 * np.log(np.pi * (nu - 2))
        for x in e:
            s += k - 0.5 * np.log(h) - (nu + 1) / 2 * np.log1p(x * x / (h * (nu - 2)))
            h = om + (a + gj * (x < 0)) * x * x + b * h
        return -s
    p = minimize(nll, [-4, -4, -2, 2.2, 1.5], method="Nelder-Mead", options={"maxiter": 900, "maxfev": 900}).x
    return np.exp(p[0]), *(1 / (1 + np.exp(-p[1:4]))), 2.05 + np.exp(p[4])


def crps(s, y):
    s = np.sort(s)
    k = len(s)
    return np.abs(s - y).mean() - ((2 * np.arange(1, k + 1) - k - 1) * s).sum() / k**2


def test(dates, r, first="2016", name="test", tr=None):
    A = json.load(open(os.path.join(HERE, "agents_2015.json")))
    v, mu = np.array([A["v"][k] for k in NAMES]), A["mu"]
    te = dates >= first
    tr = dates < "2016" if tr is None else tr
    T0, g, H = int((~te).sum()), np.random.default_rng(123), (21, 63, 252)
    org = list(range(T0, len(r) - 20, 21))
    ll, states, share = filt(v, r, mu, 4000, g, set(org))
    G = garch_fit(REF["r"] if REF else r[tr], mu)
    print("GARCH", np.round(G, 4))
    om, a, gj, b, nu = G
    h, hs = (REF["r"] if REF else r[tr]).var(), np.empty(len(r) + 1)
    for t in range(len(r)):
        hs[t] = h
        x = r[t] - mu
        h = om + (a + gj * (x < 0)) * x * x + b * h
    N, S = 4000, {k: {q: [] for q in H} for k in ("agenti", "GARCH", "normálne Monte Carlo", "história (bootstrap)")}
    rtr, sd = r[tr], r[tr].std()
    if REF:
        rtr, sd = REF["r"], REF["r"].std()
    for t in org:
        i = g.integers(0, 4000, N)
        P = {"agenti": simulate(v, 252, [s[i] for s in states[t]], g, mu)}
        hh, R = np.full(N, hs[t]), np.empty((252, N))
        for d in range(252):
            x = np.sqrt(hh * (nu - 2) / nu) * g.standard_t(nu, N)
            R[d] = mu + x
            hh = om + (a + gj * (x < 0)) * x * x + b * hh
        P["GARCH"] = R
        P["normálne Monte Carlo"] = mu + sd * g.standard_normal((252, N))
        P["história (bootstrap)"] = rtr[g.integers(0, len(rtr), (252, N))]
        for q in H:
            if t + q <= len(r):
                y = r[t:t + q].sum()
                for k in S:
                    s = P[k][:q].sum(0)
                    S[k][q].append((crps(s, y), (s < y).mean()))
    out = {"n": {}, "score": {}, "state_2015": float(share[T0 - 1])}
    for q in H:
        out["n"][q] = len(S["agenti"][q])
        base = np.array(S["normálne Monte Carlo"][q])[:, 0]
        for k in S:
            z = np.array(S[k][q])
            dif = z[:, 0] - base
            L = max(1, q // 21)
            bs = [np.mean(np.concatenate([dif[j:j + L] for j in g.integers(0, len(dif) - L + 1, len(dif) // L + 1)])) / base.mean() for _ in range(2000)]
            out["score"].setdefault(k, {})[q] = {"crps": z[:, 0].mean(), "skill": 1 - z[:, 0].mean() / base.mean(), "ci": [-float(np.quantile(bs, 0.95)), -float(np.quantile(bs, 0.05))],
                                                "in90": float(((z[:, 1] > 0.05) & (z[:, 1] < 0.95)).mean()), "in50": float(((z[:, 1] > 0.25) & (z[:, 1] < 0.75)).mean()), "pit": z[:, 1].tolist()}
    # density of the next day
    from scipy import stats
    te = r[T0:]
    s = np.sqrt(hs[T0:len(r)] * (nu - 2) / nu)
    out["day"] = {"agenti": float(ll[T0:].mean()), "GARCH": float(stats.t.logpdf((te - mu) / s, nu).mean() - np.log(s).mean()), "normálne Monte Carlo": float(stats.norm.logpdf(te, mu, sd).mean())}
    K = 400
    R = simulate(v, 300 + len(te), (np.full(K, 0.8), np.zeros(K), np.zeros(K), np.zeros(K), np.full(K, 0.8)), g, mu)[300:]
    M = moments(R)
    z = moments(te[:, None])[:, 0]
    out["moments"] = {"test": z.tolist(), "lo": np.quantile(M, 0.05, 1).tolist(), "mid": np.median(M, 1).tolist(), "hi": np.quantile(M, 0.95, 1).tolist()}
    print(json.dumps({k: {q: {a: (np.round(c, 3).tolist()) for a, c in e.items() if a != "pit"} for q, e in x.items()} for k, x in out["score"].items()}, ensure_ascii=False, indent=0))
    print("n", out["n"], "log score of the next day", out["day"])
    print(np.c_[out["moments"]["lo"], out["moments"]["mid"], out["moments"]["hi"], z].round(2))
    json.dump(out, open(os.path.join(HERE, f"agents_{name}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    dates, r = load(sys.argv[1])
    t0 = time.time()
    if sys.argv[2] == "test":
        test(dates, r)
    elif sys.argv[2] == "valid":                                               # forecasts inside the learning period, for design decisions only
        k = dates < "2016"
        test(dates[k], r[k], "2003", "valid", np.ones(k.sum(), bool))
    elif sys.argv[2] == "fresh":                                               # whole US market 1963-1998 (K. French), never used for the agents; parameters as they are
        import io
        import zipfile
        z = zipfile.ZipFile(os.path.join(HERE, "nn2000", "raw", "ff_factors_daily.zip"))
        L = [x.split(",") for x in io.TextIOWrapper(z.open(z.namelist()[0]), "latin-1") if x[:8].strip().isdigit() and len(x[:8].strip()) == 8]
        D = np.array([f"{x[0].strip()[:4]}-{x[0].strip()[4:6]}-{x[0].strip()[6:]}" for x in L])
        R = 100 * np.log1p(np.array([float(x[1]) + float(x[4]) for x in L]) / 100)
        REF["r"] = r[dates < "2016"]
        k = (D >= "1960") & (D < "1999")
        test(D[k], R[k], "1963", "fresh")
    else:
        rr = r[dates < str(int(sys.argv[3]) + 1)]
        F = fit(rr, rr.mean(), sys.argv[3])
        F["last"] = str(dates[len(rr) - 1])
        json.dump(F, open(os.path.join(HERE, f"agents_{sys.argv[3]}.json"), "w"), indent=1)
    print(round(time.time() - t0), "s")
