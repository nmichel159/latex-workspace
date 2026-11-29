"""Procedures of published papers on the data of nets.py (ten industries and IB01/T-bills, long only, monthly, cost 0.1 %).
Settings come from the papers and are not tuned here; early stopping on the last 10 % of the training years.
  LSTM-Sharpe   Zhang, Zohren, Roberts (2020): prices and returns of the last 50 days of all assets, one LSTM layer of 64, Sharpe loss
  DMN-LSTM      Lim, Zohren, Roberts (2019): volatility-scaled returns and MACD, 63 days, LSTM, position x volatility target 15 %, Sharpe loss with turnover
  Transformer   Wood et al. (2021), simplified: the same inputs, LSTM and masked self-attention with 4 heads
  NN3           Gu, Kelly, Xiu (2020): 32-16-8, batch normalisation, L1, forecast of the next month; the three best industries
  RFF-ridge     Kelly, Malamud, Zhou (2024): 12-month window, random Fourier features, ridge, timing of the share of stocks
Each of the first four also with macro inputs known at the time (P/E percentile of 20 years, EPS growth, 10y-3m spread, T-bill rate).
Two modes: frozen at the end of 1999, and retrained every five years on all earlier data. python articles.py run | check"""
import json
import os
import sys
import time

os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = os.environ["MKL_NUM_THREADS"] = "1"
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import torch
from torch import nn

import pe
from nets import COST, H, HERE, RAW, load, month_ends

YEARS, SEEDS, STEP = [1999, 2004, 2009, 2014, 2019, 2024], 5, 5
KINDS = ["LSTM-Sharpe", "DMN-LSTM", "Transformer", "NN3"]


def curve():
    """monthly 10-year rate (Shiller; FRED GS10 from 1953-04) and 3-month T-bill rate (FRED TB3MS from 1934)"""
    t = pe.shiller(True)
    f = lambda n: pd.read_csv(os.path.join(RAW, f"fred_{n}.csv"), index_col=0, parse_dates=True).iloc[:, 0].pipe(lambda s: s.set_axis(s.index.to_period("M")))
    g = f("GS10")
    long = t["L"].copy()
    long.loc[g.index.intersection(long.index)] = g
    return pd.DataFrame({"long": long, "bill": f("TB3MS")}).dropna()


def signals():
    """the values of pe.index_signal for all months at once"""
    t = pe.shiller()
    e = pd.Series({k: t["E"].get(k - 3 - ((k - 3).month % 3), np.nan) for k in t.index})
    r = (t["P"].shift(1) / e).where(e > 0)
    o = pd.DataFrame({"pe": r, "pct": r.rolling(240, min_periods=1).apply(lambda h: (h[np.isfinite(h)] < h[-1]).mean(), raw=True), "growth": e / e.shift(12) - 1})
    return o, curve()


def macro(df):
    """rows of df: values of the month before the current one (known on every day of the month)"""
    t, c = signals()
    months = df.index.to_period("M")
    out = {}
    for m in months.unique():
        k = m - 1
        p, g = t["pct"].get(m, np.nan), t["growth"].get(m, np.nan)
        cv = c.loc[k] if k in c.index else None
        out[m] = [p if np.isfinite(p) else 0.5, np.clip(g, -1, 1) if np.isfinite(g) else 0.0,
                  (cv["long"] - cv["bill"]) / 2 if cv is not None else 0.0, cv["bill"] / 5 if cv is not None else 0.0]
    return np.array([out[m] for m in months], dtype=np.float32)


