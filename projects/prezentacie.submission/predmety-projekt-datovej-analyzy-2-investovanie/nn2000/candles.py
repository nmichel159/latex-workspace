"""The CNN of growth.py with one more input: a candle image of the same 52 blocks of 5 days. Everything else is the CNN row
of growth.py: ten CRSP industries (K. French), inputs of the set "výnosy", objective growth after costs, epochs chosen on the
four folds before 2000, five seeds, nets frozen 1999 and retrained 2009 and 2019. The industries have no open, high and low,
so each candle is drawn from the daily closes of its block: open = close before the block, close = last close, high and low =
extremes of the closes (with the open). Image per industry: 4 x 32 x 156 (industry up, industry down, market up, market down;
3 pixels per block, log price scaled to the window). Results go into growth.json and raw/growth.pt as arch "CNN + sviečky".
python candles.py select 40 | final [epochs] | time"""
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
from growth import ARCH, FOLDS, HID, LR, SEEDS, SETS, YEARS, Enc, days, growth, scaler
from nets import BLOCK, H, HERE, LEN, RAW, inputs, load, month_ends

NAME, KIND, ROWS = "CNN + sviečky", "výnosy", 32


def ohlc(df, idx):
    """weekly candles from daily closes: (sample, 11 series = 10 industries and the market, 52 blocks, 4 = o, h, l, c), log prices"""
    R = np.c_[df.iloc[:, :10].to_numpy(), df["Mkt"].to_numpy()]
    k = np.asarray(idx)[:, None] - np.arange(LEN * BLOCK)[::-1][None, :]
    lp = np.cumsum(np.log1p(R[k]), 1)                                          # log price in the window, day before the window = 0
    lp = np.concatenate([np.zeros((len(idx), 1, 11)), lp], 1)                  # (n, 261, 11)
    b = lp[:, 1:].reshape(len(idx), LEN, BLOCK, 11)
    o = lp[:, :-1:BLOCK][:, :LEN]                                              # close before each block
    c = b[:, :, -1]
    h, l = np.maximum(b.max(2), o), np.minimum(b.min(2), o)
    return np.stack([o, h, l, c], -1).transpose(0, 2, 1, 3).astype(np.float32)


def draw(q):
    """q: (N, 2, 52, 4) log o, h, l, c of an industry and the market -> image (N, 4, 32, 156)"""
    lo, hi = q[..., 2].amin(2, keepdim=True), q[..., 1].amax(2, keepdim=True)
    y = torch.round((q - lo[..., None]) / (hi - lo + 1e-9)[..., None] * (ROWS - 1))
    r = torch.arange(ROWS, dtype=q.dtype).view(1, 1, 1, ROWS)
    o, h, l, c = (y[..., i:i + 1] for i in range(4))
    wick = (r >= l) & (r <= h)
    body = (r >= torch.minimum(o, c)) & (r <= torch.maximum(o, c))
    up = (q[..., 3] >= q[..., 0])[..., None]
    cols = torch.stack([body, body | wick, body], -1).float()                  # (N, 2, 52, 32, 3)
    img = torch.stack([cols * up[..., None], cols * (~up)[..., None]], 2)     # (N, 2, 2, 52, 32, 3)
    return img.flatten(1, 2).permute(0, 1, 3, 2, 4).reshape(len(q), 4, ROWS, 3 * LEN).flip(2)


class Net(nn.Module):
    """the CNN encoder of growth.py on the numbers and a 2D CNN on the candles, joined to HID; the same heads as growth.Net"""

    def __init__(self, c, L):
        super().__init__()
        self.e = Enc("CNN", c, L)
        self.img = nn.Sequential(nn.Conv2d(4, 8, (5, 3), padding=(2, 1)), nn.ReLU(), nn.MaxPool2d((2, 3)),
                                 nn.Conv2d(8, HID, (3, 3), padding=1), nn.ReLU(), nn.AdaptiveAvgPool2d(1), nn.Flatten())
        self.join = nn.Sequential(nn.Linear(2 * HID, HID), nn.ReLU())
        self.s, self.b = nn.Linear(HID, 1), nn.Linear(HID, 1)

    def forward(self, x, q):
        n, k = x.shape[:2]
        pic = draw(torch.cat([q[:, :10, None], q[:, 10:11, None].expand(-1, 10, -1, -1, -1)], 2).flatten(0, 1))
        z = self.join(torch.cat([self.e(x.flatten(0, 1)), self.img(pic)], 1)).view(n, k, -1)
        return torch.softmax(torch.cat([self.s(z).squeeze(-1), self.b(z.mean(1))], 1), 1)


