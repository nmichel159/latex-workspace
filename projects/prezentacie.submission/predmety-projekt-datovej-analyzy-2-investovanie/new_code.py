"""Code of the slides that had none, and common data functions used by several drawers (read by code_tabs.py)."""
MK = "Optimalizácia: Markowitz"
PREFER = {(None, "S"): MK, (None, "mu"): MK, (None, "markowitz"): MK,
          ("Portfólio podľa cieľa, horizontu a tolerancie straty", "max_sharpe"): "Maximálny Sharpeov pomer ako QP",
          ("Backtest: test portfólia v čase", "max_sharpe"): "Maximálny Sharpeov pomer ako QP",
          (None, "max_sharpe"): "Portfóliá bez odhadu μ", (None, "R"): "Porovnanie metód na 18 akciách",
          (None, "backtest"): "Pravidlá z grafu", (None, "ceny"): "S&P 500: porovnanie všetkých metodík",
          (None, "load"): "Spoločné dáta", (None, "RAW"): "Spoločné dáta", (None, "curve"): "Spoločné dáta", (None, "signals"): "Spoločné dáta"}
for _t in ("Korelácia a riziko portfólia", "Optimalizácia: Markowitz", "Backtest: test portfólia v čase", "Minimálny rozptyl: Lagrangeove multiplikátory",
           "Averzia k riziku", "LP: priemerná absolútna odchýlka (MAD)", "LP: CVaR (podmienená hodnota v riziku)", "Dualita: koľko stojí ďalší výnos",
           "Celé čísla: najviac K akcií", "Scenáre „čo ak“", "Portfólio podľa cieľa, horizontu a tolerancie straty", "Maximálny Sharpeov pomer ako QP",
           "Optimálne váhy stoja na odhadoch", "Miery rizika: prepad, VaR, CVaR", "Ťažké chvosty"):
    PREFER[(_t, "R")] = "Výnos a volatilita"
PREFER[("S&P 500: rebalansovanie neurónovou sieťou", "ceny")] = "S&P 500: porovnanie všetkých metodík"

HIDDEN = {"Spoločné dáta": '''import io
import json
import zipfile

import numpy as np
import pandas as pd

RAW = "raw"                                                 # stiahnuté súbory: K. French, R. Shiller, FRED


def tabulka(subor, hlavicka):
    z = zipfile.ZipFile(f"{RAW}/{subor}")
    t = z.read(z.namelist()[0]).decode("latin1").splitlines()
    i = next(k for k, x in enumerate(t) if x.startswith(hlavicka))
    j = next(k for k in range(i + 1, len(t)) if not t[k][:8].strip().isdigit())
    df = pd.read_csv(io.StringIO("\\n".join(t[i:j])), index_col=0)
    df.index = pd.to_datetime(df.index.astype(str).str.strip(), format="%Y%m%d")
    df.columns = df.columns.str.strip()
    return df / 100


def load():
    """denne: trh a IB01: od 2000 predpoklad 4,3 % ročne, pred 2000 (len učenie) pokladničné poukážky mínus TER 0,07 %"""
    d = tabulka("ff_factors_daily.zip", ",Mkt-RF")[["Mkt-RF", "RF"]]
    d["Mkt"] = d.pop("Mkt-RF") + d["RF"]
    pevny = 1.043 ** (pd.Series(d.index).diff().dt.days.fillna(0).to_numpy() / 365) - 1
    d["CASH"] = (d["RF"] - 0.0007 / 252).where(d.index < "2000-01-01", pevny)
    return d


def shiller():
    """mesačne: cena a zisk indexu S&P a dlhá sadzba (R. Shiller)"""
    t = pd.read_csv(f"{RAW}/shiller.csv", header=None, names=["d", "P", "D", "E", "L"], skiprows=8, dtype=str)
    t = t[t["d"].fillna("").str.match(r"^\\d{4}\\.\\d+$")]
    t.index = pd.PeriodIndex(t["d"].str.split(".").str[0] + "-" + t["d"].str.split(".").str[1].replace({"1": "10"}), freq="M")
    return t[["P", "E", "L"]].apply(pd.to_numeric, errors="coerce")


def fred_rada(n):
    s = pd.read_csv(f"{RAW}/fred_{n}.csv", index_col=0, parse_dates=True).iloc[:, 0]
    return s.set_axis(s.index.to_period("M"))


def curve():
    """10-ročná a 3-mesačná sadzba (dlhá: Shiller, od 1953 FRED GS10; krátka: FRED TB3MS od 1934)"""
    dlha, g = shiller()["L"].copy(), fred_rada("GS10")
    spolu = g.index.intersection(dlha.index)
    dlha.loc[spolu] = g.loc[spolu]
    return pd.DataFrame({"long": dlha, "bill": fred_rada("TB3MS")}).dropna()


def signals():
    """percentil P/E v posledných 20 rokoch a rast EPS, hodnoty známe v danom mesiaci"""
    t = shiller()
    e = pd.Series({k: t["E"].get(k - 3 - (k - 3).month % 3, np.nan) for k in t.index})
    r = (t["P"].shift(1) / e).where(e > 0)
    pct = r.rolling(240, min_periods=1).apply(lambda h: (h[np.isfinite(h)] < h[-1]).mean(), raw=True)
    return pd.DataFrame({"pe": r, "pct": pct, "growth": e / e.shift(12) - 1}), curve()
'''}

