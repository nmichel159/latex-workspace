"""Neural-network rebalancing of nine S&P 500 sector funds and a bond with a fixed rate.
Walk-forward: for every test year 2007-2026 ten small networks are trained only on earlier data; no setting was tuned on the test.
usage: python nn.py <talk folder>; writes nn.json beside this file (then run weights.js)."""
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
SECT = ["XLK", "XLF", "XLE", "XLV", "XLP", "XLY", "XLI", "XLB", "XLU"]
H, RATE, COST, GAMMA, SEEDS = 21, 0.043, 0.001, 5.0, 10


def load(talk):
    s = open(os.path.join(talk, "data-sp500.js"), encoding="utf-8").read().strip()
    j = json.loads(s[len("window.SP500 = "):].rstrip(";"))
    return pd.DataFrame({k: j["c"][k] for k in SECT}, index=pd.to_datetime(j["d"]))


def features(P):
    """(days, sectors, features) from closes up to the same day"""
    r = P.pct_change()
    f = [P / P.shift(k) - 1 for k in (21, 63, 126, 250)]
    f += [r.rolling(k).std() * np.sqrt(252) for k in (21, 63, 250)]
    f += [P / P.rolling(200).mean() - 1, P / P.rolling(250).max() - 1]
    X = np.stack([x.to_numpy() for x in f], axis=-1)
    market = np.repeat(X.mean(1, keepdims=True), X.shape[1], axis=1)        # the same features averaged over the sectors
    return np.concatenate([X, market], axis=-1)


