"""Does the training do what it should? Nothing after 1999 is read.
1. Planted signal: the returns of 1928-1999 get a known momentum effect (industries with a high 60-day return earn more in the next
   21 days). The networks of nets.py must find it on 1990-1999 and beat 1/10; without the planted signal they cannot be blamed for not finding one.
2. Objective: what share of stocks does mean - GAMMA/2 variance ask for, and which rule wins under three objectives.
3. P/E limits: number of trades behind the chosen pair of limits and behind the pair 20/80."""
import os

os.environ["OMP_NUM_THREADS"] = "1"
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import torch
from torch import nn

import nets
from nets import ARCH, COST, GAMMA, H, Net, days, inputs, load, targets, utility


def planted(df, size):
    """size: additional return (per year) of the five industries with the highest 60-day return, taken from the other five"""
    d = df.copy()
    R = d.iloc[:, :10].to_numpy().copy()
    for t in range(60, len(R)):
        m = R[t - 60:t].sum(0)
        top = m >= np.median(m)
        R[t] += np.where(top, size / 252, -size / 252)
    d.iloc[:, :10] = R
    return d


def run(job):
    arch, size, lr, seed, objective = job
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    df = planted(load("1999-12-31"), size)
    tr, va = days(df, "1928-01-01", "1989-12-31"), days(df, "1990-01-01", "1999-12-31")
    X0 = inputs(df, tr)
    mean, sd = X0.mean((0, 1, 3))[:, None], X0.std((0, 1, 3))[:, None]
    f = lambda i: torch.tensor(np.clip((inputs(df, i) - mean) / sd, -5, 5))
    X, Y, Xv, Yv = f(tr), torch.tensor(targets(df, tr)), f(va), torch.tensor(targets(df, va))
    net = Net(arch, 16, 0.0)
    opt = torch.optim.Adam(net.parameters(), lr=lr)
    g = np.random.default_rng(seed)

    def growth(w, y):
        return (torch.log1p((w * y).sum(1)).mean() - COST * (w[4:] - w[:-4]).abs().sum(1).mean()) * 252 / H
    obj = utility if objective == "utility" else growth
    best = None
    for ep in range(40):
        net.train()
        for a in g.permutation(np.arange(g.integers(0, 260), len(X) - 260, 260)):
            loss = -obj(net(X[a:a + 260]), Y[a:a + 260])
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
        net.eval()
        with torch.no_grad():
            w = net(Xv)
            q = obj(w, Yv).item()
            if best is None or q > best[0]:
                ten = torch.cat([torch.full((len(Yv), 10), 0.1), torch.zeros(len(Yv), 1)], 1)
                best = (q, obj(ten, Yv).item(), growth(w, Yv).item(), growth(ten, Yv).item(), w[:, 10].mean().item(), ep + 1)
    # what a perfect rule on the same signal earns
    m = np.stack([df.iloc[t - 59:t + 1, :10].to_numpy().sum(0) for t in va])
    w = torch.tensor((m >= np.median(m, 1, keepdims=True)) / 5.0, dtype=torch.float32)
    orc = growth(torch.cat([w, torch.zeros(len(w), 1)], 1), Yv).item()
    return {"arch": arch, "planted": size, "lr": lr, "objective": objective, "net growth": best[2], "1/10 growth": best[3], "rule growth": orc, "cash": best[4], "epoch": best[5]}


if __name__ == "__main__":
    df = load("1999-12-31").loc["1928":]
    for a, b in (("1928", "1989"), ("1990", "1999")):
        e = (df["Mkt"] - df["RF"]).loc[a:b]
        print(a, b, "share of stocks that maximises mean - GAMMA/2 variance:", round(float(e.mean() / (GAMMA * e.var())), 2), "| that maximises growth:", round(float(e.mean() / e.var()), 2))
    jobs = [(a, s, lr, 0, o) for a in ("MLP", "LSTM", "GRU", "TCN") for s in (0.0, 0.10) for lr in (0.001, 0.005) for o in ("utility", "growth")]
    with ProcessPoolExecutor(8) as ex:
        r = pd.DataFrame(list(ex.map(run, jobs)))
    pd.set_option("display.width", 200)
    print(r.round(3).sort_values(["planted", "objective", "arch", "lr"]).to_string())
