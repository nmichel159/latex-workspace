"""Comparison of network architectures for portfolio weights. Data: CRSP value-weighted industry portfolios (K. French), daily.
Choice of setting and number of epochs: four expanding folds before 2000 (train 1928-1959/69/79/89, validation the next ten
years); then training on 1928-1999 with the chosen setting, frozen, shown on 2000-2026. (A first version stopped early on
1990-1999 alone; most networks then kept their first epoch, so it was replaced before any return after 1999 was read.)
python nets.py select -> select.json (never reads a return after 1999); python nets.py test -> nets.json;
python nets.py check -> look-ahead tests."""
import io
import json
import os
import sys
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import torch
from torch import nn

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
H, BLOCK, LEN, GAMMA, COST, STEP = 21, 5, 52, 5.0, 0.001, 5
ARCH = ["MLP", "CNN", "TCN", "LSTM", "GRU", "Transformer"]
FOLDS = [1959, 1969, 1979, 1989]
EPOCHS = 40
GRID = [(h, d) for h in (8, 16) for d in (0.0, 0.2)]
SEEDS = 10


def table(name, header):
    z = zipfile.ZipFile(os.path.join(RAW, name))
    t = z.read(z.namelist()[0]).decode("latin1").splitlines()
    i = next(k for k, x in enumerate(t) if x.startswith(header))
    j = next(k for k in range(i + 1, len(t)) if not t[k][:8].strip().isdigit())
    df = pd.read_csv(io.StringIO("\n".join(t[i:j])), index_col=0)
    df.index = pd.to_datetime(df.index.astype(str).str.strip(), format="%Y%m%d")
    df.columns = df.columns.str.strip()
    assert (df > -99).all().all()
    return df / 100


def load(end=None):
    """daily total returns (dividends and delistings included) of ten industries, the market and one-month T-bills"""
    ind, fac = table("ff_ind10_daily.zip", ",NoDur"), table("ff_factors_daily.zip", ",Mkt-RF")
    df = ind.join(fac[["Mkt-RF", "RF"]], how="inner")
    df["Mkt"] = df.pop("Mkt-RF") + df["RF"]
    if end is None:
        df["CASH"] = cash(df)                                                   # only the simulation holds IB01; training ends in 1999
    return df.loc[:end]


def cash(df):
    """daily return of the money outside stocks: IB01 from 2019-02-26, before it the T-bill rate less the TER of 0.07 % a year"""
    s = pd.Series(json.load(open(os.path.join(RAW, "ib01.json"))))
    s.index = pd.to_datetime(s.index)
    p = s.reindex(s.index.union(df.index)).ffill().reindex(df.index)            # London holidays: the last known price
    r = p.pct_change(fill_method=None)
    return r.fillna(df["RF"] - 0.0007 / 252)


def inputs(df, idx):
    """for day t in idx: 52 blocks of 5 days ending at t; channels: own return, own volatility, market return, market volatility"""
    R = df.iloc[:, :10].to_numpy()
    m = df["Mkt"].to_numpy()
    k = np.asarray(idx)[:, None] - np.arange(LEN * BLOCK)[::-1][None, :]
    a, b = R[k].reshape(len(idx), LEN, BLOCK, 10), m[k].reshape(len(idx), LEN, BLOCK)
    ar, av = a.sum(2), a.std(2)
    br, bv = np.repeat(b.sum(2)[..., None], 10, 2), np.repeat(b.std(2)[..., None], 10, 2)
    return np.stack([ar, av, br, bv], 2).transpose(0, 3, 2, 1).astype(np.float32)       # sample, industry, channel, block


def targets(df, idx):
    """returns from the close of t+1 to the close of t+1+H of ten industries and T-bills"""
    g = np.log1p(df.iloc[:, :10].to_numpy())
    g = np.c_[g, np.log1p(df["RF"].to_numpy())]
    c = np.r_[np.zeros((1, 11)), np.cumsum(g, 0)]
    i = np.asarray(idx)
    return np.expm1(c[i + 2 + H] - c[i + 2]).astype(np.float32)


class Causal(nn.Module):
    def __init__(self, a, b, dil):
        super().__init__()
        self.pad, self.c = 2 * dil, nn.Conv1d(a, b, 3, dilation=dil)

    def forward(self, x):
        return torch.relu(self.c(nn.functional.pad(x, (self.pad, 0))))


