"""Candlestick CNN for portfolio weights, built like the weight networks of the deck (nn2000/nets.py):
input 52 blocks of 5 days of every sector and of the market, here drawn as candles (block open, high, low, close);
the same encoder for every sector, one score per sector and one for cash, softmax; utility mean - GAMMA/2 var - cost
turnover; training in blocks of 260 samples in time order; setting and epochs chosen on validation decades before 2000;
frozen networks traded at month ends 2000-2026 with weights from data up to the day before.
Each sample has two inputs: the candle image (52 weekly candles of the sector and of the market) and the numbers of
nets.py (return and volatility of every block, sector and market), so the network also knows the size of the moves.
Before 2000 sector ETFs do not exist: training uses one large stock per sector (IBM, AXP, XOM, JNJ, PG, DIS, CAT, DD, ED)
and the S&P 500 index (^GSPC) as the market; cash = one-month T-bills (K. French) before 2000, 4.3 % a year from 2000.
Data: Yahoo Finance (chart API), downloaded once into raw/ (git ignores raw/). Run: python cnn_sviecky_vahy.py
(about 15 minutes on a laptop CPU); QUICK=1 skips the choice of the setting and uses dropout 0.2 and 1 epoch, the
result of the full run. Output: sviecky_vahy.json here and data-cnnsv.js in the talk folder.
"""
import importlib.util
import io
import json
import os
import sys
import time
import zipfile

import numpy as np
import pandas as pd
import torch
from torch import nn

HERE = os.path.dirname(os.path.abspath(__file__))
OHLC = ETF = os.path.join(HERE, "raw")
RAW = os.path.join(HERE, "..", "nn2000", "raw")                        # K. French factors (T-bills)
TALK = os.path.join(HERE, "..", "..", "..", "prezentacie", "predmety", "projekt-datovej-analyzy-2", "investovanie")
H, BLOCK, LEN, GAMMA, COST, STEP, EPOCHS = 21, 5, 52, 5.0, 0.001, 5, 40
GRID = [(h, d) for h in (8, 16) for d in (0.0, 0.2)]
FOLDS = [1984, 1989]
PROXY = ["IBM", "AXP", "XOM", "JNJ", "PG", "DIS", "CAT", "DD", "ED"]
SECT = ["XLK", "XLF", "XLE", "XLV", "XLP", "XLY", "XLI", "XLB", "XLU"]
VYSKA = 32
torch.set_num_threads(8)


def rf_daily():
    z = zipfile.ZipFile(os.path.join(RAW, "ff_factors_daily.zip"))
    t = z.read(z.namelist()[0]).decode("latin1").splitlines()
    i = next(k for k, x in enumerate(t) if x.startswith(",Mkt-RF"))
    j = next(k for k in range(i + 1, len(t)) if not t[k][:8].strip().isdigit())
    df = pd.read_csv(io.StringIO("\n".join(t[i:j])), index_col=0)
    df.index = pd.to_datetime(df.index.astype(str).str.strip(), format="%Y%m%d")
    return df["RF"].astype(float) / 100


def download():
    """daily OHLC from Yahoo with the stiahni() of the talk (prebuild.py), once"""
    os.makedirs(OHLC, exist_ok=True)
    spec = importlib.util.spec_from_file_location("pb", os.path.join(TALK, "prebuild.py"))
    pb = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, ["x"]
    spec.loader.exec_module(pb)
    sys.argv = argv
    for t, a in [(t, "1962-01-01") for t in PROXY + ["^GSPC"]] + [(t, "1998-12-22") for t in SECT + ["SPY"]]:
        f = os.path.join(OHLC, t.replace("^", "") + ".csv")
        if not os.path.exists(f):
            pb.stiahni(t, a, "2026-10-31").to_csv(f)
            time.sleep(1.0)


download()


def panel(folder, tickers, market, start, end):
    px = {t: pd.read_csv(os.path.join(folder, t.replace("^", "") + ".csv"), index_col=0, parse_dates=True) for t in tickers + [market]}
    d = px[market].index
    d = d[(d >= start) & (d <= end)]
    for t in tickers:
        d = d.intersection(px[t].index)
    A = np.stack([px[t][["open", "high", "low", "close"]].reindex(d).to_numpy() for t in tickers + [market]], 0)   # asset, day, OHLC
    return d, A


