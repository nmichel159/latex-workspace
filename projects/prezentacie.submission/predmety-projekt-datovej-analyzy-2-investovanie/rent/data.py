"""Rent or mortgage: monthly series of 10 countries, 1996-01 to the last common month. python data.py <talk> -> <talk>/data-rent.js (downloads to raw/ once)
price: OECD house prices (AT: BIS before 2000, CH: BIS); SK 2002-2004 NBS EUR/m2, CZ 2000-2008 CZSO flats; before that consumer prices (estimate)
rent: OECD rent prices (harmonised consumer prices); end carried forward by the last yearly growth; level: see yields()
rate: new mortgages. ECB RIR 1995-12 to 2002-12, ECB MIR after; CH: SNB variable, from 2008 fixed 5 years; US: Freddie Mac 30 years; SK: NBS new loans to households 1996-2000 (yearly means), straight line to 2008; CZ: press anchors, ECB
S&P 500 total return: Yahoo ^SP500TR, monthly mean of days; currencies: OECD by FRED, EUR/ECU Eurostat."""
import csv
import html
import io
import json
import os
import re
import sys
import urllib.request

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
os.makedirs(RAW, exist_ok=True)
M = pd.period_range("1996-01", "2026-09", freq="M")


def get(name, url, ua="curl/8", enc="utf-8-sig"):
    p = os.path.join(RAW, name)
    if not os.path.exists(p):
        open(p, "wb").write(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": ua}), timeout=120).read())
    return open(p, encoding=enc).read()


def fred(i):
    d = pd.read_csv(io.StringIO(get(f"fred_{i}.csv", f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={i}")), na_values=".").dropna()
    return pd.Series(d.iloc[:, 1].to_numpy(float), pd.PeriodIndex(d.iloc[:, 0], freq="M"))


def ecb(flow, key):
    d = pd.read_csv(io.StringIO(get(f"ecb_{flow}_{key}.csv", f"https://data-api.ecb.europa.eu/service/data/{flow}/{key}?format=csvdata&detail=dataonly"))).dropna(subset=["OBS_VALUE"])
    per = [pd.Period(x.replace("-Q1", "-02").replace("-Q2", "-05").replace("-Q3", "-08").replace("-Q4", "-11"), "M") for x in d.TIME_PERIOD]
    return pd.Series(d.OBS_VALUE.to_numpy(float), pd.PeriodIndex(per, freq="M"))


def monthly(s, log=True):
    """to every month: straight line (of the logarithm for indices) between observations, the ends held"""
    s = s.groupby(level=0).mean().sort_index()
    x, y = s.index.asi8 if hasattr(s.index, "asi8") else np.array([p.ordinal for p in s.index]), np.log(s.to_numpy()) if log else s.to_numpy()
    v = np.interp(M.asi8, x, y)
    return np.exp(v) if log else v


OE = pd.read_csv(io.StringIO(get("oecd.csv", "https://sdmx.oecd.org/public/rest/data/OECD.ECO.MPD,DSD_AN_HOUSE_PRICES@DF_HOUSE_PRICES,1.0/.Q.HPI+RPI+HPI_YDH.?startPeriod=1995&format=csvfilewithlabels")), low_memory=False).dropna(subset=["OBS_VALUE"])


def oecd(c, m):
    d = OE[(OE.REF_AREA == c) & (OE.MEASURE == m)]
    return pd.Series(d.OBS_VALUE.to_numpy(float), pd.PeriodIndex([pd.Period(q.replace("-Q", "Q"), "Q").asfreq("M", "e") - 1 for q in d.TIME_PERIOD], freq="M")).sort_index()


def cpi(c):
    d = pd.read_csv(io.StringIO(get("cp00.csv", "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/prc_hicp_midx/M.I15.CP00.SK+CZ?format=SDMX-CSV&compressed=false&endPeriod=2008-12")))
    d = d[d.geo == c]
    return pd.Series(d.OBS_VALUE.to_numpy(float), pd.PeriodIndex(d.TIME_PERIOD, freq="M"))


def nbs(y):
    """new loans to households, monthly averages, % p. a."""
    t = get(f"nbs_{y}.html", f"https://nbs.sk/en/statistics/financial-markets/interest-rates/average-lending-rates-of-commercial-banks/{y}-2/")
    new, out = False, []
    for r in re.findall(r"<tr.*?</tr>", t, re.S):
        c = [re.sub(r"\s+", " ", html.unescape(re.sub("<[^>]+>", "", x))).strip() for x in re.findall(r"<t[dh].*?</t[dh]>", r, re.S)]
        new |= bool(c) and "NEW" in c[0].upper() and "LOANS" in c[0].upper()
        if new and c and "Households" in c[0]:
            out = [float(x) for x in c[1:13] if re.fullmatch(r"[\d.]+", x)]
            break
    return pd.Series(out, pd.period_range(f"{y}-01", periods=len(out), freq="M"))


C = {"SK": ("Slovensko", "SVK", "SK"), "CZ": ("Česko", "CZE", "CZ"), "DE": ("Nemecko", "DEU", "DE"), "AT": ("Rakúsko", "AUT", "AT"), "CH": ("Švajčiarsko", "CHE", "CH"),
     "FR": ("Francúzsko", "FRA", "FR"), "NL": ("Holandsko", "NLD", "NL"), "ES": ("Španielsko", "ESP", "ES"), "IT": ("Taliansko", "ITA", "IT"), "US": ("USA", "USA", "US")}
YIELD = {"SK": (4.2, 4.4), "CZ": (3.2, 3.6), "DE": (3.3, 3.9), "AT": (2.9, 3.6), "CH": (2.2, 2.6), "FR": (3.4, 4.1), "NL": (5.1, 5.3), "ES": (5.0, 6.2), "IT": (4.8, 5.8), "US": (10.3, 10.7)}   # centre, outside
RIR = {"DE": "M.DE.A.A22.A.2251.Z01.N.F.R", "AT": "M.AT.A.A22.A.2251.Z01.N.V.R", "FR": "Q.FR.A.A22.A.2251.Z01.N.F.R", "NL": "M.NL.A.A22.A.2251.Z01.N.F.R", "ES": "M.ES.A.A22.A.2251.Z01.N.Z.R", "IT": "M.IT.A.A22.A.2251.Z01.N.Z.R"}
P = lambda *a: pd.Series([x for _, x in a], pd.PeriodIndex([m for m, _ in a], freq="M"))


def price(c):
    h = oecd(C[c][1], "HPI")
    est = None
    if c == "AT":
        b = pd.read_csv(io.StringIO(get("bis_at.csv", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=QATN628BIS")))
        b = pd.Series(b.iloc[:, 1].to_numpy(float), pd.PeriodIndex(b.iloc[:, 0], freq="M") + 1)
        h = pd.concat([b[b.index < h.index[0]] * h.iloc[0] / b[b.index >= h.index[0]].iloc[0], h])
    if c == "CH":
        b = pd.read_csv(io.StringIO(get("bis_ch.csv", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=QCHN628BIS")))
        h = pd.Series(b.iloc[:, 1].to_numpy(float), pd.PeriodIndex(b.iloc[:, 0], freq="M") + 1)
    if c == "SK":
        a = P(("2002-07", 592), ("2003-07", 827), ("2004-07", 954), ("2005-07", 857))
        a = a[:-1] * h[h.index.year == 2005].mean() / 857
        k = cpi("SK")
        b = k[k.index < a.index[0]] * a.iloc[0] / k[k.index == a.index[0]].iloc[0]
        h, est = pd.concat([b, a, h[h.index >= "2005-01"]]), "2002-07"
    if c == "CZ":
        a = P(("2000-07", 100), ("2001-07", 114.7), ("2002-07", 139.9), ("2003-07", 171.1), ("2007-07", 204.6))
        a = a * h[h.index.year == 2008].mean() / 222.2
        k = cpi("CZ")
        b = k[k.index < a.index[0]] * a.iloc[0] / k[k.index == a.index[0]].iloc[0]
        h, est = pd.concat([b, a, h[h.index >= "2008-01"]]), "2000-07"
    return monthly(h), est, str(h.index.max())


def rent(c):
    s = pd.Series(dtype=float)
    if c == "US":
        s = fred("CUSR0000SEHA")
    else:
        s = oecd(C[c][1], "RPI")
        s = s[s.index <= "2026-09"]
    end, g = s.index.max(), None
    if end < M[-1]:
        k = [x for x in s.index if x >= end - 12]
        g = np.log(s[end] / s[k[0]]) / (end - k[0]).n
        s = pd.concat([s, P(*[(str(M[-1]), s[end] * np.exp(g * (M[-1] - end).n))])])
    return monthly(s), str(end)


def rate(c):
    if c == "US":
        return monthly(fred("MORTGAGE30US"), False), None
    if c == "CH":
        t = get("snb.csv", "https://data.snb.ch/api/cube/zikrepro/data/csv/en?fromDate=1994-01")
        d = pd.read_csv(io.StringIO(t), sep=";", skiprows=2).dropna()
        q = lambda k: (lambda z: pd.Series(z.Value.to_numpy(float), pd.PeriodIndex(z.Date, freq="M")))(d[(d.D0 == "M") & (d.D1 == k)])
        a, b = q("MV"), q("50")
        return monthly(pd.concat([a[a.index < b.index[0]], b]), False), None
    if c == "SK":
        m = ecb("MIR", "M.SK.B.A2C.A.R.A.2250.EUR.N")
        n = pd.concat([nbs(y) for y in range(1996, 2001)])
        n = n.groupby(n.index.year).mean()                                     # yearly means; from 2001 the series is mostly consumer loans, so a straight line to the ECB follows
        n = pd.Series(n.to_numpy(), pd.PeriodIndex([f"{y}-07" for y in n.index], freq="M"))
        return monthly(pd.concat([n, m]), False), "2008-01"
    if c == "CZ":
        i, m = ecb("MIR", "M.CZ.B.A2C.I.R.A.2250.CZK.N"), ecb("MIR", "M.CZ.B.A2C.A.R.A.2250.CZK.N")
        a = P(("1996-01", 15.0), ("1997-12", 15.0), ("1999-07", 10.2), ("2000-07", 8.8), ("2003-07", 5.52))
        return monthly(pd.concat([a, i[i.index < m.index[0]], m]), False), "2006-01"
    a, m = ecb("RIR", RIR[c]), ecb("MIR", f"M.{c}.B.A2C.A.R.A.2250.EUR.N")
    m = m[m.index >= "2003-01"]
    return monthly(pd.concat([a[a.index < m.index[0]], m]), False), None


ZIL = {"zori": "https://files.zillowstatic.com/research/public_csvs/zori/Metro_zori_uc_sfrcondomfr_sm_sa_month.csv", "zhvi": "https://files.zillowstatic.com/research/public_csvs/zhvi/Metro_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv"}
JST = {"DE": "DEU", "CH": "CHE", "FR": "FRA", "NL": "NLD", "IT": "ITA", "US": "USA", "ES": "ESP"}


def carry(s, p, r):
    """monthly yield; after the last observation it moves with the rent and price indices"""
    v, n = monthly(s, False), int(np.searchsorted(M.asi8, s.index.max().ordinal))
    if n < len(M):
        v[n:] = v[n] * (r[n:] / r[n]) / (p[n:] / p[n])
    return v


def yields(c, p, r):
    """gross rent as % of the price of the day, every month: (central, all estimates by name).
    JST: net yields (income less running costs and depreciation, about one third of the gross rent, QJE 2019 appendix U), so gross = 1.5 x net.
    Numbeo: gross yield of mid-2026, carried back by the rent and price indices (SK, CZ: constant, their rent indices follow regulated rents)."""
    E = {}
    if c == "ES":
        t = list(csv.reader(io.StringIO(get("bde.csv", "https://www.bde.es/webbe/es/estadisticas/compartido/datos/csv/si_1_5.csv", enc="latin-1"))))
        k, mm = t[0].index("D_TKR60REA_VIV_IPV"), {m: i + 1 for i, m in enumerate("ENE FEB MAR ABR MAY JUN JUL AGO SEP OCT NOV DIC".split())}
        E["Banco de España"] = carry(P(*[(f"{x[0][4:8]}-{mm[x[0][:3].upper()]:02d}", float(x[k])) for x in t if re.fullmatch(r"[A-Za-z]{3} \d{4}", x[0]) and re.fullmatch(r"[\d.]+", x[k])]), p, r)
    if c in JST:
        f = os.path.join(RAW, "jst.dta")
        if not os.path.exists(f):
            open(f, "wb").write(urllib.request.urlopen(urllib.request.Request("https://www.macrohistory.net/app/download/9834512469/JSTdatasetR6.xlsx", headers={"User-Agent": "curl/8"}), timeout=120).read())   # the link serves a Stata file
        d = pd.read_stata(f)
        d = d[(d.iso == JST[c]) & (d.year >= 1995)].dropna(subset=["housing_rent_yd"])
        E["JST"] = carry(pd.Series(150 * d.housing_rent_yd.to_numpy(float), pd.PeriodIndex([f"{int(y)}-07" for y in d.year], freq="M")), p, r)
    y = np.mean(YIELD[c])
    E["Numbeo"] = np.full(len(M), y) if c in ("SK", "CZ") else y * (r / r[-1]) / (p / p[-1])
    if c == "US":                                                                # Numbeo is not weighted by value and contradicts the others; Zillow: rent index ZORI over value index ZHVI, whole USA
        del E["Numbeo"]
        z = lambda n: (lambda R: {k[:7]: float(v) for k, v in zip(R[0], next(x for x in R if "United States" in x)) if k[:2] == "20" and v})(list(csv.reader(io.StringIO(get(n + ".csv", ZIL[n], "Mozilla/5.0")))))
        a, b = z("zori"), z("zhvi")
        s = P(*[(k, 1200 * a[k] / b[k]) for k in a if k in b and k <= "2026-09"])
        n = int(np.searchsorted(M.asi8, s.index[0].ordinal))                     # Zillow 2015-2026, before that the rent and price indices
        v = monthly(s, False)
        v[:n] = v[n] * (r[:n] / r[n]) / (p[:n] / p[n])
        E["Zillow"] = v
    if c == "ES":                                                                # 11.7 % in 1996 contradicts the official 6.1 %
        del E["Numbeo"]
    return np.mean(list(E.values()), axis=0), E                                  # the slide uses the mean of the sources


def main(talk):
    j = json.loads(get("sp.json", "https://query1.finance.yahoo.com/v8/finance/chart/%5ESP500TR?period1=800000000&period2=1795900000&interval=1d", "Mozilla/5.0"))["chart"]["result"][0]
    s = pd.Series(j["indicators"]["quote"][0]["close"], pd.to_datetime(j["timestamp"], unit="s")).dropna()
    sp = s.groupby(s.index.to_period("M")).mean()
    e = pd.read_csv(io.StringIO(get("eurusd.csv", "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/ert_bil_eur_m/M.AVG.NAC.USD?format=SDMX-CSV&compressed=false&startPeriod=1995-01")))
    eur = 1 / monthly(pd.Series(e.OBS_VALUE.to_numpy(float), pd.PeriodIndex(e.TIME_PERIOD, freq="M")))   # EUR (before 1999 ECU) per USD, Eurostat
    out = {"m": [str(x) for x in M], "c": {}}
    for c, (name, _, _) in C.items():
        p, pe, pl = price(c)
        r, rl = rent(c)
        i, ie = rate(c)
        usd = np.ones(len(M)) if c == "US" else monthly(fred(f"CCUSMA02{c}M618N"))
        x = monthly(sp) * usd
        q, E = yields(c, p, r)
        f = lambda a: np.round(a, 4).tolist()
        # with costs: the owner bears one third of the gross rent (maintenance, taxes, insurance), the same as a rent of two thirds and no costs
        out["c"][c] = {"n": name, "p": np.round(100 * p / p[0], 4).tolist(), "q": f(q), "alt": {n: f(a) for n, a in E.items()}, "i": np.round(i, 3).tolist(), "s": np.round(100 * x / x[0], 4).tolist(),
                       "e": np.round((eur / usd) / (eur[0] / usd[0]), 5).tolist(), "est": {"p": pe, "i": ie}, "last": {"p": pl, "r": rl}}
        print(f"{c} price x{p[-1] / p[0]:.2f} S&P x{x[-1] / x[0]:.1f} rate {i[0]:.2f}..{i[-1]:.2f} gross rent:", {n: f"{a[0]:.1f} -> {a[180]:.1f} -> {a[-1]:.1f}" for n, a in E.items()})
    open(os.path.join(talk, "data-rent.js"), "w", encoding="utf-8", newline="").write("window.RENT = " + json.dumps(out, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + ";\n")


if __name__ == "__main__":
    main(sys.argv[1])