def fit(job):
    """as growth.fit for the CNN row; epochs: -cap = selection, n > 0 = final"""
    year, seed, epochs = job
    torch.set_num_threads(int(os.environ.get("CANDLE_THREADS", "2")))
    torch.manual_seed(1000 + seed)
    final = epochs > 0
    df = load()
    end = df.index.searchsorted(pd.Timestamp(f"{year if final else year + 10}-12-31"), side="right")
    d = df.iloc[:end]
    D = articles.prepare(d)
    tr = days(d, "1936-01-01", f"{year}-12-31")
    X0 = inputs(d, tr)
    sc = scaler(X0)
    X, Q, Y = sc(X0), torch.tensor(ohlc(d, tr)), torch.tensor(D["Y"][tr])
    if not final:
        va = days(d, f"{year + 1}-01-01", f"{year + 10}-12-31")
        Xv, Qv, Yv = sc(inputs(d, va)), torch.tensor(ohlc(d, va)), torch.tensor(D["Y"][va])
    net = Net(X.shape[2], X.shape[3])
    opt = torch.optim.Adam(net.parameters(), lr=LR)
    g, val = np.random.default_rng(seed), []
    t0 = time.time()
    for ep in range(abs(epochs)):
        print(year, seed, "epoch", ep + 1, f"{time.time() - t0:.0f} s", flush=True)
        net.train()
        for a in g.permutation(np.arange(g.integers(0, 260), len(X) - 260, 260)):
            loss = -growth(net(X[a:a + 260], Q[a:a + 260]), Y[a:a + 260])
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
        if not final:
            net.eval()
            with torch.no_grad():
                val.append(growth(net(Xv, Qv), Yv).item())
    if not final:
        ten = torch.cat([torch.full((len(Yv), 10), 0.1), torch.zeros(len(Yv), 1)], 1)
        return {"arch": NAME, "set": KIND, "year": year, "seed": seed, "val": val, "base": growth(ten, Yv).item()}
    net.eval()
    me = [i for i in month_ends(df) if i >= end - 1]
    idx = np.array(me) - 1
    with torch.no_grad():
        W = net(sc(inputs(df, idx)), torch.tensor(ohlc(df, idx))).numpy()
    return {"arch": NAME, "set": KIND, "year": year, "seed": seed, "i": me, "W": torch.tensor(W)}


def pool(jobs, key, workers):
    t0, out = time.time(), []
    with ProcessPoolExecutor(workers) as ex:
        fs = [ex.submit(fit, j) for j in jobs]
        for n, f in enumerate(as_completed(fs), 1):
            out.append(f.result())
            print(key, n, "of", len(jobs), f"{time.time() - t0:.0f} s", flush=True)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "time":                                                   # one fold, one seed, two epochs
        t0 = time.time()
        r = fit((1959, 0, -2))
        print("2 epochs on fold 1959:", f"{time.time() - t0:.0f} s", r["val"])
        df = load()
        q = torch.tensor(ohlc(df, [20000]))
        img = draw(torch.stack([q[:, 0], q[:, 10]], 1))
        print("image", tuple(img.shape), "pixels on", int(img.sum()), "| candle of block 51, industry 0:", np.round(np.exp(q[0, 0, 51].numpy()), 4))
        R = df.iloc[20000 - 4:20001, 0].to_numpy()
        P = np.exp(q[0, 0, 50, 3].item()) * np.cumprod(1 + R)
        print("by hand: close", round(P[-1], 4), "high", round(max(P.max(), np.exp(q[0, 0, 50, 3].item())), 4))
    elif sys.argv[1] == "select":
        cap = int(sys.argv[2])
        res = pool([(y, s, -cap) for y in FOLDS for s in range(2)], "select", 8)
        v = np.mean([r["val"] for r in res], 0)
        sm = np.convolve(np.r_[v[0], v, v[-1]], np.ones(3) / 3, "valid")
        e = int(sm.argmax()) + 1
        if e == len(v):
            print("WARNING best epoch is the last one; raise the cap")
        row = {"arch": NAME, "set": KIND, "epochs": e, "val": float(v[e - 1]), "base": float(np.mean([r["base"] for r in res])),
               "folds": [round(float(np.mean([r["val"][e - 1] - r["base"] for r in res if r["year"] == y])), 4) for y in FOLDS], "curve": v.round(5).tolist()}
        tab = [t for t in json.load(open(os.path.join(HERE, "growth.json"))) if t["arch"] != NAME] + [row]
        json.dump(tab, open(os.path.join(HERE, "growth.json"), "w"), indent=1)
        print({k: row[k] for k in ("epochs", "val", "base", "folds")}, "curve", [round(x, 3) for x in v])
    elif sys.argv[1] == "final":
        if len(sys.argv) > 2:                                                   # final <n>: the epochs of the CNN row, without a selection
            e = int(sys.argv[2])
        else:
            e = next(t["epochs"] for t in json.load(open(os.path.join(HERE, "growth.json"))) if t["arch"] == NAME)
        res = pool([(y, s, e) for y in YEARS for s in range(SEEDS)], "final", 15)
        old = [r for r in torch.load(os.path.join(RAW, "growth.pt"), weights_only=True) if r["arch"] != NAME]
        torch.save(old + res, os.path.join(RAW, "growth.pt"))