def candles(a):
    """a: (LEN, 4) block O, H, L, C -> image (2, VYSKA, 3*LEN), like obrazok() of the CNN slide but with 52 candles"""
    lo, hi = np.log(a[:, 2].min()), np.log(a[:, 1].max())
    y = lambda p: int(round((np.log(p) - lo) / (hi - lo + 1e-12) * (VYSKA - 1)))
    img = np.zeros((2, VYSKA, 3 * LEN), np.uint8)
    for d, (o, h, l, c) in enumerate(a):
        k, x = (0 if c >= o else 1), 3 * d
        img[k, y(l):y(h) + 1, x + 1] = 1
        p, q = sorted((y(o), y(c)))
        img[k, p:q + 1, x:x + 3] = 1
    return img[:, ::-1, :]


def blocks(A, t):
    """52 blocks of 5 days ending at day t for every asset: (asset, LEN, 4)"""
    s = A[:, t - LEN * BLOCK + 1:t + 1].reshape(A.shape[0], LEN, BLOCK, 4)
    return np.stack([s[:, :, 0, 0], s[:, :, :, 1].max(2), s[:, :, :, 2].min(2), s[:, :, -1, 3]], 2)


def inputs(A, idx):
    """(n, 9, 4, VYSKA, 3*LEN) uint8: channels 0-1 the sector's candles, 2-3 the market's candles"""
    out = np.zeros((len(idx), 9, 4, VYSKA, 3 * LEN), np.uint8)
    for n, t in enumerate(idx):
        b = blocks(A, t)
        m = candles(b[9])
        for k in range(9):
            out[n, k, :2] = candles(b[k])
            out[n, k, 2:] = m
    return out


def targets(A, cash, idx):
    C = A[:9, :, 3].T
    i = np.asarray(idx)
    g = C[i + 1 + H] / C[i + 1] - 1
    c = np.exp(np.array([np.log1p(cash[k + 2:k + 2 + H]).sum() for k in i])) - 1
    return np.c_[g, c].astype(np.float32)


def inputs_num(A, idx):
    """(n, 9, 4, LEN): block return and block volatility of the sector, and of the market (as inputs() in nets.py)"""
    C = A[:, :, 3]
    r = np.vstack([np.zeros((1, A.shape[0])), np.diff(np.log(C), axis=1).T]).T          # daily log returns
    out = np.zeros((len(idx), 9, 4, LEN), np.float32)
    for n, t in enumerate(idx):
        s = r[:, t - LEN * BLOCK + 1:t + 1].reshape(A.shape[0], LEN, BLOCK)
        br, bv = s.sum(2), s.std(2)
        out[n, :, 0], out[n, :, 1] = br[:9], bv[:9]
        out[n, :, 2], out[n, :, 3] = br[9], bv[9]
    return out


class NumEnc(nn.Module):
    """the 1-D CNN of nets.py"""
    def __init__(self, h):
        super().__init__()
        self.f = nn.Sequential(nn.Conv1d(4, h, 5), nn.ReLU(), nn.MaxPool1d(2), nn.Conv1d(h, h, 5), nn.ReLU(), nn.AdaptiveAvgPool1d(1), nn.Flatten())

    def forward(self, x):
        return self.f(x)


class Encoder(nn.Module):
    """two convolutions over the candle image, as the 1-D CNN of nets.py has two convolutions over the 52 blocks"""
    def __init__(self, h):
        super().__init__()
        self.f = nn.Sequential(nn.Conv2d(4, h, (5, 5)), nn.ReLU(), nn.MaxPool2d(2), nn.Conv2d(h, h, (5, 5)), nn.ReLU(),
                               nn.AdaptiveAvgPool2d(1), nn.Flatten())

    def forward(self, x):
        return self.f(x)


class Net(nn.Module):
    """mode "obe": candle image and numbers; mode "cisla": numbers only (the weight CNN of the deck)"""
    def __init__(self, h, drop, mode):
        super().__init__()
        self.mode = mode
        self.num = NumEnc(h)
        self.img = Encoder(h) if mode == "obe" else None
        k = 2 * h if mode == "obe" else h
        self.drop, self.s, self.b = nn.Dropout(drop), nn.Linear(k, 1), nn.Linear(k, 1)

    def forward(self, x):
        xi, xn = x
        n, k = xn.shape[:2]
        e = self.num(xn.flatten(0, 1))
        if self.mode == "obe":
            e = torch.cat([e, self.img(xi.flatten(0, 1).float())], 1)
        e = self.drop(e).view(n, k, -1)
        return torch.softmax(torch.cat([self.s(e).squeeze(-1), self.b(e.mean(1))], 1), 1)


def utility(w, y):
    r = (w * y).sum(1)
    turn = (w[4:] - w[:-4]).abs().sum(1)
    return (r.mean() - COST * turn.mean()) * 252 / H - GAMMA / 2 * r.var() * 252 / H