NEW = {
"Do čoho sa dá investovať": ("Kód: reálny výnos", "Z nominálneho výnosu a inflácie spočíta reálny výnos a hodnotu po rokoch (zvolené čísla).", '''
def realny(nominalny, inflacia):
    """reálny výnos: o koľko vzrastie kúpna sila"""
    return (1 + nominalny) / (1 + inflacia) - 1


inflacia, roky = 0.025, 20
for trieda, vynos in {"hotovosť": 0.0, "vklad": 0.02, "dlhopisy": 0.035, "akcie": 0.08}.items():   # zvolené na ukážku
    r = realny(vynos, inflacia)
    print(f"{trieda:9s} nominálne {vynos:5.1%}  reálne {r:6.2%}  kúpna sila 100 € po {roky} rokoch: {100 * (1 + r) ** roky:6.1f} €")
'''),
"Akcia = podiel na firme": ("Kód: podiel a výnos", "Trhová kapitalizácia, podiel akcionára a výnos z ceny a dividendy.", '''
pocet_akcii, cena = 10_000_000, 25.0
moje_akcie = 100_000
kapitalizacia = pocet_akcii * cena
podiel = moje_akcie / pocet_akcii
print(f"kapitalizácia {kapitalizacia / 1e6:.0f} mil. €, podiel {podiel:.1%}")


def vynos(p0, p1, dividenda):
    """výnos za obdobie: zmena ceny a dividenda (cena neupravená o dividendy)"""
    return (p1 - p0 + dividenda) / p0


print(f"výnos {vynos(25.0, 27.0, 0.5):.1%}")                # (27 − 25 + 0,5) / 25
zisk_firmy = 30e6
print(f"na podiel pripadá zisk {podiel * zisk_firmy / 1e3:.0f} tis. €")
'''),
"Príbeh firmy: prví investori": ("Kód: hodnota firmy v kole", "Hodnota firmy pred investíciou a po nej, nové akcie a podiel investora.", '''
def kolo(akcie, pre_money, investicia):
    """pre-money: hodnota pred vkladom; nové akcie sa predajú za tú istú cenu"""
    cena = pre_money / akcie
    nove = investicia / cena
    return cena, nove, nove / (akcie + nove), pre_money + investicia


cena, nove, podiel, post = kolo(akcie=1_000_000, pre_money=400_000, investicia=100_000)
print(f"cena akcie {cena:.2f} €, nové akcie {nove:,.0f}, podiel investora {podiel:.0%}, post-money {post:,.0f} €")
print(f"zakladatelia: {1 - podiel:.0%} firmy v hodnote {(1 - podiel) * post:,.0f} €")
'''),
"Príbeh firmy: IPO": ("Kód: komu idú peniaze", "Rozdelí výnos z IPO na peniaze pre firmu a pre predávajúcich akcionárov.", '''
def ipo(cena, nove, existujuce, akcie_pred, provizia=0.06):
    """provízia upisovateľa z predanej sumy (zvolená)"""
    firma = nove * cena * (1 - provizia)
    predavajuci = existujuce * cena * (1 - provizia)
    akcie_po = akcie_pred + nove
    return {"firma dostane (mil. €)": firma / 1e6, "predávajúci dostanú (mil. €)": predavajuci / 1e6,
            "kapitalizácia po IPO (mil. €)": akcie_po * cena / 1e6, "riedenie starých akcií": nove / akcie_po}


for meno, (n, e) in {"len nové akcie": (5e6, 0), "len existujúce": (0, 5e6), "zmiešané": (3e6, 2e6)}.items():
    print(meno, {k: round(v, 3) for k, v in ipo(20, n, e, 20e6).items()})
'''),
"Príbeh firmy: burza": ("Kód: kniha pokynov", "Trhový nákup prejde knihou pokynov; priemerná cena a spread.", '''
predaj = [(100.05, 200), (100.10, 300), (100.20, 500)]      # ask: cena, počet akcií (ilustračné)
nakup = [(99.95, 250), (99.90, 400)]                        # bid


def trhovy_nakup(kniha, pocet):
    """berie najlacnejšie ponuky, kým nekúpi celý počet"""
    zaplatene, ostava = 0.0, pocet
    for cena, mnozstvo in kniha:
        n = min(ostava, mnozstvo)
        zaplatene, ostava = zaplatene + n * cena, ostava - n
        if ostava == 0:
            break
    return zaplatene / (pocet - ostava), ostava


ask, bid = predaj[0][0], nakup[0][0]
print(f"spread {ask - bid:.2f} €, t. j. {(ask - bid) / ((ask + bid) / 2):.2%} ceny")
for pocet in (100, 400, 900):
    cena, ostava = trhovy_nakup(predaj, pocet)
    print(f"nákup {pocet} akcií: priemerná cena {cena:.3f} €, firma z obchodu dostane 0 €")


def limitny_nakup(kniha, pocet, limit):
    return trhovy_nakup([x for x in kniha if x[0] <= limit], pocet)


print("limit 100,10 €:", limitny_nakup(predaj, 900, 100.10))    # zvyšok čaká v knihe
'''),
"Prečo cena akcie kolíše": ("Kód: prekvapenie a sadzba", "Cena ako súčasná hodnota ziskov: vplyv prekvapenia v zisku a zmeny diskontnej sadzby.", '''
def cena(zisk, rast, sadzba):
    """Gordonov vzorec: súčasná hodnota ziskov rastúcich navždy (zjednodušenie: celý zisk sa vypláca)"""
    return zisk * (1 + rast) / (sadzba - rast)


p0 = cena(5.0, 0.03, 0.08)
print(f"očakávaný zisk 5,00: cena {p0:.1f}")
for meno, args in {"zisk 5,50 (o 10 % lepší)": (5.5, 0.03, 0.08), "rekord 5,20, ale rast len 2 %": (5.2, 0.02, 0.08),
                   "sadzba 9 % namiesto 8 %": (5.0, 0.03, 0.09)}.items():
    p = cena(*args)
    print(f"{meno}: cena {p:.1f} ({p / p0 - 1:+.0%})")
'''),
"Metódy analýzy: na akú otázku odpovedajú": ("Kód: jeden pohľad na akciu", "Tri pohľady na tú istú akciu: ocenenie, štatistika a trend (vymyslené výkazy, syntetická cena).", '''
import numpy as np

eps, pe_odvetvia = 4.2, 18.0
rng = np.random.default_rng(11)
ceny_akcie = 70 * np.exp(np.cumsum(rng.normal(0.0004, 0.015, 500)))
p = ceny_akcie[-1]
vynosy = np.diff(np.log(ceny_akcie))
print(f"ocenenie:   P/E {p / eps:.1f} oproti {pe_odvetvia:.1f} v odvetví, hodnota podľa násobku {pe_odvetvia * eps:.1f}")
print(f"štatistika: volatilita {vynosy.std() * 252**0.5:.1%} p. a., najhorší deň {vynosy.min():.1%}")
print(f"trend:      cena {'nad' if p > ceny_akcie[-200:].mean() else 'pod'} 200-dňovým priemerom")
'''),
"Fundamentálna analýza: výkazy, kvalita a dlh": ("Kód: ukazovatele z výkazov", "Rast, marža, voľný peňažný tok, zadlženie a úrokové krytie z troch výkazov vymyslenej firmy.", '''
vysledovka = {"tržby": 1200.0, "tržby vlani": 1100.0, "EBIT": 180.0, "úroky": 30.0, "čistý zisk": 120.0}     # mil. €
suvaha = {"aktíva": 1500.0, "vlastný kapitál": 700.0, "dlh": 500.0, "obežné aktíva": 420.0, "krátkodobé záväzky": 280.0}
cash_flow = {"prevádzkový": 190.0, "CapEx": 80.0}

ukazovatele = {
    "rast tržieb": vysledovka["tržby"] / vysledovka["tržby vlani"] - 1,
    "čistá marža": vysledovka["čistý zisk"] / vysledovka["tržby"],
    "ROE": vysledovka["čistý zisk"] / suvaha["vlastný kapitál"],
    "ROA": vysledovka["čistý zisk"] / suvaha["aktíva"],
    "D/E": suvaha["dlh"] / suvaha["vlastný kapitál"],
    "úrokové krytie": vysledovka["EBIT"] / vysledovka["úroky"],
    "bežná likvidita": suvaha["obežné aktíva"] / suvaha["krátkodobé záväzky"],
    "FCF (mil. €)": cash_flow["prevádzkový"] - cash_flow["CapEx"],
    "FCF / čistý zisk": (cash_flow["prevádzkový"] - cash_flow["CapEx"]) / vysledovka["čistý zisk"],
}
for k, v in ukazovatele.items():
    print(f"{k:18s} {v:8.3f}")
'''),
"Oceňovanie: tri prístupy k hodnote akcie": ("Kód: tri ocenenia", "Hodnota tej istej vymyslenej firmy z násobku, z DCF a z dividendového modelu.", '''
import numpy as np


def nasobok(eps, pe_skupiny):
    return np.median(pe_skupiny) * eps


def dcf(fcf, rast, roky, g, wacc, cisty_dlh, akcie):
    toky = fcf * (1 + rast) ** np.arange(1, roky + 1)
    pv = (toky / (1 + wacc) ** np.arange(1, roky + 1)).sum()
    tv = toky[-1] * (1 + g) / (wacc - g) / (1 + wacc) ** roky
    return (pv + tv - cisty_dlh) / akcie


def gordon(dividenda, g, r):
    return dividenda * (1 + g) / (r - g)


print(f"násobky: {nasobok(2.0, [14, 16, 17, 19, 25]):.1f} €")
print(f"DCF:     {dcf(100, 0.06, 5, 0.02, 0.09, 300, 60):.1f} €")
print(f"Gordon:  {gordon(1.0, 0.02, 0.08):.1f} €")
'''),
"DCF: hodnota z budúcich peňažných tokov": ("Kód: DCF po krokoch", "Päť krokov zo snímky: toky, diskont, terminálna hodnota, hodnota podniku a akcie.", '''
import numpy as np

fcf0, rast, wacc, g, T = 100.0, 0.08, 0.09, 0.02, 5         # mil. €, vymyslené
cisty_dlh, akcie = 300.0, 100.0

t = np.arange(1, T + 1)
fcf = fcf0 * (1 + rast) ** t                                # 1. voľné peňažné toky
diskont = 1 / (1 + wacc) ** t                               # 2. diskontné faktory pri WACC
tv = fcf[-1] * (1 + g) / (wacc - g)                         # 3. terminálna hodnota v roku T
ev = (fcf * diskont).sum() + tv * diskont[-1]               # 4. hodnota podniku
hodnota = (ev - cisty_dlh) / akcie                          # 5. hodnota akcie
for i in range(T):
    print(f"rok {t[i]}: FCF {fcf[i]:6.1f}, súčasná hodnota {fcf[i] * diskont[i]:6.1f}")
print(f"TV {tv:.0f}, dnes {tv * diskont[-1]:.0f} ({tv * diskont[-1] / ev:.0%} EV), EV {ev:.0f}, akcia {hodnota:.2f} €")
'''),
"Technické pravidlá: trend, kĺzavé priemery, momentum": ("Kód: pravidlo a signál", "Tri typy pravidiel na jednej akcii; signál dňa t platí až v dni t+1.", '''
# používa PRAVIDLA a stiahni
import pandas as pd

c = stiahni("AAPL")["close"]
signal = pd.DataFrame({m: PRAVIDLA[m](c) for m in ("SMA 50/200", "Momentum 12–1", "RSI 14: návrat")})
pozicia = signal.shift(1).fillna(0)                         # platí až nasledujúci deň
vynos = c.pct_change().fillna(0)
for m in pozicia:
    print(f"{m:16s} v akcii {pozicia[m].mean():.0%} dní, zmien pozície {int(pozicia[m].diff().abs().sum())}, dnes {'držať' if signal[m].iloc[-1] else 'IB01'}")
'''),
"Kedy pravidlá fungovali a prečo": ("Kód: kde pravidlo vyhralo", "Pre každé pravidlo a obdobie vypíše akcie, kde malo vyšší výnos než kúp a drž.", '''
# používa PRAVIDLA, backtest a vykon
TICKERY = ["AAPL", "MSFT", "AMZN", "GOOGL", "JPM", "XOM", "JNJ", "PG", "KO", "WMT", "INTC", "CSCO", "PFE", "IBM", "DIS", "MCD", "CAT", "HD"]
data = {t: stiahni(t)["close"] for t in TICKERY}
for od, do in [("2007", "2012"), ("2013", "2019"), ("2020", "2026")]:
    print(od, "–", do)
    for meno, pravidlo in PRAVIDLA.items():
        vyhra = []
        for t, c in data.items():
            rs, r = backtest(c, pravidlo(c), od, do)
            if vykon(rs)["výnos p.a."] > vykon(r)["výnos p.a."]:
                vyhra.append(t)
        print(f"  {meno:24s} {len(vyhra):2d} z 18: {', '.join(vyhra)}")
'''),
"Strojové učenie: čo z toho plynie": ("Kód: presnosť oproti tipu", "Presnosť, tip „vždy rast“ a interval spoľahlivosti rozdielu od 50 % pri závislých pozorovaniach.", '''
from math import sqrt

n, presnost, vzdy_rast = 17_676, 0.513, 0.548               # test 2019–2026, hodnoty zo snímky
n_ef = n / 5                                                # 5-dňové okná sa prekrývajú: nezávislých je asi pätina
se = sqrt(presnost * (1 - presnost) / n_ef)
print(f"presnosť {presnost:.1%} ± {1.96 * se:.1%} (95 % interval pri {n_ef:.0f} nezávislých oknách)")
print(f"tip „vždy rast“ {vzdy_rast:.1%}: sieť je horšia o {100 * (vzdy_rast - presnost):.1f} p. b.")
'''),
"Cieľ, horizont a schopnosť zniesť stratu": ("Kód: strata a horizont", "Koľko treba zarobiť po prepade a aká je pravdepodobnosť straty po H rokoch (normálny model log-výnosov).", '''
import numpy as np
from scipy.stats import norm

for prepad in (0.1, 0.2, 0.3, 0.5):
    print(f"po prepade {prepad:.0%} treba na dohnanie +{1 / (1 - prepad) - 1:.0%}")

mu, sigma = 0.07, 0.16                                      # zvolené: ročný očakávaný log-výnos a volatilita
for H in (1, 5, 10, 20):
    p_strata = norm.cdf(0, mu * H, sigma * np.sqrt(H))
    p5 = np.exp(norm.ppf(0.05, mu * H, sigma * np.sqrt(H)))
    print(f"H = {H:2d} r.: P(strata) {p_strata:.0%}, 5. percentil hodnoty 100 €: {100 * p5:.0f} €")
'''),
"Súbor 18 akcií a ich zhluky": ("Kód: zhluky a korelácie", "Korelácie 18 akcií, strom zhlukov (single linkage) a poradie listov; priemerná korelácia vnútri a mimo technologických firiem.", '''
# používa R (denné výnosy 18 akcií) a hrp
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.spatial.distance import squareform

for od, do in [("2007", "2012"), ("2020", "2026")]:
    X = R.loc[od:do]
    C = X.corr()
    d = np.sqrt(np.clip(0.5 * (1 - C.to_numpy()), 0, None))                 # korelačná vzdialenosť
    E = np.sqrt(((d[:, None, :] - d[None, :, :]) ** 2).sum(-1))             # vzdialenosť stĺpcov
    strom = linkage(squareform(E, checks=False), "single")
    print(od, "–", do, "poradie:", " ".join(C.columns[leaves_list(strom)]))
    tech = ["AAPL", "MSFT", "GOOGL", "AMZN"]
    ost = [t for t in C if t not in tech]
    vnutri = C.loc[tech, tech].to_numpy()[np.triu_indices(4, 1)].mean()
    print(f"  korelácia technologických firiem medzi sebou {vnutri:.2f}, s ostatnými {C.loc[tech, ost].to_numpy().mean():.2f}")
w = pd.Series(hrp(np.cov(R.loc["2020":"2026"].to_numpy(), rowvar=False) * 252), index=R.columns)
print("najväčšie váhy HRP:", w.nlargest(4).round(2).to_dict())
'''),
"Benchmark a základná stratégia": ("Kód: benchmark 1/N", "Portfólio 1/N na 18 akciách s mesačným vyrovnaním oproti kúp a drž.", '''
# používa R (denné výnosy 18 akcií)
import numpy as np

X = R.loc["2009":].to_numpy()
n, naklad = X.shape[1], 0.001


def portfolio(X, krok):
    """krok: po koľkých dňoch sa vracia na 1/N (None = kúp a drž)"""
    h, v = np.full(n, 1 / n), []
    for t, r in enumerate(X):
        if krok and t and t % krok == 0:
            s = h.sum()
            h = np.full(n, s / n) * (1 - naklad * np.abs(h / s - 1 / n).sum())
        h = h * (1 + r)
        v.append(h.sum())
    return np.array(v)


for meno, krok in {"1/N mesačne": 21, "kúp a drž": None}.items():
    v = portfolio(X, krok)
    r = v[1:] / v[:-1] - 1
    print(f"{meno}: výnos {v[-1] ** (252 / len(v)) - 1:.1%} p. a., volatilita {r.std() * 252**0.5:.1%}, prepad {(v / np.maximum.accumulate(v) - 1).min():.1%}")
'''),
"Akciový index a ETF: od trhu k fondu": ("Kód: vplyv TER", "Hodnota fondu po rokoch pri rôznych priebežných nákladoch (TER) a rozdiel oproti indexu.", '''
def po_rokoch(vklad, vynos, ter, roky):
    return vklad * ((1 + vynos) * (1 - ter)) ** roky


vklad, vynos, roky = 10_000, 0.07, 30                       # zvolené na ukážku
bez = po_rokoch(vklad, vynos, 0.0, roky)
for ter in (0.0, 0.0007, 0.002, 0.005, 0.015):
    v = po_rokoch(vklad, vynos, ter, roky)
    print(f"TER {ter:.2%}: {v:9,.0f} €, chýba {1 - v / bez:.1%}")
'''),
"S&P 500, STOXX Europe 600 a SCHD": ("Kód: strop váhy", "Kapitalizačné váhy so stropom na firmu (STOXX: 20 %); prebytok sa rozdelí ostatným.", '''
import numpy as np


def vahy_so_stropom(kap, strop):
    """opakovane oreže váhy nad strop a prebytok rozdelí pomerne ostatným"""
    w = np.asarray(kap, float) / np.sum(kap)
    while (w > strop + 1e-12).any():
        nad = w >= strop - 1e-12
        w[nad] = strop
        w[~nad] *= (1 - nad.sum() * strop) / w[~nad].sum()
    return w


kap = [900, 300, 200, 120, 100, 80, 60, 40, 30, 20]         # voľne obchodovateľná hodnota (vymyslená)
print("bez stropu", (np.array(kap) / sum(kap)).round(3))
w = vahy_so_stropom(kap, 0.20)
print("strop 20 %", w.round(3), "súčet", w.sum().round(6))
'''),
"Kapitalizačné váženie: prečo víťazi vážia viac": ("Kód: váha víťaza rastie", "Kapitalizačné váhy sa menia s cenou bez obchodovania; rovnaké váhy treba vyrovnávať.", '''
import numpy as np

kap = np.array([100.0, 100.0, 100.0, 100.0])                # štyri rovnaké firmy
rast = np.array([0.40, 0.05, 0.00, -0.20])                  # ročný rast ceny
for rok in range(6):
    w = kap / kap.sum()
    print(f"rok {rok}: váhy {w.round(2)}, efektívny počet firiem {1 / (w**2).sum():.2f}")
    kap = kap * (1 + rast)
w = np.full(4, 0.25) * (1 + rast)
print("rovnaké váhy po roku bez vyrovnania:", (w / w.sum()).round(3), "obrat na návrat:", np.abs(w / w.sum() - 0.25).sum().round(3))
'''),
"Čo sa deje s firmami v indexe v čase?": ("Kód: vyradenie a zaradenie", "Index 10 najväčších z 30 vymyslených firiem: ročná revízia, zmeny zloženia, zánik firiem.", '''
import numpy as np

rng = np.random.default_rng(4)
kap = np.exp(rng.normal(3.5, 0.8, 30))
index = set(np.argsort(-kap)[:10])
for rok in range(1, 9):
    kap *= np.exp(rng.normal(0.05, 0.30, 30))
    zanik = rng.random(30) < 0.02                           # 2 % firiem ročne zanikne, nahradí ich nová malá firma
    kap[zanik] = np.exp(rng.normal(2.5, 0.5, zanik.sum()))
    novy = set(np.argsort(-kap)[:10])
    print(f"rok {rok}: vyradené {sorted(int(x) for x in index - novy)}, zaradené {sorted(int(x) for x in novy - index)}, "
          f"top 3 majú {np.sort(kap[list(novy)])[-3:].sum() / kap[list(novy)].sum():.0%} indexu")
    index = novy
'''),
"Ako poctivo testovať na historických dátach": ("Kód: posuvné okno", "Generátor delenia v čase: učiace okno, medzera proti úniku budúcnosti, testovací úsek.", '''
def posuvne_okna(n, okno, test, medzera=0, rozsirujuce=False):
    """indexy učenia a testu; test je vždy neskôr než učenie"""
    zaciatok = okno
    while zaciatok + medzera + test <= n:
        a = 0 if rozsirujuce else zaciatok - okno
        yield range(a, zaciatok), range(zaciatok + medzera, zaciatok + medzera + test)
        zaciatok += test


for uc, te in posuvne_okna(n=1500, okno=756, test=126, medzera=21):
    print(f"učenie {uc.start:4d}–{uc.stop - 1:4d}, test {te.start:4d}–{te.stop - 1:4d}")
    assert uc.stop + 21 <= te.start                         # žiadny prekryv ani únik budúcnosti
'''),
"Kedy historický výsledok klame": ("Kód: mnoho pokusov", "Náhodné stratégie bez schopnosti: najlepšia z N má v minulosti vysoký Sharpe, na nových dátach nie.", '''
import numpy as np

rng = np.random.default_rng(0)
dni = 252 * 5
for N in (1, 10, 100, 576):                                 # 576 = 8 pravidiel × 18 akcií × 4 obdobia
    naj, potom = [], []
    for _ in range(200 if N < 576 else 60):
        r = rng.normal(0, 0.01, (2, N, dni))                # výnosy s nulovým priemerom: minulosť a budúcnosť
        sh = r.mean(2) / r.std(2) * 252**0.5
        k = sh[0].argmax()
        naj.append(sh[0, k])
        potom.append(sh[1, k])
    print(f"najlepšia z {N:3d}: Sharpe v minulosti {np.mean(naj):.2f}, na nových dátach {np.mean(potom):+.2f}")
'''),
"Monte Carlo: budúcnosť ako rozdelenie": ("Kód: cesty GBM", "Geometrický Brownov pohyb po mesiacoch s vkladom; percentily v čase a pravdepodobnosť straty.", '''
import numpy as np

rng = np.random.default_rng(1)
mu, sigma, V0, vklad, roky, N = 0.06, 0.16, 10_000.0, 100.0, 10, 20_000     # predpoklady
dt, V = 1 / 12, np.full(N, V0)
cesty = [V.copy()]
for _ in range(roky * 12):
    V = V * np.exp((mu - sigma**2 / 2) * dt + sigma * np.sqrt(dt) * rng.standard_normal(N)) + vklad
    cesty.append(V.copy())
cesty = np.array(cesty)
for rok in (1, 5, 10):
    p = np.percentile(cesty[rok * 12], [5, 25, 50, 75, 95])
    print(f"rok {rok:2d}: 5. {p[0]:,.0f}, 25. {p[1]:,.0f}, medián {p[2]:,.0f}, 75. {p[3]:,.0f}, 95. {p[4]:,.0f}")
vlozene = V0 + vklad * roky * 12
print(f"P(menej než vložené {vlozene:,.0f}) = {(cesty[-1] < vlozene).mean():.1%}")
'''),
"Jeden postup pre akciové portfólio": ("Kód: celý postup", "Deväť krokov na 18 akciách: cieľ, dáta, benchmark, stratégia, váhy, test mimo vzorky, náklady a vyhodnotenie.", '''
# používa R (denné výnosy 18 akcií) a METODY
import numpy as np

strop, okno, krok, naklad = 0.15, 756, 21, 0.001            # 1. cieľ a obmedzenia
X = R.to_numpy()                                            # 2. súbor akcií


def vahy(metoda, hist):
    """4.–6. stratégia, limit váhy na akciu"""
    w = metoda(hist.mean(0) * 252, np.cov(hist, rowvar=False) * 252)
    for _ in range(50):
        w = np.minimum(w, strop)
        w = w + (1 - w.sum()) * (w < strop) * w / max(w[w < strop].sum(), 1e-12)
    return w


def test(metoda):
    """7.–8. posuvné okno: učenie len na minulosti, náklady z obratu"""
    h, v, obrat = None, [], 0.0
    for t in range(okno, len(X)):
        if (t - okno) % krok == 0:
            w = vahy(metoda, X[t - okno:t])
            s = 1.0 if h is None else h.sum()
            o = 1.0 if h is None else np.abs(w - h / s).sum()
            h, obrat = s * (1 - naklad * o) * w, obrat + (0 if not v else o)
        h = h * (1 + X[t])
        v.append(h.sum())
    v = np.array(v)
    r = v[1:] / v[:-1] - 1
    return {"výnos p.a.": v[-1] ** (252 / len(v)) - 1, "volatilita": r.std() * 252**0.5,
            "prepad": (v / np.maximum.accumulate(v) - 1).min(), "obrat": obrat / (len(v) / 252)}


for m in ("1/N", "Risk parity", "Min. rozptyl"):            # 3. benchmark 1/N, 9. vyhodnotenie súborom mier
    print(m, {k: round(float(x), 3) for k, x in test(METODY[m]).items()})
'''),
"Prípadová štúdia: 18 akcií, 2009 – október 2026": ("Kód: prípadová štúdia", "Tabuľka mier metód na 18 akciách (okno 3 roky, mesačne, náklad 0,1 %).", '''
# používa porovnaj_metody a R (denné výnosy 18 akcií)
tab = porovnaj_metody(R).sort_values("Sharpe", ascending=False)
print(tab.round(3).to_string())
print("benchmark 1/N porazilo na Sharpe:", list(tab.index[tab["Sharpe"] > tab.loc["1/N", "Sharpe"]]))
'''),
"Projekt: návrh zadania": ("Kód: kostra projektu", "Kostra riešenia zadania: dáta, benchmark, stratégia s limitom, test s nákladmi, neistota bootstrapom.", '''
# používa stiahni
import numpy as np
import pandas as pd

TICKERY = ["AAPL", "JPM", "XOM", "JNJ", "KO", "CAT"]         # 1. akcie z rôznych odvetví (tu dnešné veľké firmy: skreslenie preživších)
V = pd.DataFrame({t: stiahni(t)["close"] for t in TICKERY}).pct_change().dropna()


def strategia(hist, strop=0.3):                             # 3. inverzná volatilita s limitom váhy
    w = 1 / hist.std().to_numpy()
    w = np.minimum(w / w.sum(), strop)
    return w / w.sum()


def test(V, f, okno=504, krok=21, naklad=0.001):            # 4. posuvné okno s nákladmi
    X, h, out = V.to_numpy(), None, []
    for t in range(okno, len(X)):
        c = 0.0
        if (t - okno) % krok == 0:
            w = f(V.iloc[t - okno:t])
            c = naklad * (1.0 if h is None else np.abs(w - h).sum())
            h = w
        r = (1 - c) * (1 + X[t] @ h) - 1
        out.append(r)
        h = h * (1 + X[t]) / (1 + X[t] @ h)
    return np.array(out)


r_1n = test(V, lambda x: np.full(x.shape[1], 1 / x.shape[1]))   # 2. benchmark
r_s = test(V, strategia)
sharpe_ = lambda r: r.mean() / r.std() * 252**0.5
rng, d = np.random.default_rng(0), []
for _ in range(500):                                        # 4. neistota: bootstrap blokov po 21 dňoch
    b = rng.integers(0, len(r_s) - 21, len(r_s) // 21)[:, None] + np.arange(21)
    d.append(sharpe_(r_s[b.ravel()]) - sharpe_(r_1n[b.ravel()]))
for m, r in {"1/N": r_1n, "stratégia": r_s}.items():        # 5. súbor mier
    v = np.cumprod(1 + r)
    print(f"{m}: výnos {v[-1] ** (252 / len(v)) - 1:.1%}, volatilita {r.std() * 252**0.5:.1%}, prepad {(v / np.maximum.accumulate(v) - 1).min():.1%}, Sharpe {sharpe_(r):.2f}")
print("95 % interval rozdielu Sharpe:", np.percentile(d, [2.5, 97.5]).round(2))
'''),
"Štatistika z grafu: trend + šum": ("Kód: trend + šum", "Vytvorí rad y = f(t) + šum a ukáže, čo z neho jednotlivé metódy odhadnú.", '''
import numpy as np

rng = np.random.default_rng(2)
t = np.arange(250)
f = 100 + 0.12 * t                                          # skutočný trend
y = f + rng.normal(0, 3, 250)
y[200] += 60                                                # jeden prudký skok
a1 = np.polyfit(t, y, 1)                                    # najmenšie štvorce
sklony = [(y[j] - y[i]) / (j - i) for i in range(0, 250, 2) for j in range(i + 1, 250)]
print(f"skutočný sklon 0.120, najmenšie štvorce {a1[0]:.3f}, medián sklonov {np.median(sklony):.3f}")
print(f"predĺženie o 100 dní: priamka {np.polyval(a1, 350):.1f}, skutočný trend {100 + 0.12 * 350:.1f}")
'''),
"Najmenšie štvorce: priamka a parabola": ("Kód: štvorce vzorcom", "Priamka vzorcom, parabola z normálnych rovníc 3 × 3 a obe mimo dát.", '''
import numpy as np

rng = np.random.default_rng(3)
t = np.arange(1, 201, dtype=float)
y = 50 + 0.2 * t + rng.normal(0, 4, 200)
b = ((t - t.mean()) * (y - y.mean())).sum() / ((t - t.mean()) ** 2).sum()
a = y.mean() - b * t.mean()
A = np.vander(t, 3, increasing=True)                        # stĺpce 1, t, t²
koef = np.linalg.solve(A.T @ A, A.T @ y)                    # normálne rovnice
print(f"priamka a = {a:.2f}, b = {b:.3f}; parabola {koef.round(5)}")
for s in (200, 300, 600):
    print(f"t = {s}: priamka {a + b * s:.1f}, parabola {koef @ [1, s, s**2]:.1f}, skutočnosť {50 + 0.2 * s:.1f}")
'''),
"Ďalšie metódy z výkazov": ("Kód: ďalšie ocenenia", "Reziduálny zisk, súčet častí a skóre kvality na vymyslenej firme.", '''
def rezidualny_zisk(kapital, roe, r, rast, roky):
    """hodnota = účtovný kapitál + súčasná hodnota ziskov nad požadovaný výnos (zisk sa zadržiava tempom rast)"""
    hodnota, k = kapital, kapital
    for t in range(1, roky + 1):
        hodnota += (roe - r) * k / (1 + r) ** t
        k *= 1 + rast
    return hodnota


def sucet_casti(divizie, cisty_dlh):
    return sum(ebitda * nasobok for ebitda, nasobok in divizie.values()) - cisty_dlh


def skore(f):
    """bod za každú splnenú podmienku kvality"""
    return sum([f["roa"] > 0, f["cfo"] > f["zisk"], f["dlh"] < f["dlh vlani"], f["marža"] > f["marža vlani"], f["fcf"] > 0])


print("reziduálny zisk:", round(rezidualny_zisk(700, 0.14, 0.09, 0.05, 10)), "mil. €")
print("súčet častí:", sucet_casti({"softvér": (60, 15), "výroba": (120, 7), "služby": (40, 9)}, 500), "mil. €")
print("skóre kvality:", skore({"roa": 0.08, "cfo": 190, "zisk": 120, "dlh": 500, "dlh vlani": 540, "marža": 0.1, "marža vlani": 0.09, "fcf": 110}), "z 5")
bezpecnostna_rezerva = 0.25
print("kúpiť pod:", round(32.0 * (1 - bezpecnostna_rezerva), 2), "€ pri odhade 32 €")
'''),
"Neurónová sieť v skratke": ("Kód: sieť od nuly", "Dvojvrstvová sieť v numpy: softmax, krížová entropia, spätné šírenie a kontrola gradientu.", '''
import numpy as np

rng = np.random.default_rng(0)
X = rng.normal(size=(400, 2))
y = (X[:, 0] * X[:, 1] > 0).astype(int)                     # XOR: lineárny model ho neoddelí
W1, b1, W2, b2 = rng.normal(0, 0.5, (2, 16)), np.zeros(16), rng.normal(0, 0.5, (16, 2)), np.zeros(2)


def dopredu(W1, b1, W2, b2):
    z = np.maximum(X @ W1 + b1, 0)                          # ReLU
    s = z @ W2 + b2
    p = np.exp(s - s.max(1, keepdims=True))
    p /= p.sum(1, keepdims=True)                            # softmax
    return z, p, -np.log(p[np.arange(len(y)), y] + 1e-12).mean()


def spat(z, p):
    """gradienty krížovej entropie reťazovým pravidlom"""
    d = p.copy()
    d[np.arange(len(y)), y] -= 1
    d /= len(y)
    dz = (d @ W2.T) * (z > 0)
    return X.T @ dz, dz.sum(0), z.T @ d, d.sum(0)


z, p, L = dopredu(W1, b1, W2, b2)
e, W = 1e-6, W1.copy()
W[0, 0] += e
print("gradient: vzorec", round(spat(z, p)[0][0, 0], 6), "číselne", round((dopredu(W, b1, W2, b2)[2] - L) / e, 6))
for krok in range(2001):
    z, p, L = dopredu(W1, b1, W2, b2)
    if krok % 500 == 0:
        print(f"krok {krok}: strata {L:.3f}, presnosť {(p.argmax(1) == y).mean():.1%}")
    g = spat(z, p)
    W1, b1, W2, b2 = W1 - g[0], b1 - g[1], W2 - g[2], b2 - g[3]
'''),
"Strojové učenie: architektúra siete": ("Kód: vrstvy a parametre", "Vypíše vrstvy siete, tvary medzivýsledkov a počet parametrov.", '''
# používa SviecokCNN
import torch

for meno, tried in {"vzory": 5, "smer": 2}.items():
    siet = SviecokCNN(tried)
    print(meno, "parametrov:", sum(p.numel() for p in siet.parameters()))
for n, p in siet.named_parameters():
    print(f"  {n:24s} {tuple(p.shape)}")
print("výstup pre jeden obrázok 2 × 32 × 60:", tuple(siet(torch.zeros(1, 2, 32, 60)).shape))
'''),
"CNN: rozpoznanie vzorov": ("Kód: matica zámen", "Matica zámen, presnosť a úplnosť tried z predpovedí (čísla zo snímky).", '''
import numpy as np
import pandas as pd

VZORY_ = ["žiadny", "doji", "kladivo", "býčie pohltenie", "medvedie pohltenie"]
M = np.array([[10682, 1432, 787, 627, 470], [169, 1597, 115, 6, 5], [50, 47, 325, 4, 6], [7, 6, 5, 623, 0], [22, 11, 6, 0, 674]])   # riadky: pravidlo
presnost = np.trace(M) / M.sum()
tab = pd.DataFrame({"úplnosť": np.diag(M) / M.sum(1), "presnosť triedy": np.diag(M) / M.sum(0)}, index=VZORY_)
tab["F1"] = 2 * tab["úplnosť"] * tab["presnosť triedy"] / (tab["úplnosť"] + tab["presnosť triedy"])
print(f"celková presnosť {presnost:.1%}, vyvážená presnosť {tab['úplnosť'].mean():.1%}")
print(tab.round(2))
'''),
"Čo vidí sieť na grafe Apple": ("Kód: jeden deň", "Pripraví obrázok posledných 20 dní Apple a dá ho sieti (nenaučená sieť na ukážku vstupu a výstupu).", '''
# používa stiahni, obrazok a SviecokCNN
import numpy as np
import torch

d = stiahni("AAPL")
x = obrazok(d[["open", "high", "low", "close"]].to_numpy()[-20:])
print("vstup", x.shape, "podiel zafarbených bodov", float((x > 0).mean().round(3)))
torch.manual_seed(0)
siet = SviecokCNN(2).eval()
with torch.no_grad():
    p = torch.softmax(siet(torch.tensor(np.asarray(x)[None], dtype=torch.float32)), 1)[0]
print(f"P(pokles) {p[0]:.2f}, P(rast) {p[1]:.2f} (nenaučená sieť; učenie je na slajde CNN: učenie a validácia)")
'''),
"Risk parity a HRP: ako vzniknú váhy": ("Kód: príspevky k riziku", "Váhy risk parity a HRP a podiel každej akcie na riziku portfólia.", '''
# používa risk_parity, hrp, inverzna_volatilita a R (denné výnosy 18 akcií)
import numpy as np
import pandas as pd

cov = np.cov(R.loc["2020":].to_numpy(), rowvar=False) * 252


def prispevky(w, S):
    """podiel akcie na rozptyle: w_i (S w)_i / w'S w"""
    return w * (S @ w) / (w @ S @ w)


tab = pd.DataFrame({m: prispevky(f(cov), cov) for m, f in {"risk parity": risk_parity, "HRP": hrp, "inverzná vol.": inverzna_volatilita,
                                                           "1/N": lambda S: np.full(len(S), 1 / len(S))}.items()}, index=R.columns)
print(tab.round(3).to_string())
print("rozptyl príspevkov:", tab.std().round(4).to_dict())    # risk parity: všetky rovnaké
'''),
"Agentové populácie: kto obchoduje": ("Kód: jeden krok trhu", "Dopyt fundamentalistov a chartistov a posun ceny tvorcom trhu.", '''
import numpy as np

rng = np.random.default_rng(1)
phi, chi, lam, sf, sc = 0.18, 2.35, 0.01, 0.79, 1.91


def krok(p, p_pred, n_f, v=0.0):
    """dopyt oboch skupín a nová (log) cena"""
    D_f = phi * (v - p) + sf * rng.standard_normal()        # fundamentalisti: návrat k hodnote
    D_c = chi * (p - p_pred) + sc * rng.standard_normal()   # chartisti: pokračovanie pohybu
    return p + lam * (n_f * D_f + (1 - n_f) * D_c), D_f, D_c


for n_f in (0.9, 0.5, 0.1):
    p, pp = [0.0, 0.0], 0
    for _ in range(2000):
        p.append(krok(p[-1], p[-2], n_f)[0])
    print(f"podiel fundamentalistov {n_f:.0%}: denná volatilita {np.diff(p).std():.2%}, najväčšia odchýlka od hodnoty {np.abs(p).max():.1%}")
'''),
"Ako sa mení zloženie populácie": ("Kód: prepínanie", "Logistická voľba stratégie: príťažlivosť fundamentalizmu a podiel v ďalšom kroku.", '''
import numpy as np

a0, a_n, a_p, beta = -0.15, 1.3, 12.0, 2.0


def podiel(n_f, p, v=0.0):
    a = a0 + a_n * (2 * n_f - 1) + a_p * (p - v) ** 2       # zvyk, stádovitosť, odchýlka od hodnoty
    return 1 / (1 + np.exp(-beta * a))


for odchylka in (0.0, 0.1, 0.2, 0.3):
    for n0 in (0.2, 0.8):
        n = n0
        for _ in range(200):
            n = podiel(n, odchylka)
        print(f"odchýlka ceny {odchylka:.1f}, začiatok {n0:.0%} -> ustálený podiel fundamentalistov {n:.0%}")
'''),
"Kalibrácia: odhad skrytých parametrov": ("Kód: hľadanie na mriežke", "Dáta so skrytými parametrami, mriežka a účelová funkcia MSM; odhad a skutočnosť.", '''
# používa agentovy_trh a momenty
import numpy as np

skryte = (1.25, 2.25)
m_data = momenty(agentovy_trh(a_n=skryte[0], chi=skryte[1], seed=1009)["cena"])
ref = np.array([momenty(agentovy_trh(a_n=1.3, chi=2.35, seed=s)["cena"]) for s in range(10, 22)])
W_inv = 1 / ref.var(axis=0, ddof=1)                         # váhy: inverzný rozptyl momentov
J = {}
for a in np.arange(0.5, 2.51, 0.25):
    for c in np.arange(1.5, 3.01, 0.25):
        m = np.mean([momenty(agentovy_trh(a_n=a, chi=c, seed=s)["cena"]) for s in (1, 2, 3)], axis=0)
        J[(round(float(a), 2), round(float(c), 2))] = float((W_inv * (m - m_data) ** 2).sum())
naj = min(J, key=J.get)
print("skutočnosť", skryte, "odhad", naj)
for k in sorted(J, key=J.get)[:5]:
    print(k, round(J[k], 2))                                # v smere chi je J takmer plochá
'''),
"Pravidlá na jednej akcii: trend, momentum, návrat k priemeru": ("Kód: pravidlo na akcii", "Príklady zo snímky: výnos, Sharpe, prepad a podiel dní v akcii oproti kúp a drž.", '''
# používa PRAVIDLA, backtest a vykon
PRIKLADY = [("JPM", "RSI 14: návrat", "2007", "2012"), ("INTC", "SMA 50/200", "2020", "2026"), ("PFE", "Momentum 12–1", "2020", "2026"),
            ("CAT", "Cena nad SMA 200", "2007", "2012"), ("XOM", "RSI 14: návrat", "2013", "2019"),
            ("MSFT", "Bollinger: návrat", "2007", "2012"), ("AAPL", "SMA 50/200", "2007", "2026")]
for t, meno, od, do in PRIKLADY:
    c = stiahni(t)["close"]
    poz = PRAVIDLA[meno](c)
    rs, r = backtest(c, poz, od, do)
    s, b = vykon(rs), vykon(r)
    print(f"{t:4s} {od}–{do} {meno:18s} výnos {s['výnos p.a.']:+.1%} / {b['výnos p.a.']:+.1%}, Sharpe {s['Sharpe']:.2f} / {b['Sharpe']:.2f}, "
          f"prepad {s['max. prepad']:.1%} / {b['max. prepad']:.1%}, v akcii {poz.shift(1).loc[rs.index].mean():.0%}")
'''),
"CNN: predpoveď smeru": ("Kód: hodnotenie smeru", "Presnosť, tip väčšiny a AUC z pravdepodobností; na umelých dátach so slabým signálom.", '''
import numpy as np


def auc(y, p):
    """pravdepodobnosť, že náhodný rast dostane vyššie skóre než náhodný pokles (poradový vzorec)"""
    poradie = p.argsort().argsort() + 1
    n1 = y.sum()
    return (poradie[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * (len(y) - n1))


rng = np.random.default_rng(0)
y = (rng.random(17_676) < 0.548).astype(int)                # podiel rastov ako na snímke
for meno, sila in {"žiadny signál": 0.0, "slabý signál": 0.2, "silný signál": 1.0}.items():
    p = 1 / (1 + np.exp(-(sila * (2 * y - 1) + rng.standard_normal(len(y)))))
    print(f"{meno}: presnosť {((p > 0.5) == y).mean():.1%}, vždy rast {y.mean():.1%}, AUC {auc(y, p):.3f}")
'''),
"LLM agenti": ("Kód: rozhodovanie agentov", "Kostra viacerých agentov: roly dajú názor, manažér rozhodne o váhach; namiesto jazykového modelu jednoduché funkcie.", '''
import numpy as np


def analytik_vykazov(d):                                    # v praxi: volanie jazykového modelu s výkazmi
    return np.clip((18 - d["pe"]) / 10, -1, 1), f"P/E {d['pe']}"


def technik(d):
    return (1.0 if d["cena"] > d["sma200"] else -1.0), "cena oproti SMA 200"


def riadenie_rizika(d):
    return min(1.0, 0.15 / d["vol"]), f"volatilita {d['vol']:.0%}"


def manazer(data):
    """spojí názory, ohraničí váhy, zvyšok nechá mimo akcií"""
    vahy = {}
    for t, d in data.items():
        (a, _), (b, _), (r, _) = analytik_vykazov(d), technik(d), riadenie_rizika(d)
        vahy[t] = float(np.clip(0.5 + 0.25 * (a + b), 0, 1) * r / len(data))
    return vahy


data = {"A": {"pe": 12, "cena": 110, "sma200": 100, "vol": 0.18}, "B": {"pe": 35, "cena": 95, "sma200": 100, "vol": 0.40},
        "C": {"pe": 17, "cena": 60, "sma200": 55, "vol": 0.22}}     # vymyslené; model nesmie poznať testované obdobie
w = manazer(data)
print({k: round(v, 3) for k, v in w.items()}, "mimo akcií", round(1 - sum(w.values()), 3))
for t, d in data.items():
    print(t, [f(d)[1] for f in (analytik_vykazov, technik, riadenie_rizika)])
'''),
}