def prepare(df):
    R = df.iloc[:, :10]
    v60 = R.ewm(span=60, min_periods=60).std()
    P = (1 + R).cumprod()
    f = []
    for k in (1, 21, 63, 126, 252):
        f.append((P / P.shift(k) - 1) / (v60 * np.sqrt(k)))
    for s, l in ((8, 24), (16, 48), (32, 96)):
        q = P.ewm(halflife=np.log(0.5) / np.log(1 - 1 / s)).mean() - P.ewm(halflife=np.log(0.5) / np.log(1 - 1 / l)).mean()
        q = q / P.rolling(63).std()
        f.append(q / q.rolling(252).std())
    F = np.clip(np.nan_to_num(np.stack([x.to_numpy() for x in f], -1)), -5, 5).astype(np.float32)      # day, industry, 8
    g = np.log1p(df.iloc[:, :10].to_numpy())
    b = np.log1p((df["CASH"] if "CASH" in df else df["RF"]).to_numpy())
    c = np.r_[np.zeros((1, 11)), np.cumsum(np.c_[g, b], 0)]
    n = len(df)
    Y = np.full((n, 11), np.nan, dtype=np.float32)
    i = np.arange(n - H - 1)
    Y[i] = np.expm1(c[i + 2 + H] - c[i + 2])                                    # bought at the close of t+1, held 21 days
    return {"R": R.to_numpy().astype(np.float32), "P": P.to_numpy(), "F": F, "Y": Y, "vol": (v60 * np.sqrt(252)).to_numpy().astype(np.float32),
            "M": macro(df) if len(df) else None}


def batch(D, kind, use_macro, idx):
    i = np.asarray(idx)
    if kind == "LSTM-Sharpe":
        k = i[:, None] - np.arange(50)[::-1][None]
        p = D["P"][k] / D["P"][i][:, None, :] - 1
        x = np.concatenate([p.astype(np.float32) * 10, D["R"][k] * 50], -1)     # sample, 50, 20
        if use_macro:
            x = np.concatenate([x, np.repeat(D["M"][i][:, None], 50, 1)], -1)
        return torch.tensor(x)
    if kind == "NN3":
        x = D["F"][i]
        if use_macro:
            x = np.concatenate([x, np.repeat(D["M"][i][:, None], 10, 1)], -1)
        return torch.tensor(x)
    k = i[:, None] - 3 * np.arange(21)[::-1][None]                              # 63 days in steps of three days
    x = D["F"][k].transpose(0, 2, 1, 3)                                         # sample, industry, 21, 8
    if use_macro:
        x = np.concatenate([x, np.repeat(np.repeat(D["M"][i][:, None, None], 10, 1), 21, 2)], -1)
    return torch.tensor(x)


class LSTMSharpe(nn.Module):
    def __init__(self, k):
        super().__init__()
        self.f, self.o = nn.LSTM(k, 64, batch_first=True), nn.Linear(64, 11)

    def forward(self, x, vol):
        return torch.softmax(self.o(self.f(x)[0][:, -1]), 1)


class Momentum(nn.Module):
    """position of an industry in (0, 1) times min(1, 15 % / volatility), a tenth each; the rest is in IB01"""

    def __init__(self, k, attention, h=20):
        super().__init__()
        self.f, self.drop, self.o = nn.LSTM(k, h, batch_first=True), nn.Dropout(0.2), nn.Linear(h, 1)
        self.att = nn.MultiheadAttention(h, 4, dropout=0.1, batch_first=True) if attention else None
        self.n1, self.n2, self.ff = nn.LayerNorm(h), nn.LayerNorm(h), nn.Sequential(nn.Linear(h, 2 * h), nn.ELU(), nn.Linear(2 * h, h))
        self.register_buffer("mask", torch.triu(torch.ones(21, 21, dtype=torch.bool), 1))

    def forward(self, x, vol):
        n, a = x.shape[:2]
        z = self.f(x.flatten(0, 1))[0]
        if self.att is not None:
            z = self.n1(z + self.att(z, z, z, attn_mask=self.mask, need_weights=False)[0])
            z = self.n2(z + self.ff(z))
        pos = torch.sigmoid(self.o(self.drop(z[:, -1]))).view(n, a)
        w = pos * torch.clamp(0.15 / vol, max=1) / a
        return torch.cat([w, 1 - w.sum(1, keepdim=True)], 1)


class NN3(nn.Module):
    def __init__(self, k):
        super().__init__()
        l, p = [], k
        for h in (32, 16, 8):
            l += [nn.Linear(p, h), nn.BatchNorm1d(h), nn.ReLU()]
            p = h
        self.f = nn.Sequential(*l, nn.Linear(p, 1))

    def forward(self, x, vol=None):
        return self.f(x.flatten(0, 1)).view(x.shape[:2])


