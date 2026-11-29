#%% Dáta
# K. French Data Library: 10 odvetví a faktory (CRSP, denne od 1926); R. Shiller; FRED; IB01 (Yahoo). Súbory sú v priečinku raw/.
import io
import json
import zipfile

import numpy as np
import pandas as pd
import torch
from torch import nn

RAW = "raw/"


def tabulka(subor, hlavicka):
    z = zipfile.ZipFile(RAW + subor)
    t = z.read(z.namelist()[0]).decode("latin1").splitlines()
    i = next(k for k, x in enumerate(t) if x.startswith(hlavicka))
    j = next(k for k in range(i + 1, len(t)) if not t[k][:8].strip().isdigit())
    df = pd.read_csv(io.StringIO("\n".join(t[i:j])), index_col=0)
    df.index = pd.to_datetime(df.index.astype(str).str.strip(), format="%Y%m%d")
    df.columns = df.columns.str.strip()
    return df / 100


def nacitaj():
    """denné celkové výnosy: 10 odvetví, trh, pokladničné poukážky a IB01 (pred 2019 poukážky mínus TER 0,07 %)"""
    d = tabulka("ff_ind10_daily.zip", ",NoDur").join(tabulka("ff_factors_daily.zip", ",Mkt-RF")[["Mkt-RF", "RF"]], how="inner")
    d["Mkt"] = d.pop("Mkt-RF") + d["RF"]
    s = pd.Series(json.load(open(RAW + "ib01.json")))
    s.index = pd.to_datetime(s.index)
    p = s.reindex(s.index.union(d.index)).ffill().reindex(d.index)
    d["IB01"] = p.pct_change(fill_method=None).fillna(d["RF"] - 0.0007 / 252)
    return d


def fred(n):
    s = pd.read_csv(RAW + f"fred_{n}.csv", index_col=0, parse_dates=True).iloc[:, 0]
    return s.set_axis(s.index.to_period("M"))


def makro(dni):
    """hodnoty známe v danom mesiaci: percentil P/E v 20 rokoch, rast EPS, krivka 10 r. − 3 mes., sadzba"""
    t = pd.read_csv(RAW + "shiller.csv", header=None, names=["d", "P", "D", "E", "L"], skiprows=8, dtype=str)
    t = t[t["d"].fillna("").str.match(r"^\d{4}\.\d+$")]
    mes = t["d"].str.split(".").str[1].replace({"1": "10"})
    t.index = pd.PeriodIndex(t["d"].str.split(".").str[0] + "-" + mes, freq="M")
    t = t[["P", "E", "L"]].apply(pd.to_numeric, errors="coerce")
    e = pd.Series({k: t["E"].get(k - 3 - (k - 3).month % 3, np.nan) for k in t.index})     # zisk štvrťroka starého aspoň 3 mesiace
    pe = (t["P"].shift(1) / e).where(e > 0)                                                # cena predošlého mesiaca
    pct = pe.rolling(240, min_periods=1).apply(lambda h: (h[np.isfinite(h)] < h[-1]).mean(), raw=True)
    rast_eps = e / e.shift(12) - 1
    dlha, g = t["L"].copy(), fred("GS10")
    spol = g.index.intersection(dlha.index)
    dlha.loc[spol] = g.loc[spol]
    c = pd.DataFrame({"d": dlha, "k": fred("TB3MS")}).dropna()
    out = {}
    for m in dni.to_period("M").unique():
        p, r = pct.get(m, np.nan), rast_eps.get(m, np.nan)
        s = c.loc[m - 1] if m - 1 in c.index else None
        out[m] = [p if np.isfinite(p) else 0.5, np.clip(r, -1, 1) if np.isfinite(r) else 0.0,
                  (s["d"] - s["k"]) / 2 if s is not None else 0.0, s["k"] / 5 if s is not None else 0.0]
    return np.array([out[m] for m in dni.to_period("M")], dtype=np.float32)
#%% Vstupy
H, KROK = 21, 5                                             # držanie 21 dní, vzorky po 5 dňoch