class Net(torch.nn.Module):
    """one small network scores every sector; a second head scores the bond from the market features"""

    def __init__(self, k):
        super().__init__()
        self.sector = torch.nn.Sequential(torch.nn.Linear(k, 16), torch.nn.Tanh(), torch.nn.Dropout(0.1), torch.nn.Linear(16, 1))
        self.bond = torch.nn.Sequential(torch.nn.Linear(k // 2, 8), torch.nn.Tanh(), torch.nn.Dropout(0.1), torch.nn.Linear(8, 1))

    def forward(self, x):
        s = self.sector(x).squeeze(-1)
        return torch.softmax(torch.cat([s, self.bond(x[:, 0, x.shape[2] // 2:])], 1), 1)


def utility(w, y):
    """annual mean - GAMMA/2 variance of the 21-day portfolio returns after the cost of a change of weights in 21 days"""
    r = (w * y).sum(1)
    turn = (w[H:] - w[:-H]).abs().sum(1)
    return (r.mean() - COST * turn.mean()) * 252 / H - GAMMA / 2 * r.var() * 252 / H


def one(args):
    X, Y, days, year, seed = args
    torch.set_num_threads(1)
    torch.manual_seed(1000 * year + seed)
    end = int(np.searchsorted(days, np.datetime64(f"{year - 1}-12-31"), side="right")) - 1    # last day before the test year
    first = int(np.argmax(~np.isnan(X).any((1, 2))))
    # the sample of day t ends at the close of t+1+H; the weights of the test year are traded from day `end` on
    last = end - 1 - H
    cut = first + int(0.8 * (last - first))
    tr, va = slice(first, cut - H), slice(cut, last)                         # a gap of H days: the targets do not overlap
    m, s = X[tr].mean((0, 1)), X[tr].std((0, 1))
    Z = torch.tensor(np.clip((X - m) / s, -4, 4), dtype=torch.float32)
    y = torch.tensor(Y, dtype=torch.float32)
    net = Net(X.shape[2])
    opt = torch.optim.Adam(net.parameters(), lr=0.005, weight_decay=1e-3)
    best, state, wait, hist = -1e9, None, 0, []
    for ep in range(300):
        net.train()
        loss = -utility(net(Z[tr]), y[tr])
        opt.zero_grad()
        loss.backward()
        opt.step()
        net.eval()
        with torch.no_grad():
            u = utility(net(Z[va]), y[va]).item()
        hist.append([-loss.item(), u])
        if u > best:
            best, state, wait = u, {k: v.clone() for k, v in net.state_dict().items()}, 0
        else:
            wait += 1
            if wait >= 30:
                break
    net.load_state_dict(state)
    net.eval()
    nxt = int(np.searchsorted(days, np.datetime64(f"{year}-12-31"), side="right")) - 1
    with torch.no_grad():
        W = net(Z[end - 1:nxt + 1]).numpy()                                  # days end-1 .. last day of the year
        scores = [utility(net(Z[tr]), y[tr]).item(), utility(net(Z[va]), y[va]).item()]
        te = slice(end - 1, min(nxt + 1, len(days) - 1 - H))
        scores.append(utility(net(Z[te]), y[te]).item())
    return year, seed, end - 1, W, scores, hist if (seed == 0) else None


def prepare(P):
    X, C = features(P), P.to_numpy()
    n = len(P)
    Y = np.full((n, len(SECT) + 1), 0.0)
    Y[:n - 1 - H, :-1] = C[1 + H:] / C[1:n - H] - 1                          # bought at the close of t+1, held 21 days
    Y[:, -1] = (1 + RATE) ** (H / 252) - 1
    return X, Y


def main(talk):
    P = load(talk)
    X, Y = prepare(P)
    days = P.index.to_numpy()
    month = P.index.to_period("M")
    n = len(P)
    ends = [i for i in range(250, n - 1) if month[i] != month[i + 1]]
    years = range(2007, 2027)
    W = np.full((SEEDS, n, len(SECT) + 1), np.nan)
    scores, hist = {y: [] for y in years}, {}
    t0 = time.time()
    jobs = [(X, Y, days, y, s) for y in years for s in range(SEEDS)]
    with ProcessPoolExecutor(8) as ex:
        for y, s, a, w, sc, h in ex.map(one, jobs):
            k = np.arange(a, a + len(w))
            keep = k < (n if y == 2026 else n)
            W[s, k[keep]] = w[keep]
            scores[y].append(sc)
            if h:
                hist[y] = h
            if s == SEEDS - 1:
                print(y, np.round(np.mean(scores[y], 0), 3), f"{time.time() - t0:.0f} s", flush=True)
    start = int(np.searchsorted(days, np.datetime64("2006-12-31"), side="right")) - 1
    use = [i for i in ends if i >= start]
    # traded at the close of day i with the weights computed from day i-1
    ens = W.mean(0)
    out = {"start": start, "years": list(years), "scores": [np.mean(scores[y], 0).round(4).tolist() for y in years],
           "w": {str(i): ens[i - 1, :-1].round(5).tolist() for i in use},
           "seeds": [{str(i): W[s, i - 1, :-1].round(4).tolist() for i in use} for s in range(SEEDS)],
           "hist": {str(y): np.round(hist[y], 4).tolist() for y in (2007, 2026)}}
    json.dump(out, open(os.path.join(HERE, "nn.json"), "w"), separators=(",", ":"))
    print("months", len(use), "mean bond weight", ens[[i - 1 for i in use], -1].mean().round(3))


if __name__ == "__main__":
    talk = sys.argv[1]
    if "--check" in sys.argv:                                                # no look-ahead: later prices must not change earlier weights
        P = load(talk)
        X, Y = prepare(P)
        Q = P.copy()
        cut = 3000
        while P.index[cut].year == P.index[cut + 1].year:
            cut += 1                                                         # last trading day of a year: prices after it are changed
        rng = np.random.default_rng(1)
        Q.iloc[cut + 1:] *= np.exp(np.cumsum(rng.normal(0, 0.02, Q.iloc[cut + 1:].shape), 0))
        X2, Y2 = prepare(Q)
        y = int(P.index[cut].year) + 1
        a, b = one((X, Y, P.index.to_numpy(), y, 0)), one((X2, Y2, P.index.to_numpy(), y, 0))
        print("first trade", P.index[a[2] + 1].date(), "weights equal:", np.array_equal(a[3][0], b[3][0]), np.array_equal(a[3][1], b[3][1]),
              "| later weights differ:", not np.allclose(a[3][40], b[3][40]))
        Q = P.copy()
        Q.iloc[cut - 1:] *= 1.1 + 0.1 * np.arange(9)                         # deliberate defect: a change before the cut must be seen
        X3, Y3 = prepare(Q)
        print("the check sees a change of earlier prices:", not np.array_equal(one((X3, Y3, P.index.to_numpy(), y, 0))[3][0], a[3][0]))
    else:
        main(talk)