def top3(forecast):
    """a third in each of the three industries with the highest forecast; a negative forecast (excess return) goes to IB01"""
    w = torch.zeros(len(forecast), 11)
    v, k = forecast.topk(3, 1)
    w.scatter_(1, k, (v > 0).float() / 3)
    w[:, 10] = 1 - w[:, :10].sum(1)
    return w


def sharpe_loss(w, y, reg):
    r = (w * y).sum(1) - y[:, 10] - reg * torch.cat([torch.zeros(4), (w[4:] - w[:-4]).abs().sum(1)])
    return -r.mean() / (r.std() + 1e-6) * np.sqrt(252 / H)


def fit(job):
    kind, use_macro, year, seed = job
    torch.set_num_threads(1)
    torch.manual_seed(10 * year + seed)
    df = load()
    end_all = df.index.searchsorted(pd.Timestamp(f"{year}-12-31"), side="right") - 1
    nxt = [y for y in YEARS if y > year]
    stop = df.index.searchsorted(pd.Timestamp(f"{nxt[0] if nxt else 2100}-12-31"), side="right") - 1
    D = prepare(df.iloc[:end_all + 1])                                          # training sees nothing after the end of `year`
    lo = max(df.index.searchsorted(pd.Timestamp("1936-01-01")), 600)
    idx = np.arange(lo, end_all - H - 1, STEP)
    cut = int(0.9 * len(idx))
    tr, va = idx[:cut - 5], idx[cut:]                                           # a gap of 25 days between the two
    X, Xv = batch(D, kind, use_macro, tr), batch(D, kind, use_macro, va)
    Y, Yv = torch.tensor(D["Y"][tr]), torch.tensor(D["Y"][va])
    V, Vv = torch.tensor(D["vol"][tr]), torch.tensor(D["vol"][va])
    k = X.shape[-1]
    net = LSTMSharpe(k) if kind == "LSTM-Sharpe" else NN3(k) if kind == "NN3" else Momentum(k, kind == "Transformer")
    reg = COST
    opt = torch.optim.Adam(net.parameters(), lr=0.01 if kind == "NN3" else 0.001)
    g = np.random.default_rng(seed)
    best, state, wait, ep = -1e9, None, 0, 0

    def score(a, y, v):
        net.eval()
        with torch.no_grad():
            if kind == "NN3":
                e = y[:, :10] - y[:, 10:]
                return -((net(a) - e) ** 2).mean().item() * 1e4
            return -sharpe_loss(net(a, v), y, reg).item()
    size = 520 if kind == "NN3" else 130
    for ep in range(100):
        net.train()
        starts = np.arange(g.integers(0, size), len(X) - size, size)
        for a in g.permutation(starts):
            s = slice(a, a + size)
            if kind == "NN3":
                loss = ((net(X[s]) - (Y[s][:, :10] - Y[s][:, 10:])) ** 2).mean() * 100 + 1e-5 * sum(p.abs().sum() for p in net.parameters())
            else:
                loss = sharpe_loss(net(X[s], V[s]), Y[s], reg)
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
        u = score(Xv, Yv, Vv)
        if u > best:
            best, state, wait = u, {a: b.clone() for a, b in net.state_dict().items()}, 0
        else:
            wait += 1
            if wait >= (5 if kind == "NN3" else 25):
                break
    net.load_state_dict(state)
    net.eval()
    D2 = prepare(df)
    me = [i for i in month_ends(df) if i >= end_all]
    with torch.no_grad():
        z = np.array(me) - 1                                                    # weights from data up to the day before the trade
        o = net(batch(D2, kind, use_macro, z), torch.tensor(D2["vol"][z]))
        W = (top3(o) if kind == "NN3" else o).numpy()
    return {"kind": kind, "macro": use_macro, "year": year, "seed": seed, "epochs": ep + 1, "val": best, "i": me, "W": W}