def priprav(d):
    R = d.iloc[:, :10]
    v60, P = R.ewm(span=60, min_periods=60).std(), (1 + R).cumprod()
    f = [(P / P.shift(k) - 1) / (v60 * np.sqrt(k)) for k in (1, 21, 63, 126, 252)]         # výnosy delené volatilitou (Lim a kol.)
    for s, l in ((8, 24), (16, 48), (32, 96)):                                             # MACD
        a, b = (P.ewm(halflife=np.log(0.5) / np.log(1 - 1 / n)).mean() for n in (s, l))
        q = (a - b) / P.rolling(63).std()
        f.append(q / q.rolling(252).std())
    F = np.clip(np.nan_to_num(np.stack([x.to_numpy() for x in f], -1)), -5, 5).astype(np.float32)
    g = np.c_[np.log1p(R.to_numpy()), np.log1p(d["IB01"].to_numpy())]
    c = np.r_[np.zeros((1, 11)), np.cumsum(g, 0)]
    Y, i = np.full((len(d), 11), np.nan, dtype=np.float32), np.arange(len(d) - H - 1)
    Y[i] = np.expm1(c[i + 2 + H] - c[i + 2])                                               # nákup na konci dňa t+1, držanie 21 dní
    return {"F": F, "Y": Y, "M": makro(d.index)}


def vstup_vynosy(d, D, dni):
    """52 blokov po 5 dní: výnos a volatilita odvetvia, výnos a volatilita trhu"""
    k = np.asarray(dni)[:, None] - np.arange(260)[::-1][None]
    a = d.iloc[:, :10].to_numpy()[k].reshape(len(dni), 52, 5, 10)
    b = d["Mkt"].to_numpy()[k].reshape(len(dni), 52, 5)
    br, bv = np.repeat(b.sum(2)[..., None], 10, 2), np.repeat(b.std(2)[..., None], 10, 2)
    return np.stack([a.sum(2), a.std(2), br, bv], 2).transpose(0, 3, 2, 1).astype(np.float32)


def vstup_clanky(d, D, dni):
    """21 krokov po 5 dní: 8 vstupov z článkov + P/E, EPS, krivka, sadzba"""
    k = np.asarray(dni)[:, None] - 5 * np.arange(21)[::-1][None]
    m = np.repeat(D["M"][k].transpose(0, 2, 1)[:, None], 10, 1)
    return np.concatenate([D["F"][k].transpose(0, 2, 3, 1), m], 2).astype(np.float32)


def normuj(x):
    m, s = x.mean((0, 1, 3))[:, None], x.std((0, 1, 3))[:, None] + 1e-6                    # len z učiacich dát
    return lambda z: torch.tensor(np.clip((z - m) / s, -5, 5))
#%% MLP
class MLP(nn.Module):
    """viacvrstvová sieť: celé okno naraz, dve vrstvy po 16 neurónov"""

    def __init__(self, kanaly, kroky, h=16):
        super().__init__()
        self.f = nn.Sequential(nn.Flatten(), nn.Linear(kanaly * kroky, h), nn.Tanh(), nn.Linear(h, h), nn.Tanh())

    def forward(self, x):                                   # x: (vzorky, kanály, kroky)
        return self.f(x)
#%% CNN
class CNN(nn.Module):
    """konvolučná sieť: filtre hľadajú krátke tvary v čase, potom priemer cez čas"""

    def __init__(self, kanaly, kroky, h=16):
        super().__init__()
        self.f = nn.Sequential(nn.Conv1d(kanaly, h, 5), nn.ReLU(), nn.MaxPool1d(2),
                               nn.Conv1d(h, h, 3), nn.ReLU(), nn.AdaptiveAvgPool1d(1), nn.Flatten())

    def forward(self, x):
        return self.f(x)
#%% TCN
class Kauzalna(nn.Module):
    """konvolúcia, ktorá vidí len minulosť; rozostup (dilatácia) predlžuje pamäť"""

    def __init__(self, vstup, vystup, rozostup):
        super().__init__()
        self.pad, self.c = 2 * rozostup, nn.Conv1d(vstup, vystup, 3, dilation=rozostup)

    def forward(self, x):
        return torch.relu(self.c(nn.functional.pad(x, (self.pad, 0))))


