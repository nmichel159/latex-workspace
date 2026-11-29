import json
import urllib.request
from datetime import datetime, timezone
import pandas as pd

T = ["SPY", "XLK", "XLF", "XLE", "XLV", "XLP", "XLY", "XLI", "XLB", "XLU"]
p1, p2 = (int(datetime(*d, tzinfo=timezone.utc).timestamp()) for d in ((1998, 12, 1), (2026, 10, 31)))
S = {}
for t in T:
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1={p1}&period2={p2}&interval=1d&events=split%2Cdiv"
    r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60))["chart"]["result"][0]
    S[t] = pd.Series(r["indicators"]["adjclose"][0]["adjclose"], index=pd.to_datetime(r["timestamp"], unit="s").normalize())
    print(t, len(S[t]), S[t].index[0].date(), S[t].index[-1].date(), 'missing', S[t].isna().sum(), 'max |r|', S[t].pct_change().abs().max().round(3))
raw = pd.DataFrame(S)
df = raw.dropna()
print('rows', len(raw), len(df), df.index[0], df.index[-1], 'largest gap (days)', df.index.to_series().diff().dt.days.max())
assert df.index.is_unique and df.index.is_monotonic_increasing
out = {"d": [x.strftime("%Y-%m-%d") for x in df.index], "c": {t: [round(v, 3) for v in df[t]] for t in T}}
f = 'projects/prezentacie/predmety/projekt-datovej-analyzy-2/investovanie/data-sp500.js'
open(f, 'w', encoding='utf-8', newline='').write('window.SP500 = ' + json.dumps(out, separators=(',', ':')) + ';\n')
import os
print(os.path.getsize(f))
spy = df["SPY"]
print('SPY p.a. 2000-', (spy.iloc[-1] / spy.loc['2000':].iloc[0]) ** (252 / len(spy.loc['2000':])) - 1)
