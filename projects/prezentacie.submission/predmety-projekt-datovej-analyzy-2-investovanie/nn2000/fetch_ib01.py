"""IB01 (iShares $ Treasury Bond 0-1yr UCITS ETF, accumulating, USD, London) -> raw/ib01.json, and a comparison with T-bills."""
import json
import os
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from fetch import RAW, get
from nets import load

u = "https://query1.finance.yahoo.com/v8/finance/chart/IB01.L?period1=1546300800&period2=1793491200&interval=1d&events=split%2Cdiv"
r = json.loads(get(u))["chart"]["result"][0]
m = r["meta"]
print({k: m.get(k) for k in ("symbol", "currency", "longName", "firstTradeDate", "exchangeName")}, "events", r.get("events"))
s = pd.Series(r["indicators"]["adjclose"][0]["adjclose"], index=[datetime.fromtimestamp(x, timezone.utc).strftime("%Y-%m-%d") for x in r["timestamp"]]).dropna()
s.index = pd.to_datetime(s.index)
s = s[~s.index.duplicated()]
s = s.loc["2019-02-25":]                                                        # the first days are not adjusted for the 1 : 19.8285 split in the source
assert s.pct_change().abs().max() < 0.02
ret = s.pct_change()
print(len(s), s.index[0].date(), s.index[-1].date(), "largest |r|", ret.abs().nlargest(6).round(4).to_dict())
rf = load()["RF"]
p = s.reindex(rf.index).ffill().dropna()
y = (p.index[-1] - p.index[0]).days / 365.25
print("IB01 p.a.", (p.iloc[-1] / p.iloc[0]) ** (1 / y) - 1, "T-bill p.a.", np.prod(1 + rf.loc[p.index[1:]]) ** (1 / y) - 1)
for a in range(2019, 2027):
    q = p.loc[str(a)]
    print(a, round(q.iloc[-1] / q.iloc[0] - 1, 4), round(np.prod(1 + rf.loc[q.index[1:]]) - 1, 4))
json.dump({k.strftime("%Y-%m-%d"): round(v, 4) for k, v in s.items()}, open(os.path.join(RAW, "ib01.json"), "w"))