class TCN(nn.Module):
    """časová konvolučná sieť: rozostupy 1, 2, 4, 8, výstup z posledného kroku"""

    def __init__(self, kanaly, kroky, h=16):
        super().__init__()
        self.f = nn.Sequential(*[Kauzalna(kanaly if i == 0 else h, h, 2 ** i) for i in range(4)])

    def forward(self, x):
        return self.f(x)[:, :, -1]
#%% LSTM
class LSTM(nn.Module):
    """rekurentná sieť s pamäťovou bunkou, stav po poslednom kroku"""

    def __init__(self, kanaly, kroky, h=16):
        super().__init__()
        self.f = nn.LSTM(kanaly, h, batch_first=True)

    def forward(self, x):
        return self.f(x.transpose(1, 2))[0][:, -1]
#%% GRU
class GRU(nn.Module):
    """jednoduchšia rekurentná sieť (dve brány), stav po poslednom kroku"""

    def __init__(self, kanaly, kroky, h=16):
        super().__init__()
        self.f = nn.GRU(kanaly, h, batch_first=True)

    def forward(self, x):
        return self.f(x.transpose(1, 2))[0][:, -1]
#%% Transformer
class Transformer(nn.Module):
    """pozornosť (2 hlavy) medzi krokmi okna, naučené pozície, priemer cez čas"""

    def __init__(self, kanaly, kroky, h=16):
        super().__init__()
        self.inp, self.pos = nn.Linear(kanaly, h), nn.Parameter(0.02 * torch.randn(1, kroky, h))
        self.f = nn.TransformerEncoderLayer(h, 2, 2 * h, dropout=0.0, batch_first=True, norm_first=True)
        self.norm = nn.LayerNorm(h)

    def forward(self, x):
        return self.norm(self.f(self.inp(x.transpose(1, 2)) + self.pos)).mean(1)
#%% Učenie
NAKLAD = 0.001


class Siet(nn.Module):
    """kodér spoločný pre všetky odvetvia -> skóre 10 odvetví a IB01 -> softmax = váhy portfólia"""

    def __init__(self, Koder, kanaly, kroky, h=16):
        super().__init__()
        self.e, self.s, self.b = Koder(kanaly, kroky, h), nn.Linear(h, 1), nn.Linear(h, 1)

    def forward(self, x):
        n, k = x.shape[:2]
        z = self.e(x.flatten(0, 1)).view(n, k, -1)
        return torch.softmax(torch.cat([self.s(z).squeeze(-1), self.b(z.mean(1))], 1), 1)


def rast(w, y):
    """cieľ: ročný log-výnos portfólia − náklady na zmenu váh za 20 dní"""
    return (torch.log1p((w * y).sum(1)).mean() - NAKLAD * (w[4:] - w[:-4]).abs().sum(1).mean()) * 252 / H


def dni(d, od, do):
    a, b = d.index.searchsorted(pd.Timestamp(od)), d.index.searchsorted(pd.Timestamp(do), side="right") - 1
    return np.arange(max(a, 560), b - H, KROK)


def nauc(d, Koder, vstup, rok, seed, epochy, validuj=False):
    """učenie na rokoch 1936 až `rok`; validácia (výber počtu epoch) na ďalších 10 rokoch"""
    torch.manual_seed(1000 + seed)
    d = d.loc[:f"{rok + 10 if validuj else rok}-12-31"]                                    # nič neskoršie sa nepoužije
    D, uc = priprav(d), dni(d, "1936-01-01", f"{rok}-12-31")
    X0 = vstup(d, D, uc)
    norma = normuj(X0)
    X, Y = norma(X0), torch.tensor(D["Y"][uc])
    if validuj:
        va = dni(d, f"{rok + 1}-01-01", f"{rok + 10}-12-31")
        Xv, Yv = norma(vstup(d, D, va)), torch.tensor(D["Y"][va])
    siet = Siet(Koder, X.shape[2], X.shape[3])
    opt, g, krivka = torch.optim.Adam(siet.parameters(), lr=0.005), np.random.default_rng(seed), []
    for _ in range(epochy):
        siet.train()
        for a in g.permutation(np.arange(g.integers(0, 260), len(X) - 260, 260)):          # bloky asi 5 rokov v časovom poradí
            strata = -rast(siet(X[a:a + 260]), Y[a:a + 260])
            opt.zero_grad()
            strata.backward()
            nn.utils.clip_grad_norm_(siet.parameters(), 1.0)
            opt.step()
        siet.eval()
        if validuj:
            with torch.no_grad():
                krivka.append(rast(siet(Xv), Yv).item())
    siet.eval()
    return siet, norma, krivka


