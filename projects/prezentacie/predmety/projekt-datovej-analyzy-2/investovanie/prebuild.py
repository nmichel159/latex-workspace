"""Build-time data for the investing talk.

1. Downloads daily prices of TICKERS from Yahoo Finance (chart API), adjusted for splits and dividends; files that
   already exist in <cache>/data/ are not downloaded again.
2. Trains two small convolutional networks on candlestick images (pattern recognition, 5-day direction); the models
   and results are reused while this script and the data are unchanged.
3. Writes <cache>/data-cache.json, which the build injects into the HTML as window.DATA_CACHE.

Usage: python prebuild.py <cache_dir> [--retrain]
"""
import hashlib
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone

import numpy as np
import pandas as pd

TICKERS = ["AAPL", "MSFT", "AMZN", "GOOGL", "JPM", "XOM", "JNJ", "PG", "KO",
           "WMT", "INTC", "CSCO", "PFE", "IBM", "DIS", "MCD", "CAT", "HD"]
START, END = "2006-01-01", "2026-10-31"
SHOW = "AAPL"

# ==== DOWNLOAD ====
import json
import time
import urllib.request
from datetime import datetime, timezone

import pandas as pd


def stiahni(ticker, start="2006-01-01", end="2026-10-31"):
    """Denné ceny z Yahoo Finance (chart API), upravené o splity a dividendy."""
    p1, p2 = (int(datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()) for d in (start, end))
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
           f"?period1={p1}&period2={p2}&interval=1d&events=split%2Cdiv")
    req = urllib.request.Request(url, headers={"User-Agent": "investovanie-prezentacia/1.0"})
    r = json.load(urllib.request.urlopen(req, timeout=60))["chart"]["result"][0]
    q, adj = r["indicators"]["quote"][0], r["indicators"]["adjclose"][0]["adjclose"]
    df = pd.DataFrame({"open": q["open"], "high": q["high"], "low": q["low"], "close": q["close"], "adj": adj},
                      index=pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna()
    k = df["adj"] / df["close"]                    # faktor dividend (splity sú už v cenách)
    return pd.DataFrame({"open": df["open"] * k, "high": df["high"] * k,
                         "low": df["low"] * k, "close": df["adj"]})

# ==== IMAGES ====
import numpy as np

DNI, VYSKA = 20, 32                                 # 20 sviečok, 32 riadkov, 3 pixely na deň


def obrazok(okno):
    """okno: pole (20, 4) s O, H, L, C -> obrázok (2, 32, 60); kanál 0 rastúce, kanál 1 klesajúce sviečky"""
    lo, hi = np.log(okno[:, 2].min()), np.log(okno[:, 1].max())
    y = lambda p: int(round((np.log(p) - lo) / (hi - lo + 1e-12) * (VYSKA - 1)))
    img = np.zeros((2, VYSKA, 3 * DNI), np.uint8)
    for d, (o, h, l, c) in enumerate(okno):
        k, x = (0 if c >= o else 1), 3 * d
        img[k, y(l):y(h) + 1, x + 1] = 1            # knôt
        a, b = sorted((y(o), y(c)))
        img[k, a:b + 1, x:x + 3] = 1                # telo
    return img[:, ::-1, :].copy()                   # vysoká cena hore

# ==== PATTERNS ====
VZORY = ["žiadny", "doji", "kladivo", "býčie pohltenie", "medvedie pohltenie"]


def vzor(pred, dnes):
    """pravidlá pre posledné dve sviečky (O, H, L, C); vráti index do VZORY"""
    po, ph, pl, pc = pred
    o, h, l, c = dnes
    telo, rozpatie = abs(c - o), h - l
    if rozpatie <= 0:
        return 0
    if pc < po and c > o and o <= pc and c >= po and telo > abs(pc - po):
        return 3                                    # býčie pohltenie
    if pc > po and c < o and o >= pc and c <= po and telo > abs(pc - po):
        return 4                                    # medvedie pohltenie
    if telo <= 0.1 * rozpatie:
        return 1                                    # doji
    dolny, horny = min(o, c) - l, h - max(o, c)
    if dolny >= 2 * telo and horny <= 0.5 * telo:
        return 2                                    # kladivo
    return 0

# ==== DATASET ====
def dataset(ceny, krok=2, horizont=5):
    """ceny: {ticker: DataFrame}; vráti obrázky, vzor posledných dvoch dní, smer o 5 dní, dátum a ticker"""
    X, yv, ys, dat, tick = [], [], [], [], []
    for t_, df in ceny.items():
        a = df[["open", "high", "low", "close"]].to_numpy()
        for t in range(DNI - 1, len(a) - horizont, krok):
            okno = a[t - DNI + 1:t + 1]
            X.append(obrazok(okno))
            yv.append(vzor(okno[-2], okno[-1]))
            ys.append(int(a[t + horizont, 3] > a[t, 3]))   # rast o 5 obchodných dní
            dat.append(df.index[t])
            tick.append(t_)
    return np.stack(X), np.array(yv), np.array(ys), pd.DatetimeIndex(dat), np.array(tick)

# ==== MODEL ====
import torch
import torch.nn as nn


class SviecokCNN(nn.Module):
    """3 konvolučné vrstvy (lokálne tvary sviečok) + lineárna vrstva (poloha tvarov v okne)"""
    def __init__(self, triedy):
        super().__init__()
        self.konv = nn.Sequential(
            nn.Conv2d(2, 16, (5, 3), padding=(2, 1)), nn.ReLU(), nn.MaxPool2d((2, 1)),
            nn.Conv2d(16, 32, (5, 3), padding=(2, 1)), nn.ReLU(), nn.MaxPool2d((2, 1)),
            nn.Conv2d(32, 64, (3, 3), padding=1), nn.ReLU(), nn.MaxPool2d((2, 2)))
        self.hlava = nn.Sequential(nn.Flatten(), nn.Dropout(0.3), nn.Linear(64 * 4 * 30, triedy))

    def forward(self, x):
        return self.hlava(self.konv(x))

# ==== TRAIN ====
def trenuj(X, y, Xv, yv, triedy, epochy=6, seed=0):
    """Adam, krížová entropia s váhami tried (zriedkavé vzory majú väčšiu váhu)"""
    torch.manual_seed(seed)
    np.random.seed(seed)
    model = SviecokCNN(triedy)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    pocty = np.bincount(y, minlength=triedy)
    vahy = torch.tensor(len(y) / (triedy * np.maximum(pocty, 1)), dtype=torch.float32)
    strata = nn.CrossEntropyLoss(weight=vahy)
    historia = []
    for ep in range(epochy):
        model.train()
        poradie = np.random.permutation(len(X))
        for i in range(0, len(X), 256):
            idx = poradie[i:i + 256]
            xb, yb = torch.from_numpy(X[idx]).float(), torch.from_numpy(y[idx])
            opt.zero_grad()
            loss = strata(model(xb), yb)
            loss.backward()
            opt.step()
        historia.append({"epocha": ep + 1, "ucenie": presnost(model, X, y), "validacia": presnost(model, Xv, yv)})
        print(f"  epocha {ep + 1}: presnosť učenie {historia[-1]['ucenie']:.3f}, validácia {historia[-1]['validacia']:.3f}")
    return model, historia


def pravdepodobnosti(model, X):
    model.eval()
    with torch.no_grad():
        return torch.cat([torch.softmax(model(torch.from_numpy(X[i:i + 2048]).float()), 1)
                          for i in range(0, len(X), 2048)]).numpy()


def presnost(model, X, y):
    return float((pravdepodobnosti(model, X).argmax(1) == y).mean())
# ==== END ====


def sha_of(paths, extra=""):
    h = hashlib.sha256(extra.encode())
    for p in paths:
        with open(p, "rb") as f:
            h.update(f.read())
    return h.hexdigest()


def ml_key(files):
    """hash of what the trained models depend on: the image/model/training code, train_all and the data;
    edits elsewhere in this script (e.g. what is written for the slides) do not trigger retraining"""
    import inspect
    src = open(__file__, encoding="utf-8").read()
    ml_code = src[src.index("# ==== IMAGES ===="):src.index("# ==== END ====")] + inspect.getsource(train_all)
    return sha_of(files, extra=ml_code)


def auc(score, y):
    """plocha pod ROC krivkou cez poradie (Mann-Whitney)"""
    r = pd.Series(score).rank().to_numpy()
    n1 = y.sum()
    n0 = len(y) - n1
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def main():
    cache = sys.argv[1]
    retrain = "--retrain" in sys.argv
    ddir = os.path.join(cache, "data")
    mdir = os.path.join(cache, "ml")
    os.makedirs(ddir, exist_ok=True)
    os.makedirs(mdir, exist_ok=True)

    # 1. data, downloaded once
    ceny = {}
    for t in TICKERS:
        path = os.path.join(ddir, f"{t}.csv")
        if not os.path.exists(path):
            print(f"prebuild: downloading {t}")
            stiahni(t, START, END).to_csv(path, float_format="%.6f")
            time.sleep(1.0)
        ceny[t] = pd.read_csv(path, index_col=0, parse_dates=True)

    # 2. models, trained once per version of this script and the data
    files = [os.path.join(ddir, f"{t}.csv") for t in TICKERS]
    key = ml_key(files)
    keyfile = os.path.join(mdir, "inputs.sha256")
    resfile = os.path.join(mdir, "results.json")
    if not retrain and os.path.exists(keyfile) and open(keyfile).read().strip() == key and os.path.exists(resfile):
        print("prebuild: data and script unchanged, reusing trained models and results")
        ml = json.load(open(resfile, encoding="utf-8"))
    else:
        ml = train_all(ceny, mdir)
        json.dump(ml, open(resfile, "w", encoding="utf-8"))
        open(keyfile, "w").write(key)

    # 3. data for the slides
    a = ceny[SHOW]
    out = {
        "source": "Yahoo Finance (chart API), upravené o splity a dividendy",
        "period": [str(a.index[0].date()), str(a.index[-1].date())],
        "tickers": TICKERS,
        "show": SHOW,
        "px": {"d": [str(d.date()) for d in a.index],
               **{k: [round(v, 4) for v in a[col]] for k, col in
                  (("o", "open"), ("h", "high"), ("l", "low"), ("c", "close"))}},
        "cnn": ml,
        # closes of all stocks on the shown stock's dates (5 significant digits), for the rule scan
        "all": {"d": [str(d.date()) for d in a.index],
                "c": {t: [float(f"{v:.5g}") for v in df["close"].reindex(a.index).ffill().bfill()]
                      for t, df in ceny.items()}},
    }
    with open(os.path.join(cache, "data-cache.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("prebuild: wrote data-cache.json")


def train_all(ceny, mdir):
    t0 = time.time()
    X, yv, ys, dat, tick = dataset(ceny)
    tr, va, te = dat < "2018-01-01", (dat >= "2018-01-01") & (dat < "2019-01-01"), dat >= "2019-01-01"
    print(f"prebuild: {len(X)} images ({time.time() - t0:.0f} s); train {tr.sum()}, val {va.sum()}, test {te.sum()}")

    print("prebuild: training the pattern network")
    m_v, h_v = trenuj(X[tr], yv[tr], X[va], yv[va], len(VZORY), epochy=15)
    print("prebuild: training the direction network")
    m_s, h_s = trenuj(X[tr], ys[tr], X[va], ys[va], 2, epochy=10)
    torch.save(m_v.state_dict(), os.path.join(mdir, "vzory.pt"))
    torch.save(m_s.state_dict(), os.path.join(mdir, "smer.pt"))

    pv, ps = pravdepodobnosti(m_v, X[te]), pravdepodobnosti(m_s, X[te])
    conf = np.zeros((len(VZORY), len(VZORY)), int)
    for t_, p_ in zip(yv[te], pv.argmax(1)):
        conf[t_, p_] += 1
    yt = ys[te]
    by_year = []
    for yr in sorted(set(dat[te].year)):
        m = dat[te].year == yr
        by_year.append({"rok": int(yr), "presnost": float((ps[m].argmax(1) == yt[m]).mean()),
                        "vzdy_rast": float(yt[m].mean()), "n": int(m.sum())})

    # the shown stock: every test day (stride 1) with the networks' outputs
    a = ceny[SHOW][["open", "high", "low", "close"]].to_numpy()
    idx = [t for t in range(DNI - 1, len(a)) if ceny[SHOW].index[t] >= pd.Timestamp("2019-01-01")]
    Xa = np.stack([obrazok(a[t - DNI + 1:t + 1]) for t in idx])
    pva, psa = pravdepodobnosti(m_v, Xa), pravdepodobnosti(m_s, Xa)
    rules = [vzor(a[t - 1], a[t]) for t in idx]
    fut = [int(a[t + 5, 3] > a[t, 3]) if t + 5 < len(a) else -1 for t in idx]

    return {
        "vzory": VZORY,
        "n": {"ucenie": int(tr.sum()), "validacia": int(va.sum()), "test": int(te.sum()), "akcie": len(ceny)},
        "split": ["do 2017", "2018", "2019 a neskôr"],
        "vzor": {"presnost": float((pv.argmax(1) == yv[te]).mean()), "matica": conf.tolist(),
                 "historia": h_v, "pocty_test": np.bincount(yv[te], minlength=len(VZORY)).tolist()},
        "smer": {"presnost": float((ps.argmax(1) == yt).mean()), "vzdy_rast": float(yt.mean()),
                 "auc": auc(ps[:, 1], yt), "roky": by_year, "historia": h_s},
        "den": {"i": idx, "pv": np.round(pva, 3).tolist(), "pr": np.round(psa[:, 1], 3).tolist(),
                "pravidlo": rules, "buduci": fut},
        "cas_s": round(time.time() - t0),
    }


if __name__ == "__main__":
    main()
