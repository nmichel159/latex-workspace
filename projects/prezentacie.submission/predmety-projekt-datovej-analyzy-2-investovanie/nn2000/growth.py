"""Networks trained for what they are judged by: the growth of the portfolio after costs (mean log return - cost of the turnover).
audit.py showed that the former objective (mean - 5/2 variance) asked for money in T-bills and not for a higher result.
Two sets of inputs: returns and volatilities of 52 five-day blocks (nets.py), and the inputs of the papers (volatility-scaled
returns over 1 to 252 days, MACD) with P/E, EPS growth, yield spread and T-bill rate known at the time (articles.py).
The number of epochs is chosen on four expanding folds before 2000 (validation 1960-69, 70-79, 80-89, 90-99) and fixed.
Final networks: trained up to 1999 (frozen), and again up to 2009 and 2019 (a trading system retrained every ten years).
python growth.py select | final | check
Only some networks again: python growth.py select LSTM,GRU 60 (epoch cap 60, rows replaced in growth.json), then
python growth.py final LSTM,GRU (their entries replaced in raw/growth.pt). On 2026-12-02 LSTM and GRU were redone this way:
with the cap of 25 their best epoch was the last one (validation still rising)."""
import json
import os
import sys
import time

os.environ["OMP_NUM_THREADS"] = os.environ["MKL_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import pandas as pd
import torch
from torch import nn

import articles
from nets import COST, H, HERE, LEN, BLOCK, RAW, Causal, inputs, load, month_ends

ARCH = ["MLP", "CNN", "TCN", "LSTM", "GRU", "Transformer"]
SETS = ["výnosy", "články + P/E"]
FOLDS = [1959, 1969, 1979, 1989]
YEARS = [1999, 2009, 2019]
EPOCHS, SEEDS, HID, LR = 25, 5, 16, 0.005


class Enc(nn.Module):
    """sequence (n, channels, steps) -> HID"""

    def __init__(self, arch, c, L):
        super().__init__()
        self.arch = arch
        if arch == "MLP":
            self.f = nn.Sequential(nn.Flatten(), nn.Linear(c * L, HID), nn.Tanh(), nn.Linear(HID, HID), nn.Tanh())
        elif arch == "CNN":
            self.f = nn.Sequential(nn.Conv1d(c, HID, 5), nn.ReLU(), nn.MaxPool1d(2), nn.Conv1d(HID, HID, 3), nn.ReLU(), nn.AdaptiveAvgPool1d(1), nn.Flatten())
        elif arch == "TCN":
            self.f = nn.Sequential(*[Causal(c if i == 0 else HID, HID, 2 ** i) for i in range(4)])
        elif arch == "Transformer":
            self.inp, self.pos = nn.Linear(c, HID), nn.Parameter(0.02 * torch.randn(1, L, HID))
            self.f, self.norm = nn.TransformerEncoderLayer(HID, 2, 2 * HID, dropout=0.0, batch_first=True, norm_first=True), nn.LayerNorm(HID)
        else:
            self.f = (nn.LSTM if arch == "LSTM" else nn.GRU)(c, HID, batch_first=True)

    def forward(self, x):
        if self.arch in ("LSTM", "GRU"):
            return self.f(x.transpose(1, 2))[0][:, -1]
        if self.arch == "Transformer":
            return self.norm(self.f(self.inp(x.transpose(1, 2)) + self.pos)).mean(1)
        z = self.f(x)
        return z[:, :, -1] if self.arch == "TCN" else z


class Net(nn.Module):
    """scores of ten industries and of IB01/T-bills, softmax -> weights"""

    def __init__(self, arch, c, L):
        super().__init__()
        self.e, self.s, self.b = Enc(arch, c, L), nn.Linear(HID, 1), nn.Linear(HID, 1)

    def forward(self, x):
        n, k = x.shape[:2]
        z = self.e(x.flatten(0, 1)).view(n, k, -1)
        return torch.softmax(torch.cat([self.s(z).squeeze(-1), self.b(z.mean(1))], 1), 1)


def growth(w, y):
    """annual mean log return of the portfolio less the cost of the change of weights in 20 days (samples are 5 days apart)"""
    return (torch.log1p((w * y).sum(1)).mean() - COST * (w[4:] - w[:-4]).abs().sum(1).mean()) * 252 / H


def features(df, D, kind, idx):
    if kind == "výnosy":
        return inputs(df, idx)
    k = np.asarray(idx)[:, None] - 5 * np.arange(21)[::-1][None]                # 21 steps of five days
    x = D["F"][k].transpose(0, 2, 3, 1)                                         # sample, industry, 8, 21
    m = np.repeat(D["M"][k].transpose(0, 2, 1)[:, None], 10, 1)                 # P/E percentile, EPS growth, spread, T-bill
    return np.concatenate([x, m], 2).astype(np.float32)


def scaler(x):
    m, s = x.mean((0, 1, 3))[:, None], x.std((0, 1, 3))[:, None] + 1e-6
    return lambda z: torch.tensor(np.clip((z - m) / s, -5, 5))


def days(df, a, b):
    lo, hi = df.index.searchsorted(pd.Timestamp(a)), df.index.searchsorted(pd.Timestamp(b), side="right") - 1
    return np.arange(max(lo, LEN * BLOCK + 300), hi - H, 5)


def fit(job):
    arch, kind, year, seed, epochs = job                                        # epochs: None or -cap = selection, n > 0 = final
    torch.set_num_threads(1)
    torch.manual_seed(1000 + seed)
    final = epochs is not None and epochs > 0
    if not final:
        epochs = -epochs if epochs else EPOCHS
    df = load()
    end = df.index.searchsorted(pd.Timestamp(f"{year if final else year + 10}-12-31"), side="right")
    d = df.iloc[:end]                                                           # nothing after the last needed year
    D = articles.prepare(d)
    tr = days(d, "1936-01-01", f"{year}-12-31")
    X0 = features(d, D, kind, tr)
    sc = scaler(X0)
    X, Y = sc(X0), torch.tensor(D["Y"][tr])
    if not final:
        va = days(d, f"{year + 1}-01-01", f"{year + 10}-12-31")
        Xv, Yv = sc(features(d, D, kind, va)), torch.tensor(D["Y"][va])
    net = Net(arch, X.shape[2], X.shape[3])
    opt = torch.optim.Adam(net.parameters(), lr=LR)
    g, val = np.random.default_rng(seed), []
    for _ in range(epochs):
        net.train()
        for a in g.permutation(np.arange(g.integers(0, 260), len(X) - 260, 260)):
            loss = -growth(net(X[a:a + 260]), Y[a:a + 260])
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
        if not final:
            net.eval()
            with torch.no_grad():
                val.append(growth(net(Xv), Yv).item())
    if not final:
        ten = torch.cat([torch.full((len(Yv), 10), 0.1), torch.zeros(len(Yv), 1)], 1)
        return {"arch": arch, "set": kind, "year": year, "seed": seed, "val": val, "base": growth(ten, Yv).item()}
    net.eval()
    nxt = [y for y in YEARS if y > year]
    me = [i for i in month_ends(df) if i >= end - 1]                            # trades from the last day of `year` on
    D2 = articles.prepare(df)
    with torch.no_grad():
        W = net(sc(features(df, D2, kind, np.array(me) - 1))).numpy()           # data up to the day before the trade
    return {"arch": arch, "set": kind, "year": year, "seed": seed, "i": me, "W": torch.tensor(W)}


def pool(jobs, key):
    t0, out = time.time(), []
    with ProcessPoolExecutor(26) as ex:
        fs = [ex.submit(fit, j) for j in jobs]
        for n, f in enumerate(as_completed(fs), 1):
            out.append(f.result())
            if n % 24 == 0:
                print(key, n, "of", len(jobs), f"{time.time() - t0:.0f} s", flush=True)
    return out


if __name__ == "__main__":
    only = sys.argv[2].split(",") if len(sys.argv) > 2 else ARCH
    cap = int(sys.argv[3]) if len(sys.argv) > 3 else EPOCHS                    # passed to the workers in the job
    if sys.argv[1] == "select":
        res = pool([(a, k, y, s, -cap) for a in only for k in SETS for y in FOLDS for s in range(2)], "select")
        old = json.load(open(os.path.join(HERE, "growth.json"))) if only != ARCH else []
        tab = [t for t in old if t["arch"] not in only]
        for a in only:
            for k in SETS:
                c = [r for r in res if (r["arch"], r["set"]) == (a, k)]
                v = np.mean([r["val"] for r in c], 0)
                sm = np.convolve(np.r_[v[0], v, v[-1]], np.ones(3) / 3, "valid")  # average of three neighbouring epochs, not one lucky epoch
                e = int(sm.argmax()) + 1
                if e == len(v):
                    print("WARNING", a, k, "best epoch is the last one; raise the cap")
                tab.append({"arch": a, "set": k, "epochs": e, "val": float(v[e - 1]), "base": float(np.mean([r["base"] for r in c])),
                            "folds": [round(float(np.mean([r["val"][e - 1] - r["base"] for r in c if r["year"] == y])), 4) for y in FOLDS], "curve": v.round(5).tolist()})
        tab.sort(key=lambda t: (ARCH.index(t["arch"]), SETS.index(t["set"])))
        json.dump(tab, open(os.path.join(HERE, "growth.json"), "w"), indent=1)
        print(pd.DataFrame(tab).drop(columns="curve").round(4).to_string())
    elif sys.argv[1] == "final":
        tab = json.load(open(os.path.join(HERE, "growth.json")))
        res = pool([(t["arch"], t["set"], y, s, t["epochs"]) for t in tab if t["arch"] in only for y in YEARS for s in range(SEEDS)], "final")
        if only != ARCH:
            res = [r for r in torch.load(os.path.join(RAW, "growth.pt"), weights_only=True) if r["arch"] not in only] + res
        torch.save(res, os.path.join(RAW, "growth.pt"))
    else:
        df = load()
        i = month_ends(df)[130]
        a, b = df.copy(), df.copy()
        a.iloc[i:, :10] *= -2
        a.iloc[i:, a.columns.get_loc("Mkt")] *= -2
        b.iloc[i - 1, :10] *= -2
        D, E, F = (articles.prepare(x) for x in (df, a, b))
        for k in SETS:
            print(k, "later returns do not matter:", np.array_equal(features(df, D, k, [i - 1]), features(a, E, k, [i - 1])), "| the day before does:",
                  not np.array_equal(features(df, D, k, [i - 1]), features(b, F, k, [i - 1])))
        d = df.loc[:"1999-12-31"]
        t = days(d, "1936-01-01", "1999-12-31")
        print("last training target ends", d.index[t[-1] + 1 + H].date(), "| P/E input of 2008-10 = value of", "known quarter, checked in articles.signals")