def vyber_epochy(d, Koder, vstup):
    """priemer validácie 1960–69, 70–79, 80–89 a 90–99, vyhladený cez susedné epochy"""
    v = np.mean([nauc(d, Koder, vstup, r, s, 25, True)[2] for r in (1959, 1969, 1979, 1989) for s in range(2)], 0)
    return int(np.convolve(np.r_[v[0], v, v[-1]], np.ones(3) / 3, "valid").argmax()) + 1
#%% Test 2000+
# počty epoch vybrané funkciou vyber_epochy (len dáta pred rokom 2000)
EPOCHY = {("MLP", "výnosy"): 17, ("CNN", "výnosy"): 17, ("TCN", "výnosy"): 11, ("LSTM", "výnosy"): 24, ("GRU", "výnosy"): 25,
          ("Transformer", "výnosy"): 9, ("MLP", "články"): 6, ("CNN", "články"): 9, ("TCN", "články"): 7, ("LSTM", "články"): 18,
          ("GRU", "články"): 18, ("Transformer", "články"): 4}
SIETE = {"MLP": MLP, "CNN": CNN, "TCN": TCN, "LSTM": LSTM, "GRU": GRU, "Transformer": Transformer}
VSTUPY = {"výnosy": vstup_vynosy, "články": vstup_clanky}


def simuluj(d, W, i0, i1):
    """denný vývoj; obchod posledný deň mesiaca, náklad 0,1 % z obratu"""
    R = np.c_[d.iloc[:, :10].to_numpy(), d["IB01"].to_numpy()]
    v = 1 - NAKLAD
    h, hodnoty, obrat = v * W[i0], [v], 0.0
    for i in range(i0 + 1, i1 + 1):
        h = h * (1 + R[i])
        v = h.sum()
        if i in W and i < i1:
            o = np.abs(W[i] - h / v).sum()
            v, obrat = v * (1 - NAKLAD * o), obrat + o
            h = v * W[i]
        hodnoty.append(v)
    return np.array(hodnoty), obrat


def otestuj(d, meno, vstup, seedov=5):
    """zmrazené siete z roku 1999: priemer váh 5 seedov, test od roku 2000"""
    m = d.index.to_period("M")
    konce = [i for i in range(len(d) - 1) if m[i] != m[i + 1] and d.index[i] >= pd.Timestamp("1999-12-31")]
    D, w = priprav(d), []
    for s in range(seedov):
        siet, norma, _ = nauc(d, SIETE[meno], VSTUPY[vstup], 1999, s, EPOCHY[(meno, vstup)])
        with torch.no_grad():
            w.append(siet(norma(VSTUPY[vstup](d, D, np.array(konce) - 1))).numpy())         # váhy z dát do predošlého dňa
    W = dict(zip(konce, np.mean(w, 0)))
    v, obrat = simuluj(d, W, konce[0], len(d) - 1)
    r, rf = v[1:] / v[:-1] - 1, d["RF"].to_numpy()[konce[0] + 1:]
    return {"koniec zo 100": 100 * v[-1] / v[0], "volatilita": r.std(ddof=1) * 252 ** 0.5, "prepad": (v / np.maximum.accumulate(v) - 1).min(),
            "Sharpe": (r - rf).mean() / (r - rf).std(ddof=1) * 252 ** 0.5, "obrat za rok": obrat / (len(r) / 252)}


if __name__ == "__main__":
    torch.set_num_threads(1)
    print(otestuj(nacitaj(), "TCN", "články"))              # ďalšie: otestuj(d, "LSTM", "výnosy") atď.