class Encoder(nn.Module):
    """sequence (n, 4, 52) -> vector of size h"""

    def __init__(self, arch, h):
        super().__init__()
        self.arch = arch
        if arch == "MLP":
            self.f = nn.Sequential(nn.Flatten(), nn.Linear(4 * LEN, h), nn.Tanh(), nn.Linear(h, h), nn.Tanh())
        elif arch == "CNN":
            self.f = nn.Sequential(nn.Conv1d(4, h, 5), nn.ReLU(), nn.MaxPool1d(2), nn.Conv1d(h, h, 5), nn.ReLU(), nn.AdaptiveAvgPool1d(1), nn.Flatten())
        elif arch == "TCN":
            self.f = nn.Sequential(*[Causal(4 if i == 0 else h, h, 2 ** i) for i in range(4)])
        elif arch == "Transformer":
            self.inp, self.pos = nn.Linear(4, h), nn.Parameter(0.02 * torch.randn(1, LEN, h))
            self.f = nn.TransformerEncoderLayer(h, 2, 2 * h, dropout=0.0, batch_first=True, norm_first=True)
            self.norm = nn.LayerNorm(h)
        else:
            self.f = (nn.LSTM if arch == "LSTM" else nn.GRU)(4, h, batch_first=True)

    def forward(self, x):
        if self.arch in ("LSTM", "GRU"):
            return self.f(x.transpose(1, 2))[0][:, -1]
        if self.arch == "Transformer":
            return self.norm(self.f(self.inp(x.transpose(1, 2)) + self.pos)).mean(1)
        z = self.f(x)
        return z[:, :, -1] if self.arch == "TCN" else z


class Net(nn.Module):
    """the same encoder for every industry; one score per industry, one for T-bills; softmax gives the weights"""

    def __init__(self, arch, h, drop):
        super().__init__()
        self.enc, self.drop, self.s, self.b = Encoder(arch, h), nn.Dropout(drop), nn.Linear(h, 1), nn.Linear(h, 1)

    def forward(self, x):
        n, k = x.shape[:2]
        e = self.drop(self.enc(x.flatten(0, 1))).view(n, k, -1)
        return torch.softmax(torch.cat([self.s(e).squeeze(-1), self.b(e.mean(1))], 1), 1)


def utility(w, y):
    """annual mean - GAMMA/2 variance - cost; samples are 5 days apart, so 4 steps are about one month"""
    r = (w * y).sum(1)
    turn = (w[4:] - w[:-4]).abs().sum(1)
    return (r.mean() - COST * turn.mean()) * 252 / H - GAMMA / 2 * r.var() * 252 / H


def days(df, a, b):
    """every fifth day t with a <= t and t+1+H <= b"""
    lo, hi = df.index.searchsorted(pd.Timestamp(a)), df.index.searchsorted(pd.Timestamp(b), side="right") - 1
    return np.arange(max(lo, LEN * BLOCK), hi - H, STEP)


def scaler(df, idx):
    X = inputs(df, idx)
    mean, sd = X.mean((0, 1, 3))[:, None], X.std((0, 1, 3))[:, None]
    return lambda i: torch.tensor(np.clip((inputs(df, i) - mean) / sd, -5, 5))


def train(job):
    """year: last training year; validation on the next ten years (none for 1999); epochs: fixed number of passes"""
    arch, h, drop, seed, year, epochs = job
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    df = load("1999-12-31")                                                     # nothing after 1999 is even loaded
    tr = days(df, "1928-01-01", f"{year}-12-31")
    f = scaler(df, tr)
    X, Y = f(tr), torch.tensor(targets(df, tr))
    if year < 1999:
        va = days(df, f"{year + 1}-01-01", f"{year + 10}-12-31")
        Xv, Yv = f(va), torch.tensor(targets(df, va))
    net = Net(arch, h, drop)
    opt = torch.optim.Adam(net.parameters(), lr=0.001, weight_decay=1e-3)
    g = np.random.default_rng(seed)
    val, tra = [], []
    for _ in range(epochs):
        net.train()
        loss_sum = []
        for a in g.permutation(np.arange(g.integers(0, 260), len(X) - 260, 260)):   # blocks of about five years, in time order
            loss = -utility(net(X[a:a + 260]), Y[a:a + 260])
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
            loss_sum.append(-loss.item())
        net.eval()
        tra.append(float(np.mean(loss_sum)))
        if year < 1999:
            with torch.no_grad():
                val.append(utility(net(Xv), Yv).item())
    n = sum(p.numel() for p in net.parameters())
    return {"arch": arch, "h": h, "drop": drop, "seed": seed, "year": year, "train": tra, "val": val, "params": n,
            "state": net.state_dict() if year == 1999 else None}


def simulate(df, W, start, end, cost=COST, w0=None):
    """W: rows (i, weights of ten industries and T-bills); trade at the close of day i = last trading day of a month"""
    R = np.c_[df.iloc[:, :10].to_numpy(), df["CASH"].to_numpy()]
    i0, i1 = start, end
    v, turn, vs = 1 - cost, 0.0, []
    h = v * W[i0]
    vs.append(v)
    for i in range(i0 + 1, i1 + 1):
        h = h * (1 + R[i])
        v = h.sum()
        if i in W and i < i1:
            tv = np.abs(W[i] - h / v).sum()
            v *= 1 - cost * tv
            turn += tv
            h = v * W[i]
        vs.append(v)
    return np.array(vs), turn