def days(d, a, b, first):
    lo, hi = d.searchsorted(pd.Timestamp(a)), d.searchsorted(pd.Timestamp(b), side="right") - 1
    return np.arange(max(lo, first), hi - H, STEP)


dP, AP = panel(OHLC, PROXY, "^GSPC", "1973-06-01", "1999-12-31")
rf = rf_daily().reindex(dP).ffill().fillna(0).to_numpy()
FIRST = dP.searchsorted(pd.Timestamp("1974-07-01"))            # 52 blocks of DD and AXP before the first sample
print(f"zástupcovia {dP[0].date()} - {dP[-1].date()}, prvá vzorka {dP[FIRST].date()}", flush=True)
cacheX = {}


_n0 = inputs_num(AP, days(dP, "1974-01-01", "1999-12-31", FIRST))
NMEAN, NSD = _n0.mean((0, 1, 3))[:, None], _n0.std((0, 1, 3))[:, None]


def num(A, idx):
    return torch.tensor(np.clip((inputs_num(A, idx) - NMEAN) / NSD, -5, 5))


def data(a, b):
    idx = days(dP, a, b, FIRST)
    key = (a, b)
    if key not in cacheX:
        cacheX[key] = ((torch.tensor(inputs(AP, idx)), num(AP, idx)), torch.tensor(targets(AP, rf, idx)))
    return cacheX[key]


def train(h, drop, seed, year, epochs, mode):
    torch.manual_seed(seed)
    X, Y = data("1974-01-01", f"{year}-12-31")
    Xv, Yv = data(f"{year + 1}-01-01", f"{year + 10}-12-31") if year < 1999 else (None, None)
    net = Net(h, drop, mode)
    opt = torch.optim.Adam(net.parameters(), lr=0.001, weight_decay=1e-3)
    g = np.random.default_rng(seed)
    val = []
    for _ in range(epochs):
        net.train()
        for a in g.permutation(np.arange(g.integers(0, 260), len(Y) - 260, 260)):
            loss = -utility(net((X[0][a:a + 260], X[1][a:a + 260])), Y[a:a + 260])
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
        if Xv is not None:
            net.eval()
            with torch.no_grad():
                val.append(utility(net(Xv), Yv).item())
    return net, val



t0 = time.time()
dE, AE = panel(ETF, SECT, "^GSPC", "1998-12-22", "2026-10-31")
R = np.vstack([np.zeros((1, 10)), np.c_[AE[:9, 1:, 3].T / AE[:9, :-1, 3].T - 1, np.full(len(dE) - 1, 1.043 ** (1 / 252) - 1)]])
mm = dE.to_period("M")
me = [i for i in range(len(dE) - 1) if mm[i] != mm[i + 1] and i - 1 >= LEN * BLOCK - 1]
ZI, ZN = torch.tensor(inputs(AE, [i - 1 for i in me])), num(AE, [i - 1 for i in me])


def simulate(W):
    i0, i1 = me[0], len(dE) - 1
    v, turn, vs = 1 - COST, 0.0, [1 - COST]
    hld = v * W[i0]
    for i in range(i0 + 1, i1 + 1):
        hld = hld * (1 + R[i])
        v = hld.sum()
        if i in W and i < i1:
            tv = np.abs(W[i] - hld / v).sum()
            v *= 1 - COST * tv
            turn += tv
            hld = v * W[i]
        vs.append(v)
    vs = np.array(vs)
    r = vs[1:] / vs[:-1] - 1
    y = len(r) / 252
    return {"koniec": 100 * vs[-1], "pa": vs[-1] ** (1 / y) - 1, "vol": r.std() * np.sqrt(252), "dd": (vs / np.maximum.accumulate(vs) - 1).min(), "obrat": turn / y}, vs


def show(n, s, x=""):
    print(f"{n:34s} zo 100 {s['koniec']:6.0f}  p. a. {s['pa']:6.1%}  volat. {s['vol']:5.1%}  max. prepad {s['dd']:6.1%}  obrat {s.get('obrat', 0):4.1f}x {x}", flush=True)



QUICK = bool(os.environ.get("QUICK"))
mode = "obe"
res = {}
for drop in ([] if QUICK else (0.0, 0.2)):
    curves = [train(16, drop, s, y, EPOCHS, mode)[1] for y in FOLDS for s in range(2)]
    v = np.mean(curves, 0)
    res[drop] = (float(v.max()), int(v.argmax()) + 1)
    print(f"drop={drop}: najlepšia validácia {v.max():.4f} po {v.argmax() + 1} ep. (po 40.: {v[-1]:.4f}) [{time.time() - t0:.0f} s]", flush=True)
