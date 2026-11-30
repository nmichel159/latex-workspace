"""Second program written from scratch: standard library only, fresh downloads, shares no line with rent/data.py.
python second.py <talk> [mutate]   (zhvi.csv and zori.csv of Zillow are copied into raw/second/ by hand)"""
import csv, io, json, math, os, re, struct, sys, urllib.request, datetime as dt
FR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'raw', 'second', ''); os.makedirs(FR, exist_ok=True)
def net(name, url, ua='curl/8'):
    p = FR + name
    if not os.path.exists(p):
        open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': ua}), timeout=110).read())
    return open(p, 'rb').read()
def mi(y, m): return (y - 1996) * 12 + m - 1          # January 1996 = 0
N = mi(2026, 9) + 1
def line(pts, logs):
    """straight line between points; ends held"""
    pts = sorted(pts.items()); out = []
    for t in range(N):
        if t <= pts[0][0]: v = pts[0][1]
        if t >= pts[-1][0]: v = pts[-1][1]
        for (a, x), (b, y) in zip(pts, pts[1:]):
            if a <= t <= b:
                f = (t - a) / (b - a); v = x * (y / x) ** f if logs else x + (y - x) * f; break
        out.append(v)
    return out
def fred(i):
    d = {}
    for r in list(csv.reader(io.StringIO(net(f'f_{i}.csv', f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={i}').decode())))[1:]:
        if r[1] not in ('.', ''): d.setdefault(mi(int(r[0][:4]), int(r[0][5:7])), []).append(float(r[1]))
    return {k: sum(v) / len(v) for k, v in d.items()}
def ecb(flow, key):
    d = {}
    for r in csv.DictReader(io.StringIO(net(f'e_{key}.csv', f'https://data-api.ecb.europa.eu/service/data/{flow}/{key}?format=csvdata').decode())):
        if r['OBS_VALUE'] and r['OBS_VALUE'] != 'NaN':
            p = r['TIME_PERIOD']; d[mi(int(p[:4]), int(p[6]) * 3 - 1 if 'Q' in p else int(p[5:7]))] = float(r['OBS_VALUE'])
    return d
def oecd():
    raw = net('oecd.csv', 'https://sdmx.oecd.org/public/rest/data/OECD.ECO.MPD,DSD_AN_HOUSE_PRICES@DF_HOUSE_PRICES,1.0/.Q.HPI+RPI+HPI_YDH.?startPeriod=1995&format=csvfilewithlabels').decode('utf-8-sig')
    d = {}
    for r in csv.DictReader(io.StringIO(raw)):
        if r['OBS_VALUE']:
            q = r['TIME_PERIOD']; d.setdefault((r['REF_AREA'], r['MEASURE']), {})[mi(int(q[:4]), int(q[-1]) * 3 - 1)] = float(r['OBS_VALUE'])
    return d
O = oecd()
def cpi(c):
    d = {}
    for r in csv.DictReader(io.StringIO(net('cp.csv', 'https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/prc_hicp_midx/M.I15.CP00.SK+CZ?format=SDMX-CSV&compressed=false&endPeriod=2008-12').decode())):
        if r['geo'] == c and r['OBS_VALUE']: d[mi(int(r['TIME_PERIOD'][:4]), int(r['TIME_PERIOD'][5:]))] = float(r['OBS_VALUE'])
    return d
def bis(c):
    return {k + 1: v for k, v in fred(f'Q{c}N628BIS').items()}
def yr(d, y): v = [x for k, x in d.items() if mi(y, 1) <= k <= mi(y, 12)]; return sum(v) / len(v)
I3 = dict(SK='SVK', CZ='CZE', DE='DEU', AT='AUT', CH='CHE', FR='FRA', NL='NLD', ES='ESP', IT='ITA', US='USA')
def price(c):
    if c == 'CH': return line(bis('CH'), True)
    h = dict(O[I3[c], 'HPI'])
    if c == 'AT':
        f, b = min(h), bis('AT'); s = h[f] / b[min(k for k in b if k >= f)]
        h.update({k: v * s for k, v in b.items() if k < f})
    if c in ('SK', 'CZ'):
        A = {2002: 592, 2003: 827, 2004: 954} if c == 'SK' else {2000: 100, 2001: 114.7, 2002: 139.9, 2003: 171.1, 2007: 204.6}
        s = yr(h, 2005) / 857 if c == 'SK' else yr(h, 2008) / 222.2
        h = {k: v for k, v in h.items() if k >= (mi(2005, 1) if c == 'SK' else mi(2008, 1))}
        a = {mi(y, 7): v * s for y, v in A.items()}; t0 = min(a); P = cpi(c)
        h.update(a); h.update({k: v * a[t0] / P[t0] for k, v in P.items() if k < t0})
    return line(h, True)
def rentindex(c):
    d = dict(fred('CUSR0000SEHA') if c == 'US' else O[I3[c], 'RPI'])
    d = {k: v for k, v in d.items() if k <= N - 1}; e = max(d)
    if e < N - 1:
        k = min(x for x in d if x >= e - 12); d[N - 1] = d[e] * (d[e] / d[k]) ** ((N - 1 - e) / (e - k))
    return line(d, True)
RIR = dict(DE='M.DE.A.A22.A.2251.Z01.N.F.R', AT='M.AT.A.A22.A.2251.Z01.N.V.R', FR='Q.FR.A.A22.A.2251.Z01.N.F.R', NL='M.NL.A.A22.A.2251.Z01.N.F.R', ES='M.ES.A.A22.A.2251.Z01.N.Z.R', IT='M.IT.A.A22.A.2251.Z01.N.Z.R')
def rate(c):
    if c == 'US': return line(fred('MORTGAGE30US'), False)
    if c == 'CH':
        d = {'MV': {}, '50': {}}
        for l in net('snb.csv', 'https://data.snb.ch/api/cube/zikrepro/data/csv/en?fromDate=1994-01').decode('utf-8-sig').splitlines():
            f = [x.strip('"') for x in l.split(';')]
            if len(f) == 4 and f[1] == 'M' and f[2] in d and f[3]: d[f[2]][mi(int(f[0][:4]), int(f[0][5:]))] = float(f[3])
        z = {k: v for k, v in d['MV'].items() if k < min(d['50'])}; z.update(d['50']); return line(z, False)
    if c == 'SK':
        z = {}
        for y in range(1996, 2001):
            t = net(f'n{y}.html', f'https://nbs.sk/en/statistics/financial-markets/interest-rates/average-lending-rates-of-commercial-banks/{y}-2/').decode()
            t = re.sub(r'&nbsp;|\xa0', ' ', re.sub('<[^>]+>', '|', t[t.upper().rindex('NEW LOANS IN TOTAL'):])); t = t[t.index('Households'):]
            n = [float(x) for x in re.findall(r'\d+\.\d+', t)[:12]]; z[mi(y, 7)] = sum(n) / 12
        print('  NBS yearly means', {1996 + k // 12: round(v, 2) for k, v in z.items()})
        z.update(ecb('MIR', 'M.SK.B.A2C.A.R.A.2250.EUR.N')); return line(z, False)
    if c == 'CZ':
        a = ecb('MIR', 'M.CZ.B.A2C.A.R.A.2250.CZK.N'); z = {k: v for k, v in ecb('MIR', 'M.CZ.B.A2C.I.R.A.2250.CZK.N').items() if k < min(a)}
        z.update(a); z.update({mi(1996, 1): 15, mi(1997, 12): 15, mi(1999, 7): 10.2, mi(2000, 7): 8.8, mi(2003, 7): 5.52}); return line(z, False)
    m = {k: v for k, v in ecb('MIR', f'M.{c}.B.A2C.A.R.A.2250.EUR.N').items() if k >= mi(2003, 1)}
    z = {k: v for k, v in ecb('RIR', RIR[c]).items() if k < min(m)}; z.update(m); return line(z, False)
def jst():
    import pandas as pd                                                          # only to open the Stata file
    b = net('jst.dta', 'https://www.macrohistory.net/app/download/9834512469/JSTdatasetR6.xlsx'); d = pd.read_stata(FR + 'jst.dta'); o = {}
    for iso, y, v in zip(d.iso, d.year, d.housing_rent_yd):
        if y >= 1995 and v == v: o.setdefault(iso, {})[mi(int(y), 7)] = 100 * float(v) / (2 / 3)
    return o
J = jst()
def bde():
    r = list(csv.reader(io.StringIO(net('bde.csv', 'https://www.bde.es/webbe/es/estadisticas/compartido/datos/csv/si_1_5.csv').decode('latin-1'))))
    k = [i for i, x in enumerate(r[3]) if 'bruta por alquiler' in x]; assert len(k) == 1, k
    mon = ['ENE', 'FEB', 'MAR', 'ABR', 'MAY', 'JUN', 'JUL', 'AGO', 'SEP', 'OCT', 'NOV', 'DIC']; o = {}
    for x in r[4:]:
        p = x[0].split()
        if len(p) == 2 and p[0].upper() in mon and x[k[0]].replace('.', '').isdigit(): o[mi(int(p[1]), mon.index(p[0].upper()) + 1)] = float(x[k[0]])
    return o
NUM = dict(SK=(4.2, 4.4), CZ=(3.2, 3.6), DE=(3.3, 3.9), AT=(2.9, 3.6), CH=(2.2, 2.6), FR=(3.4, 4.1), NL=(5.1, 5.3), IT=(4.8, 5.8))
def rents(c, p, r):
    L = []
    def fwd(d):
        v, e = line(d, False), max(d)
        return [v[t] if t <= e else v[e] * (r[t] / r[e]) / (p[t] / p[e]) for t in range(N)]
    if c == 'ES': L.append(fwd(bde()))
    if I3[c] in J and c not in ('SK', 'CZ', 'AT'): L.append(fwd(J[I3[c]]))
    if c in NUM:
        y = sum(NUM[c]) / 2; L.append([y] * N if c in ('SK', 'CZ') else [y * (r[t] / r[-1]) / (p[t] / p[-1]) for t in range(N)])
    if c == 'US':
        w = {}
        for f in ('zori', 'zhvi'):
            R = list(csv.reader(open(FR + f + '.csv', encoding='utf-8'))); u = [x for x in R if x[2] == 'United States'][0]
            w[f] = {mi(int(h[:4]), int(h[5:7])): float(v) for h, v in zip(R[0][5:], u[5:]) if v}
        d = {k: 100 * 12 * v / w['zhvi'][k] for k, v in w['zori'].items() if k < N}; t0 = min(d); v = line(d, False)
        L.append([v[t] if t >= t0 else v[t0] * (r[t] / r[t0]) / (p[t] / p[t0]) for t in range(N)])
    return [sum(x) / len(L) for x in zip(*L)], len(L)
def spx():
    j = json.loads(net('sp.json', 'https://query1.finance.yahoo.com/v8/finance/chart/%5ESP500TR?period1=800000000&period2=1795900000&interval=1d', 'Mozilla/5.0'))['chart']['result'][0]; d = {}
    for a, v in zip(j['timestamp'], j['indicators']['quote'][0]['close']):
        if v: x = dt.datetime.fromtimestamp(a, dt.timezone.utc); d.setdefault(mi(x.year, x.month), []).append(v)
    return line({k: sum(v) / len(v) for k, v in d.items()}, True)
def eurusd():
    return {mi(int(r['TIME_PERIOD'][:4]), int(r['TIME_PERIOD'][5:])): 1 / float(r['OBS_VALUE']) for r in csv.DictReader(io.StringIO(net('eur.csv', 'https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/ert_bil_eur_m/M.AVG.NAC.USD?format=SDMX-CSV&compressed=false&startPeriod=1995-01').decode()))}
def result(p, q, i, s, e):
    """month by month in an account book: every payment is an own deposit"""
    dep_o, dep_r, debt, left = [], [(0, 40000.0)], 160000.0, 360
    for t in range(N - 1):
        if t < 360:
            if t % 12 == 0: k = i[t] / 100 / 12; pay = debt / sum((1 + k) ** -n for n in range(1, left + 1))   # price of the annuity as a sum
            intr = debt * k; debt -= pay - intr; left -= 1; due = pay
        else: due = 0.0
        rent = 200000 * p[t] / p[0] * q[t] / 100 / 12
        if rent > due: dep_o.append((t + 1, rent - due))
        elif due > rent: dep_r.append((t + 1, due - rent))
    val = lambda L: sum(x * s[N - 1] / s[t] * math.exp(math.log(0.9993) * (N - 1 - t) / 12) for t, x in L) * e[-1]
    flat = 200000 * p[-1] / p[0] * e[-1]
    return flat, val(dep_o), val(dep_r), debt
def build():
    S, E, out = spx(), line(eurusd(), True), {}
    for c in I3:
        p, r, i = price(c), rentindex(c), rate(c); q, n = rents(c, p, r); u = [1.0] * N if c == 'US' else line(fred(f'CCUSMA02{c}M618N'), True)
        s = [a * b for a, b in zip(S, u)]; e = [(a / b) / (E[0] / u[0]) for a, b in zip(E, u)]
        out[c] = dict(p=[100 * x / p[0] for x in p], q=q, i=i, s=[100 * x / s[0] for x in s], e=e, n=n)
    return out
if __name__ == '__main__':
    D = build(); R = json.loads(open(os.path.join(sys.argv[1], 'data-rent.js'), encoding='utf-8').read().split('=', 1)[1].strip().rstrip(';'))['c']
    cnt = bad = 0
    for c in D:
        o = []
        for k in 'pqise':
            assert len(D[c][k]) == len(R[c][k]) == N
            w = max((abs(a - b) / max(abs(b), 1e-9), t) for t, (a, b) in enumerate(zip(D[c][k], R[c][k]))); cnt += N; o.append(f'{k} {w[0]:.1e}' + ('' if w[0] < 2e-3 else f' !!! {1996 + w[1] // 12}-{w[1] % 12 + 1}')); bad += w[0] >= 2e-3
        f, a, b, d = result(*(D[c][k] for k in 'pqise'))
        print(c, 'sources', D[c]['n'], '| largest relative difference:', *o, f'| flat {f:,.0f} + invested {a:,.0f} = {f + a:,.0f}; renter {b:,.0f}; debt left {d:.6f}')
    print(cnt, 'numbers compared, series with a difference:', bad)
    if 'mutate' in sys.argv:
        import copy
        for c, k, t, g in (('DE', 'i', 120, 1.1), ('US', 'q', 200, 1.1), ('SK', 'p', 300, 1.02), ('CH', 's', 40, 1.02), ('CZ', 'e', 368, 1.02)):
            M = copy.deepcopy(D[c]); M[k][t] *= g; x = max(abs(a - b) / abs(b) for a, b in zip(M[k], R[c][k])); y, z = result(*(D[c][j] for j in 'pqise')), result(*(M[j] for j in 'pqise'))
            print('defect', c, k, t, 'found' if x >= 2e-3 else 'MISSED', [round(v) for v in y[:3]], '->', [round(v) for v in z[:3]])