def stats(vs, turn, rf):
    """rf: daily T-bill returns of the same days; the Sharpe ratio uses the excess return"""
    r = vs[1:] / vs[:-1] - 1
    y = len(r) / 252
    return {"end": float(vs[-1] / vs[0]), "cagr": float((vs[-1] / vs[0]) ** (1 / y) - 1), "vol": float(r.std(ddof=1) * np.sqrt(252)),
            "mdd": float((vs / np.maximum.accumulate(vs) - 1).min()), "sharpe": float((r - rf).mean() / (r - rf).std(ddof=1) * np.sqrt(252)),
            "turn": float(turn / y)}


def month_ends(df, start="1999-12-31"):
    m = df.index.to_period("M")
    return [i for i in range(len(df) - 1) if m[i] != m[i + 1] and df.index[i] >= pd.Timestamp(start)]


def select():
    t0 = time.time()
    df = load("1999-12-31")
    for y in FOLDS:
        Y = torch.tensor(targets(df, days(df, f"{y + 1}-01-01", f"{y + 10}-12-31")))
        print("fold", y, "1/10 stocks:", round(utility(torch.full_like(Y, 0.1) * torch.tensor([1.0] * 10 + [0.0]), Y).item(), 4))
    jobs = [(a, h, d, s, y, EPOCHS) for a in ARCH for h, d in GRID for y in FOLDS for s in range(2)]
    with ProcessPoolExecutor(24) as ex:
        res = list(ex.map(train, jobs))
    table_, chosen = [], {}
    for a in ARCH:
        best = None
        for h, d in GRID:
            c = [r for r in res if (r["arch"], r["h"], r["drop"]) == (a, h, d)]
            v = np.mean([r["val"] for r in c], 0)
            e = int(v.argmax()) + 1
            folds = [float(np.mean([r["val"][e - 1] for r in c if r["year"] == y])) for y in FOLDS]
            table_.append({"arch": a, "h": h, "drop": d, "epochs": e, "val": float(v.max()), "first": float(v[0]), "folds": folds, "params": c[0]["params"],
                           "curve": v.round(5).tolist(), "train_curve": np.mean([r["train"] for r in c], 0).round(5).tolist()})
            if best is None or v.max() > best[0]:
                best = (v.max(), (h, d, e))
        chosen[a] = best[1]
    print(pd.DataFrame(table_).drop(columns=["curve", "train_curve"]).round(4).to_string(), f"\n{time.time() - t0:.0f} s", flush=True)
    with ProcessPoolExecutor(24) as ex:
        fin = list(ex.map(train, [(a, chosen[a][0], chosen[a][1], 100 + s, 1999, chosen[a][2]) for a in ARCH for s in range(SEEDS)]))
    torch.save(fin, os.path.join(RAW, "frozen.pt"))
    json.dump({"grid": table_, "chosen": chosen}, open(os.path.join(HERE, "select.json"), "w"), indent=1)
    print("chosen", chosen, f"{time.time() - t0:.0f} s")


def weights(df, fin, idx):
    """weights of every frozen network for the trades at the closes of days idx, from data up to the day before"""
    old = df.loc[:"1999-12-31"]
    x0 = inputs(old, days(old, "1928-01-01", "1999-12-31"))
    mean, sd = x0.mean((0, 1, 3))[:, None], x0.std((0, 1, 3))[:, None]
    Z, out = torch.tensor(np.clip((inputs(df, np.array(idx) - 1) - mean) / sd, -5, 5)), {}
    for r in fin:
        net = Net(r["arch"], r["h"], r["drop"])
        net.load_state_dict(r["state"])
        net.eval()
        with torch.no_grad():
            out[(r["arch"], r["seed"])] = net(Z).numpy()
    return out


if __name__ == "__main__":
    if sys.argv[1] == "select":
        select()
    elif sys.argv[1] == "check":
        df = load()
        fin = torch.load(os.path.join(RAW, "frozen.pt"), weights_only=True)[::SEEDS]
        me = month_ends(df)
        i = me[100]
        a = weights(df, fin, [i])
        d2 = df.copy()
        d2.iloc[i:] *= -3
        d3 = df.copy()
        d3.iloc[i - 1] *= -3
        for k, w in weights(d2, fin, [i]).items():
            print(k, "later returns do not matter:", np.array_equal(w, a[k]), "| the day before does:", not np.array_equal(weights(d3, fin, [i])[k], a[k]))
        print("last training target ends", df.index[days(df, "1928-01-01", "1999-12-31")[-1] + 1 + H].date(), "| last day loaded by training", load("1999-12-31").index[-1].date())
        # target by hand
        t = 5000
        print("target ok:", np.isclose(targets(df, [t])[0, 0], np.prod(1 + df.iloc[t + 2:t + 2 + H, 0].to_numpy()) - 1, atol=1e-6))
        # simulation by hand: one industry only, no cost -> buy and hold of that industry
        w = np.eye(11)[3]
        vs, _ = simulate(df, {j: w for j in me}, me[0], len(df) - 1, cost=0)
        print("simulation ok:", np.isclose(vs[-1], np.prod(1 + df.iloc[me[0] + 1:, 3].to_numpy())))