NEW["Meny a kryptomeny"] = ("Kód: meny a krypto", "Výnos v cudzej mene a simulácia dvoch cien s rovnakým očakávaným výnosom a rôznou volatilitou.", '''import numpy as np
i_cudz, s0, s1 = 0.04, 1.10, 1.05                           # úrok v cudzej mene, kurz na začiatku a konci (zvolené)
print(f"výnos v domácej mene: {(1 + i_cudz) * s1 / s0 - 1:+.2%}")
rng = np.random.default_rng(1)
mu, roky = 0.08, 5
for meno, sigma in {"mena": 0.08, "kryptomena": 0.70}.items():
    r = (mu - sigma**2 / 2) / 252 + sigma / np.sqrt(252) * rng.standard_normal((2000, 252 * roky))
    v = np.exp(np.cumsum(r, axis=1))
    prepad = (v / np.maximum.accumulate(v, axis=1) - 1).min(axis=1)
    print(f"{meno}: medián konca {np.median(v[:, -1]):.2f} (vzorec {np.exp((mu - sigma**2 / 2) * roky):.2f}), strata v {np.mean(v[:, -1] < 1):.0%}, typický max. prepad {np.median(prepad):.0%}")
''')
NEW["Deriváty: opcie"] = ("Kód: opcie", "Cena opcií podľa Blacka a Scholesa, put-call parita a kontrola simuláciou.", '''import numpy as np
from scipy.stats import norm


def opcia(S, K, T, sigma, r=0.043):
    d1 = (np.log(S / K) + (r + sigma**2 / 2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    call = S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
    return call, call - S + K * np.exp(-r * T)              # put z put-call parity


S, K, T, sigma, r = 100, 105, 0.5, 0.30, 0.043
call, put = opcia(S, K, T, sigma)
z = np.random.default_rng(1).standard_normal(400_000)
ST = S * np.exp((r - sigma**2 / 2) * T + sigma * np.sqrt(T) * z)
print(f"call {call:.2f}, simulácia {np.exp(-r * T) * np.maximum(ST - K, 0).mean():.2f}; put {put:.2f}, simulácia {np.exp(-r * T) * np.maximum(K - ST, 0).mean():.2f}")
for s in (80, 100, 120, 140):
    print(f"cena pri splatnosti {s}: kupujúci callu {max(s - K, 0) - call:+.2f}, kupujúci putu {max(K - s, 0) - put:+.2f}")
''')
NEW["Páka: viac výnosu aj rizika"] = ("Kód: páka", "Rast pri páke L: vzorec a simulácia s denným vyrovnávaním.", '''import numpy as np
mu, sigma, rf = 0.08, 0.18, 0.043
g = lambda L: rf + L * (mu - rf) - L**2 * sigma**2 / 2
print(f"Kellyho páka L* = {(mu - rf) / sigma**2:.2f}")
z = np.random.default_rng(1).standard_normal((4000, 252 * 10))
for L in (0.5, 1, 2, 3, 5):
    r = L * ((mu / 252) + sigma / np.sqrt(252) * z) - (L - 1) * rf / 252
    v = np.cumprod(1 + r, axis=1)
    print(f"L = {L}: rast vzorec {g(L):+.2%}, simulácia (medián) {np.log(np.median(v[:, -1])) / 10:+.2%}, vynulovanie pri poklese {1 / L:.0%}")
''')
NEW["Deriváty: základ"] = ("Kód: deriváty", "Cena forwardu, put-call parita a výplaty derivátov pri splatnosti.", '''import numpy as np
S0, K, r, T = 100.0, 105.0, 0.043, 0.5
F = S0 * np.exp(r * T)
print(f"forward na {T} roka: {F:.2f}")
for ST in (80.0, 100.0, 120.0):
    print(f"S_T = {ST:.0f}: forward {ST - F:+.2f}, call {max(ST - K, 0):.2f}, put {max(K - ST, 0):.2f}, CFD s pákou 5: {5 * (ST / S0 - 1):+.0%} vkladu")
# parita bez modelu: call - put = akcia - diskontovaný strike, a to pri každej cene S_T
ST = np.linspace(50, 150, 101)
print("parita platí:", np.allclose(np.maximum(ST - K, 0) - np.maximum(K - ST, 0), ST - K))
''')
NEW["Dlhopisy a výnosová krivka"] = ("Kód: dlhopis", "Cena dlhopisu pri rôznych výnosoch, durácia a porovnanie s odhadom z durácie.", '''import numpy as np


def cena_dlhopisu(y, kupon=4.0, roky=10, istina=100.0):
    t = np.arange(1, roky + 1)
    toky = np.full(roky, kupon)
    toky[-1] += istina
    pv = toky / (1 + y) ** t
    return pv.sum(), (t * pv).sum() / pv.sum()              # cena, Macaulayho durácia


for roky in (1, 10, 30):
    p0, d = cena_dlhopisu(0.04, roky=roky)
    for y in (0.03, 0.05):
        print(f"{roky:2} rokov, výnos {y:.0%}: cena {cena_dlhopisu(y, roky=roky)[0]:.2f}, odhad z durácie {p0 * (1 - d / 1.04 * (y - 0.04)):.2f}")
''')
NEW["Agentový trh: kto obchoduje"] = ("Kód: agenti", "Trh so 100 agentmi: prepínanie stratégií, strach, nervozita, hospodárske fázy a cena; momenty na porovnanie s SPY.", '''import numpy as np
AG = dict(phi=0.2, chi=1.0, sf=0.15, sc=4.3036, a0=0.3914, an=0.3, ap=0.9149, c=0.8695, sv=0.1251, kap=0.0104, ner=0.4588)
FAZY = np.array([[0.9796, 0.0167, 0.0037, 0.0], [0.0362, 0.9276, 0.0362, 0.0], [0.0, 0.0357, 0.8214, 0.1429], [0.0638, 0.1064, 0.0, 0.8298]])      # 0 pokoj, 1 po inverzii, 2 začiatok recesie, 3 zvyšok recesie; mesačne
RAST_FAZY = np.array([0.0724, 0.0525, -1.0332, 0.1523])      # % mesačne navyše


def trh_agentov(dni, cesty, rast=0.0, neistota=0.0, faza=0, krach=0.0, den=0, mierka=1.0, rho=0.0, seed=1):
    """vráti ln cien v % (začiatok 0) a podiel fundamentalistov; rast: % ročne (log), neistota: jeho smerodajná chyba; mierka a rho: dlhodobá kalibrácia"""
    g, q = np.random.default_rng(seed), AG
    n, x, dx, m, k = np.full(cesty, 0.80), np.zeros(cesty), np.zeros(cesty), np.full(cesty, -0.1), np.full(cesty, 0.6)
    mu, S = (rast + neistota * g.standard_normal(cesty)) / 252, np.full(cesty, faza)
    c, odchylka, P = np.zeros(cesty), np.zeros(cesty), np.cumsum(FAZY, 1)
    ceny, podiel = [c], [n]
    for t in range(1, dni + 1):
        if t % 21 == 0:
            S = np.minimum((g.random(cesty)[:, None] > P[S]).sum(1), 3)
        a = q["a0"] + q["an"] * (2 * n - 1) + q["ap"] * x**2 + q["c"] * m - q["ner"] * (k - 1)
        n = g.binomial(100, 1 / (1 + np.exp(np.clip(-2 * a, -50, 50)))) / 100      # každý zo 100 agentov si vyberie stratégiu
        dopyt_f = -q["phi"] * x * n                                          # fundamentalisti: späť k hodnote
        dopyt_c = q["chi"] * dx / 100 * (1 - n)                              # chartisti: za trendom
        dx = dopyt_f + dopyt_c + np.hypot(n * q["sf"], (1 - n) * q["sc"]) * g.standard_normal(cesty)
        e = dx + q["sv"] * g.standard_normal(cesty)
        if krach and t == den:
            dx, e = dx + 100 * np.log(1 - krach), e + 100 * np.log(1 - krach)
        x = (1 - q["kap"]) * x + dx / 100
        m, k = 0.95 * m + 0.05 * e, 0.95 * k + 0.05 * np.minimum(np.abs(e), 20)   # strach a nervozita
        skok = 100 * np.log(1 - krach) if krach and t == den else 0.0
        pohyb = mierka * (e - skok + RAST_FAZY[S] / 21) + skok - rho / 252 * odchylka
        odchylka = odchylka + pohyb
        c = c + mu + pohyb
        ceny.append(c)
        podiel.append(n)
    return np.array(ceny), np.array(podiel)


p, nf = trh_agentov(6700, 30)
r = np.diff(p, axis=0)
z, b = (r - r.mean(0)) / r.std(0), np.abs(r)
print(f"denná volatilita {r.std(0).mean():.2f} %, špicatosť {((z**4).mean(0) - 3).mean():.1f}")
print("autokorelácia |r|:", [round(float(np.mean([np.corrcoef(b[:-k, j], b[k:, j])[0, 1] for j in range(30)])), 2) for k in (1, 10, 50)])
''')
NEW["Agentový trh: jedna história"] = ("Kód: jedna história", "Jedna história trhu: volatilita v dňoch, keď prevládajú fundamentalisti, a keď chartisti.", '''import numpy as np
p1, nf1 = trh_agentov(1500, 1, rast=9.0, seed=3)
r1, m1 = np.diff(p1[:, 0]), nf1[1:, 0] >= 0.5                # výnos dňa t tvoria agenti dňa t
for meno, maska in (("prevládajú fundamentalisti", m1), ("prevládajú chartisti", ~m1)):
    print(f"{meno}: {maska.mean():.0%} dní, denná volatilita {r1[maska].std():.2f} %")
''')
NEW["Agentový trh: 1, 5, 10 a 30 rokov"] = ("Kód: dlhý odhad", "Priemerný výnos, priemerné dno a čas návratu po 1, 5, 10 a 30 rokoch (iné náhodné čísla než graf).", '''import numpy as np


def najhlbsi_pad(c, T):
    """c: ln cien v %; hĺbka, roky od vrcholu po dno a po návrat na vrchol (inf: do konca nie)"""
    c = c[:T + 1]
    pad = c - np.maximum.accumulate(c)
    dno = int(pad.argmin())
    vrchol = int(c[:dno + 1].argmax())
    navrat = np.nonzero(c[dno:] >= c[vrchol])[0]
    return np.expm1(pad[dno] / 100), (dno - vrchol) / 252, (dno - vrchol + navrat[0]) / 252 if len(navrat) else np.inf


for meno, s in {"dnešná nálada": {}, "krivka sa invertuje": {"faza": 1}, "začína sa recesia": {"faza": 2}, "krach -30 % po 6 mesiacoch": {"krach": 0.3, "den": 126}}.items():
    c, _ = trh_agentov(252 * 30, 300, rast=9.42, neistota=1.75, mierka=0.85, rho=0.06, **s)
    print(meno)
    for roky in (1, 5, 10, 30):
        k = c[252 * roky] / 100
        d = np.array([najhlbsi_pad(c[:, j], 252 * roky) for j in range(c.shape[1])])
        print(f"  {roky:2} r.: priemerný výnos {np.mean(np.exp(k)) ** (1 / roky) - 1:+.1%} p. a., medián {np.expm1(np.median(k) / roky):+.1%}, "
              f"dno {d[:, 0].mean():.0%}, po dno {np.median(d[:, 1]):.1f} r., návrat {np.median(d[:, 2]):.1f} r., P(strata) {np.mean(k < 0):.0%}")
''')
NEW["Agentový trh: skúška na histórii"] = ("Kód: skúška", "Koľko skutočností padlo do 90 % pásma simulácie: ukážka na simulovaných dátach (na slajde to isté na CRSP, program agents_long.py).", '''import numpy as np
sim_c, _ = trh_agentov(252 * 5, 400, rast=9.0, neistota=1.1, seed=1)
skut, _ = trh_agentov(252 * 5, 100, rast=9.0, neistota=1.1, seed=2)          # "skutočnosť" z rovnakého modelu
lo, hi = np.quantile(sim_c[-1] / 5, [0.05, 0.95])
print(f"pásmo rastu {lo:.1f} až {hi:.1f} % ročne, v pásme {np.mean((skut[-1] / 5 > lo) & (skut[-1] / 5 < hi)):.0%}")
''')
NEW["Podnájom alebo hypotéka: 10 krajín od roku 1996"] = ("Kód: výpočet", "Mesačná simulácia hypotéky a podnájmu z dát slajdu (data-rent.js) pre všetky krajiny.", '''import json


def podnajom_hypoteka(D, najom, vlastne=0.20, splatnost=30, ter=0.0007):
    """majetok v € na konci: (hypotéka, podnájom); D: index ceny p, sadzby i, S&P 500 s v domácej mene, kurz e; najom: % z ceny ročne, po mesiacoch"""
    P0, n = 200_000, 12 * splatnost
    dlh, vlastnik, najomnik = P0 * (1 - vlastne), 0.0, P0 * vlastne
    for t in range(len(D["p"]) - 1):
        if t % 12 == 0 and t < n:                                    # každý január aktuálna sadzba a nová splátka
            i = D["i"][t] / 1200
            splatka = dlh * i / (1 - (1 + i) ** (t - n))
        plati = splatka if t < n else 0.0
        mesacny_najom = P0 * D["p"][t] / 100 * najom[t] / 1200
        dlh = dlh * (1 + i) - plati if t < n else 0.0
        rast = D["s"][t + 1] / D["s"][t] * (1 - ter) ** (1 / 12)
        vlastnik = vlastnik * rast + max(0.0, mesacny_najom - plati)  # kto platí menej, rozdiel investuje do S&P 500
        najomnik = najomnik * rast + max(0.0, plati - mesacny_najom)
    kurz = D["e"][-1]
    return (P0 * D["p"][-1] / 100 - dlh + vlastnik) * kurz, najomnik * kurz


if __name__ == "__main__":
    R = json.loads(open("data-rent.js", encoding="utf-8").read().split("=", 1)[1].strip().rstrip(";"))
    for d in R["c"].values():
        a, b = podnajom_hypoteka(d, d["q"])                           # q: priemer zdrojov
        print(f"{d['n']:12s} nájom {sum(d['q']) / len(d['q']):4.1f} %: hypotéka {a:10,.0f} €, podnájom {b:10,.0f} €, lepšie: {'hypotéka' if a > b else 'podnájom'}")
''')
NEW["DCF: kalkulačka"] = ("Kód: DCF a interval", "Férová hodnota metódou DCF, interval zo 4 000 simulácií vstupov a citlivosť na WACC a g.", '''import numpy as np


def soucasna(toky, r):
    """súčasná hodnota tokov v rokoch 1, 2, …"""
    return sum(c / (1 + r) ** t for t, c in enumerate(toky, 1))


def ocen_dcf(fcf=90, rast=0.06, wacc=0.09, g=0.02, dlh=300, akcie=50, roky=5):
    toky = [fcf * (1 + rast) ** t for t in range(1, roky + 1)]
    tv = toky[-1] * (1 + g) / (wacc - g) / (1 + wacc) ** roky     # všetko po 5. roku
    return (soucasna(toky, wacc) + tv - dlh) / akcie


def interval(metoda, vstupy, neistota, n=4000, seed=17):
    """vstupy z trojuholníkového rozdelenia hodnota ± neistota; 5. a 95. percentil férovej hodnoty"""
    rng, v = np.random.default_rng(seed), []
    while len(v) < n:
        x = {k: a + neistota.get(k, 0) * (rng.random() + rng.random() - 1) for k, a in vstupy.items()}
        if x.get("wacc", x.get("r", 9)) - x.get("g", -9) >= 0.005:
            v.append(metoda(**x))
    return np.percentile(v, [5, 95])


vstupy = {"fcf": 90, "rast": 0.06, "wacc": 0.09, "g": 0.02}
dole, hore = interval(ocen_dcf, vstupy, {"fcf": 5, "rast": 0.02, "wacc": 0.01, "g": 0.005})
print(f"DCF: {ocen_dcf():.1f} €, férový interval {dole:.1f} až {hore:.1f} €")
for w in (0.08, 0.09, 0.10):
    print(f"WACC {w:.0%}:", "  ".join(f"g {g:.1%}: {ocen_dcf(wacc=w, g=g):.1f} €" for g in (0.015, 0.02, 0.025)))
''')
NEW["Ostatné metódy: kalkulačky"] = ("Kód: ostatné metódy", "Osem metód ocenenia a ich interval férovej hodnoty pre tú istú vymyslenú firmu.", '''import numpy as np


def ocen_pe(eps=2.0, nasobok=17):
    return eps * nasobok


def ocen_ev_ebitda(ebitda=200, nasobok=9, dlh=300, akcie=50):
    return (ebitda * nasobok - dlh) / akcie


def ocen_pb(b=12, nasobok=2.5):
    return b * nasobok


def ocen_ps(trzby=20, nasobok=1.5):
    return trzby * nasobok


def ocen_gordon(d=1.0, g=0.05, r=0.10):
    return d * (1 + g) / (r - g)


def ocen_dvojfazovy(d=1.0, g1=0.08, g=0.03, r=0.10, roky=5):
    toky = [d * (1 + g1) ** t for t in range(1, roky + 1)]
    return soucasna(toky, r) + toky[-1] * (1 + g) / (r - g) / (1 + r) ** roky


def ocen_rezidualny(b=12, roe=0.17, r=0.10, vyplata=0.5, roky=15):
    """účtovná hodnota + súčasná hodnota zisku nad požadovaným výnosom; účtovná hodnota rastie o nevyplatený zisk"""
    return b + sum((roe - r) * b * (1 + roe * (1 - vyplata)) ** (t - 1) / (1 + r) ** t for t in range(1, round(roky) + 1))


def ocen_epv(eps=2.0, r=0.10):
    return eps / r


METODY = {"P/E": (ocen_pe, {"eps": 2.0, "nasobok": 17}, {"eps": 0.1, "nasobok": 3}),
          "EV/EBITDA": (ocen_ev_ebitda, {"ebitda": 200, "nasobok": 9}, {"ebitda": 10, "nasobok": 1.5}),
          "P/B": (ocen_pb, {"b": 12, "nasobok": 2.5}, {"b": 0.5, "nasobok": 0.5}),
          "P/S": (ocen_ps, {"trzby": 20, "nasobok": 1.5}, {"trzby": 1, "nasobok": 0.3}),
          "Gordon": (ocen_gordon, {"d": 1.0, "g": 0.05, "r": 0.10}, {"g": 0.005, "r": 0.01}),
          "dvojfázový": (ocen_dvojfazovy, {"d": 1.0, "g1": 0.08, "g": 0.03, "r": 0.10}, {"g1": 0.02, "g": 0.005, "r": 0.01}),
          "reziduálny zisk": (ocen_rezidualny, {"b": 12, "roe": 0.17, "r": 0.10, "roky": 15}, {"roe": 0.02, "r": 0.01, "roky": 3}),
          "EPV": (ocen_epv, {"eps": 2.0, "r": 0.10}, {"eps": 0.1, "r": 0.01})}
for meno, (f, vstupy_m, neistota_m) in METODY.items():
    dole_m, hore_m = interval(f, vstupy_m, neistota_m)
    print(f"{meno:16s} {f(**vstupy_m):5.1f} €, interval {dole_m:5.1f} až {hore_m:5.1f} €")
''')
NEW["Ocenenie všetkými metódami"] = ("Kód: všetky metódy", "Férový interval každej metódy a poloha ceny na burze.", '''cena_na_burze = 32
vysledky = {"DCF": (ocen_dcf(), *interval(ocen_dcf, {"fcf": 90, "rast": 0.06, "wacc": 0.09, "g": 0.02}, {"fcf": 5, "rast": 0.02, "wacc": 0.01, "g": 0.005}))}
for meno, (f, v0, u0) in METODY.items():
    vysledky[meno] = (f(**v0), *interval(f, v0, u0))
for meno, (stred, od, do) in vysledky.items():
    kde = "pod intervalom" if cena_na_burze < od else "nad intervalom" if cena_na_burze > do else "v intervale"
    print(f"{meno:16s} {od:5.1f} – {stred:5.1f} – {do:5.1f} €   cena {cena_na_burze} € je {kde}")
print("medián metód:", round(sorted(x[0] for x in vysledky.values())[len(vysledky) // 2], 1), "€")
''')
import moved_code  # noqa: E402
HIDDEN.update(moved_code.MOVED)
# the slide was archived on 2026-12-02; other drawers still use its R (18 stocks) and porovnaj_metody
HIDDEN["Porovnanie metód na 18 akciách"] = 'from datetime import datetime, timezone\nimport json\nimport pandas as pd\nimport urllib.request\n\n\ndef soucasna(toky, r):\n    """súčasná hodnota tokov v rokoch 1, 2, …"""\n    return sum(c / (1 + r) ** t for t, c in enumerate(toky, 1))\n\n\ndef ocen_dvojfazovy(d=1.0, g1=0.08, g=0.03, r=0.10, roky=5):\n    toky = [d * (1 + g1) ** t for t in range(1, roky + 1)]\n    return soucasna(toky, r) + toky[-1] * (1 + g) / (r - g) / (1 + r) ** roky\n\n\ndef ocen_epv(eps=2.0, r=0.10):\n    return eps / r\n\n\ndef ocen_ev_ebitda(ebitda=200, nasobok=9, dlh=300, akcie=50):\n    return (ebitda * nasobok - dlh) / akcie\n\n\ndef ocen_gordon(d=1.0, g=0.05, r=0.10):\n    return d * (1 + g) / (r - g)\n\n\ndef ocen_pb(b=12, nasobok=2.5):\n    return b * nasobok\n\n\ndef ocen_pe(eps=2.0, nasobok=17):\n    return eps * nasobok\n\n\ndef ocen_ps(trzby=20, nasobok=1.5):\n    return trzby * nasobok\n\n\ndef ocen_rezidualny(b=12, roe=0.17, r=0.10, vyplata=0.5, roky=15):\n    """účtovná hodnota + súčasná hodnota zisku nad požadovaným výnosom; účtovná hodnota rastie o nevyplatený zisk"""\n    return b + sum((roe - r) * b * (1 + roe * (1 - vyplata)) ** (t - 1) / (1 + r) ** t for t in range(1, round(roky) + 1))\n\n\nMETODY = {"P/E": (ocen_pe, {"eps": 2.0, "nasobok": 17}, {"eps": 0.1, "nasobok": 3}),\n          "EV/EBITDA": (ocen_ev_ebitda, {"ebitda": 200, "nasobok": 9}, {"ebitda": 10, "nasobok": 1.5}),\n          "P/B": (ocen_pb, {"b": 12, "nasobok": 2.5}, {"b": 0.5, "nasobok": 0.5}),\n          "P/S": (ocen_ps, {"trzby": 20, "nasobok": 1.5}, {"trzby": 1, "nasobok": 0.3}),\n          "Gordon": (ocen_gordon, {"d": 1.0, "g": 0.05, "r": 0.10}, {"g": 0.005, "r": 0.01}),\n          "dvojfázový": (ocen_dvojfazovy, {"d": 1.0, "g1": 0.08, "g": 0.03, "r": 0.10}, {"g1": 0.02, "g": 0.005, "r": 0.01}),\n          "reziduálny zisk": (ocen_rezidualny, {"b": 12, "roe": 0.17, "r": 0.10, "roky": 15}, {"roe": 0.02, "r": 0.01, "roky": 3}),\n          "EPV": (ocen_epv, {"eps": 2.0, "r": 0.10}, {"eps": 0.1, "r": 0.01})}\n\n\ndef stiahni(ticker, start="2006-01-01", end="2026-10-31"):\n    """Denné ceny z Yahoo Finance (chart API), upravené o splity a dividendy."""\n    p1, p2 = (int(datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()) for d in (start, end))\n    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"\n           f"?period1={p1}&period2={p2}&interval=1d&events=split%2Cdiv")\n    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})\n    r = json.load(urllib.request.urlopen(req, timeout=60))["chart"]["result"][0]\n    q, adj = r["indicators"]["quote"][0], r["indicators"]["adjclose"][0]["adjclose"]\n    df = pd.DataFrame({"open": q["open"], "high": q["high"], "low": q["low"], "close": q["close"], "adj": adj},\n                      index=pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna()\n    k = df["adj"] / df["close"]                    # faktor dividend (splity sú už v cenách)\n    return pd.DataFrame({"open": df["open"] * k, "high": df["high"] * k,\n                         "low": df["low"] * k, "close": df["adj"]})\n\nimport numpy as np\n\n\nimport pandas as pd\n\n\ndef porovnaj_metody(R, okno=756, krok=21, naklad=0.001, od="2008"):\n    """každých 21 dní nové váhy len z posledných `okno` dní; medzi tým sa váhy posúvajú s cenami"""\n    X, start = R.to_numpy(), max(okno, R.index.get_loc(R.loc[od:].index[0]))\n    vysl = {}\n    for meno, metoda in METODY.items():\n        w, rs, obrat, pocet = np.zeros(X.shape[1]), [], 0.0, 0\n        for t in range(start, len(X)):\n            poplatok = 0.0\n            if (t - start) % krok == 0:\n                hist = X[t - okno:t]\n                nw = metoda(hist.mean(0) * 252, np.cov(hist, rowvar=False) * 252)\n                if pocet:\n                    obrat += np.abs(nw - w).sum()\n                poplatok, w, pocet = naklad * np.abs(nw - w).sum(), nw, pocet + 1\n            r = X[t] @ w\n            rs.append((1 - poplatok) * (1 + r) - 1)\n            w = w * (1 + X[t]) / (1 + r)\n        rs = np.array(rs)\n        eq = np.cumprod(1 + rs)\n        vysl[meno] = {"výnos p.a.": eq[-1] ** (252 / len(rs)) - 1, "volatilita": rs.std(ddof=1) * np.sqrt(252),\n                      "Sharpe": rs.mean() / rs.std(ddof=1) * np.sqrt(252),\n                      "max. prepad": (eq / np.maximum.accumulate(np.r_[1, eq])[1:] - 1).min(),\n                      "obrat za rok": obrat / max(1, pocet - 1) * 12}\n    return pd.DataFrame(vysl).T\n\nTICKERY = ["AAPL", "MSFT", "AMZN", "GOOGL", "JPM", "XOM", "JNJ", "PG", "KO",\n           "WMT", "INTC", "CSCO", "PFE", "IBM", "DIS", "MCD", "CAT", "HD"]\nR = pd.DataFrame({t: stiahni(t)["close"] for t in TICKERY}).pct_change().dropna()\nprint(porovnaj_metody(R).round(3))'
