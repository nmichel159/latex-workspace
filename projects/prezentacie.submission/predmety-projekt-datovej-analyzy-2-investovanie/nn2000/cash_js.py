"""data-ib01.js of the talk: index of IB01 (T-bills less 0.07 % before 2019-02-25) on US trading days. python cash_js.py <talk folder>"""
import json
import os
import sys

import pandas as pd

from nets import RAW, load

df = load()
v = (1 + df["CASH"].loc["2005-12-30":]).cumprod()
s = pd.Series(json.load(open(os.path.join(RAW, "ib01.json"))))
s.index = pd.to_datetime(s.index)
last = v.index[-1]                                                              # French ends 2026-09-30, IB01 itself goes on
tail = s.loc[last:]
v = pd.concat([v, v.iloc[-1] * tail.iloc[1:] / tail.iloc[0]]) if tail.index[0] == last else v
open(os.path.join(sys.argv[1], "data-ib01.js"), "w", newline="").write("window.IB01 = " + json.dumps({"d": [x.strftime("%Y%m%d") for x in v.index], "v": [round(x, 5) for x in v]}, separators=(",", ":")) + ";\n")
print(len(v), v.index[0], v.index[-1], v.iloc[-1])