drop, (vb, ep) = max(res.items(), key=lambda kv: kv[1][0]) if res else (0.2, (None, 1))
cash_d = 1.043 ** (1 / 252) - 1


def run(W):
    """simulate() of nets.py with the turnover of every trade kept"""
    i0, i1 = me[0], len(dE) - 1
    v, vs, tvs = 1 - COST, [1 - COST], {}
    hld = v * W[i0]
    for i in range(i0 + 1, i1 + 1):
        hld = hld * (1 + R[i])
        v = hld.sum()
        if i in W and i < i1:
            tv = np.abs(W[i] - hld / v).sum()
            v *= 1 - COST * tv
            tvs[i] = tv
            hld = v * W[i]
        vs.append(v)
    return np.array(vs), tvs


PER = {"2000–2026": ("1999-12-31", "2026-09-30"), "2000–2009": ("1999-12-31", "2009-12-31"), "2010–2019": ("2009-12-31", "2019-12-31"), "2020–2026": ("2019-12-31", "2026-09-30")}
days_ = dE[me[0]:]


def stats(vs, tvs, a, b):
    """as stats() of nets.py: end, cagr, daily volatility, drawdown, Sharpe over the cash return, turnover a year"""
    j0 = max(0, days_.searchsorted(pd.Timestamp(a), side="right") - 1)
    j1 = days_.searchsorted(pd.Timestamp(b), side="right") - 1
    x = vs[j0:j1 + 1] / vs[j0]
    r = x[1:] / x[:-1] - 1
    y = len(r) / 252
    turn = sum(t for i, t in tvs.items() if days_[j0] < dE[i] <= days_[j1])
    return {"end": float(x[-1]), "cagr": float(x[-1] ** (1 / y) - 1), "vol": float(r.std(ddof=1) * np.sqrt(252)),
            "mdd": float((x / np.maximum.accumulate(x) - 1).min()), "sharpe": float((r - cash_d).mean() / (r - cash_d).std(ddof=1) * np.sqrt(252)),
            "turn": float(turn / y)}


runs = []
for s_ in range(5):
    net = train(16, drop, 100 + s_, 1999, ep, mode)[0].eval()
    with torch.no_grad():
        W = net((ZI, ZN)).numpy()
    vs, tvs = run({i: W[n] for n, i in enumerate(me)})
    runs.append({"vs": vs, "tvs": tvs, "top": float(W[:, :9].max(1).mean()), "cash": float(W[:, 9].mean())})
    print(f"seed {s_}: zo 100 {100 * vs[-1]:.0f}, hotovosť Ø {W[:, 9].mean():.0%}, najv. váha Ø {W[:, :9].max(1).mean():.0%}", flush=True)
ends = [r["vs"][-1] for r in runs]
mid = int(np.argsort(ends)[len(ends) // 2])
print(f"5 sietí: {', '.join(f'{100 * e:.0f}' for e in ends)}; medián seed {mid} [{time.time() - t0:.0f} s]", flush=True)

# the weekly grid of data-articles.js: value on the last trading day on or before each date, 1 before the first trade
art = open(os.path.join(TALK, "data-articles.js"), encoding="utf-8").read()
grid = json.loads(art[art.index("{"):art.rindex("}") + 1])["d"]
vsm = runs[mid]["vs"]
line = []
for g in grid:
    j = days_.searchsorted(pd.Timestamp(g), side="right") - 1
    line.append(1.0 if j < 0 else round(float(vsm[j] / vsm[0]), 5))
out = {"name": "Sviečková CNN (ETF)", "start": str(days_[0].date()), "drop": drop, "epochs": ep, "line": line,
       "stats": {p: stats(vsm, runs[mid]["tvs"], a, b) for p, (a, b) in PER.items()},
       "seeds": {p: [stats(r["vs"], r["tvs"], a, b) for r in runs] for p, (a, b) in PER.items()},
       "top": runs[mid]["top"], "cash": runs[mid]["cash"]}
json.dump(out, open(os.path.join(HERE, "sviecky_vahy.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
open(os.path.join(TALK, "data-cnnsv.js"), "w", encoding="utf-8", newline="\n").write("window.CNNSV = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
for p in PER:
    print(p, {k: round(v, 3) for k, v in out["stats"][p].items()}, "seeds", [round(100 * x["end"]) for x in out["seeds"][p]])
