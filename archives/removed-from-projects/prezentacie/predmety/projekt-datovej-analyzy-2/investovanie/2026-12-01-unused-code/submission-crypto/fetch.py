"""Daily closes of bitcoin (BTC-USD) and gold futures (GC=F) from Yahoo Finance (chart API, unofficial) for the slides on
assets without cash flow; written to data-cmd.js in the talk folder. Run from the workspace root."""
import json
import os
import urllib.request
from datetime import datetime, timezone
import pandas as pd

T = {"BTC": "BTC-USD", "GOLD": "GC=F"}
p1, p2 = (int(datetime(*d, tzinfo=timezone.utc).timestamp()) for d in ((2000, 1, 1), (2026, 10, 31)))
S = {}
for k, t in T.items():
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1={p1}&period2={p2}&interval=1d"
    r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60))["chart"]["result"][0]
    s = pd.Series(r["indicators"]["quote"][0]["close"], index=pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna()
    s = s[~s.index.duplicated(keep="last")]
    S[k] = s
    print(k, len(s), s.index[0].date(), s.index[-1].date(), "max |r|", round(s.pct_change().abs().max(), 3))
out = {k: {"d": [x.strftime("%Y-%m-%d") for x in s.index], "c": [round(float(v), 2) for v in s]} for k, s in S.items()}
f = "projects/prezentacie/predmety/projekt-datovej-analyzy-2/investovanie/data-cmd.js"
open(f, "w", encoding="utf-8", newline="").write("window.CMD = " + json.dumps(out, separators=(",", ":")) + ";\n")
print(f, os.path.getsize(f))