def rff(df, seeds=20, P=2000, gamma=2.0, z=1e3, T=12):
    """market timing: ridge on random Fourier features of monthly predictors, window of 12 months; share of stocks = forecast / its history, 0 to 1"""
    t, c = signals()
    me = month_ends(df, "1936-01-31")
    mk = (df["Mkt"] - df["RF"]).to_numpy()
    logm, G = np.r_[0, np.cumsum(np.log1p(mk))], []
    for i in me:
        m = df.index[i].to_period("M")
        s, cv = t.loc[m], c.loc[m - 1]
        pr = logm[i] - logm[np.maximum(i - np.array([21, 63, 126, 252]), 0)]     # up to the day before
        G.append([1 / s["pe"] if np.isfinite(s["pe"]) else 0, np.nan_to_num(s["growth"]), cv["long"] - cv["bill"], cv["bill"], cv["long"], *pr, mk[i - 63:i].std(), mk[i - 252:i].std()])
    G = pd.DataFrame(G).clip(-1e3, 1e3)
    G = ((G - G.expanding(36).mean()) / G.expanding(36).std()).fillna(0).clip(-3, 3).to_numpy()
    ret = np.array([logm[me[k + 1]] - logm[me[k]] for k in range(len(me) - 1)] + [np.nan])
    vol = pd.Series(ret).rolling(12).std().shift(1).to_numpy()                   # returns finished before the decision
    y = ret / vol
    pos = np.zeros(len(me))
    for sd in range(seeds):
        O = np.random.default_rng(sd).normal(size=(P // 2, G.shape[1])) * gamma
        S = np.c_[np.sin(G @ O.T), np.cos(G @ O.T)]
        for k in range(T + 24, len(me)):
            a, b = S[k - T:k], y[k - T:k]                                       # the last return in the window ends at the decision
            pos[k] += S[k] @ (a.T @ np.linalg.solve(a @ a.T + z * np.eye(T), b)) / seeds
    sc = pd.Series(np.abs(pos)).expanding(60).mean().shift(1).to_numpy()
    w = np.clip(0.5 + 0.5 * pos / sc, 0, 1)
    return {i: np.r_[np.full(10, w[k] / 10), 1 - w[k]] for k, i in enumerate(me) if df.index[i] >= pd.Timestamp("1999-12-31")}


if __name__ == "__main__":
    if sys.argv[1] == "check":
        df = load()
        a = df.copy()
        i = month_ends(df)[120]
        a.iloc[i:, :10] *= -2
        a.iloc[i:, a.columns.get_loc("Mkt")] *= -2
        D, E = prepare(df), prepare(a)
        for kind in KINDS:
            same = torch.equal(batch(D, kind, True, [i - 1]), batch(E, kind, True, [i - 1]))
            b = df.copy()
            b.iloc[i - 1, :10] *= -2
            print(kind, "later returns do not matter:", same, "| the day before does:", not torch.equal(batch(prepare(b), kind, True, [i - 1]), batch(D, kind, True, [i - 1])))
        # the returns of the decision day and later must not change the weight of the RFF rule; the day before must
        w = rff(df, seeds=2, P=200)[i]
        j = month_ends(df)[119]
        a = df.copy()
        a.iloc[i:, :10] *= -2
        a.iloc[i:, a.columns.get_loc("Mkt")] *= -2
        print("RFF: later returns do not matter:", np.allclose(rff(a, seeds=2, P=200)[i], w))
        # the targets of the last training sample end inside the training years
        D = prepare(df.loc[:"1999-12-31"])
        n = len(D["Y"])
        print("last usable target:", np.isfinite(D["Y"][n - H - 2]).all(), "the next is missing:", np.isnan(D["Y"][n - H - 1]).all())
    else:
        t0 = time.time()
        jobs = [(k, m, y, s) for k in KINDS for m in (False, True) for y in YEARS for s in range(SEEDS)]
        with ProcessPoolExecutor(24) as ex:
            res = []
            for r in ex.map(fit, jobs):
                res.append(r)
                if len(res) % 20 == 0:
                    print(len(res), "of", len(jobs), f"{time.time() - t0:.0f} s", flush=True)
        df = load()
        print(pd.DataFrame([{k: r[k] for k in ("kind", "macro", "year", "epochs", "val")} for r in res]).groupby(["kind", "macro", "year"]).mean().round(3).unstack().to_string())
        torch.save([{**r, "W": torch.tensor(r["W"])} for r in res], os.path.join(RAW, "articles.pt"))
        torch.save({i: torch.tensor(w) for i, w in rff(df).items()}, os.path.join(RAW, "rff.pt"))
        print(f"{time.time() - t0:.0f} s")
