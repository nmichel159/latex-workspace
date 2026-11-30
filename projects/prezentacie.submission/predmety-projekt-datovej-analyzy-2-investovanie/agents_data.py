"""python agents_data.py <talk>  -> <talk>/data-agents.js: parameters, today's states, phases, the test of the long horizon, past falls of SPY"""
import json
import os
import sys

import agents_fit as A
import numpy as np

J = lambda n: json.load(open(os.path.join(A.HERE, f"agents_{n}.json"), encoding="utf-8"))
K = J("calib")
P, L, fresh, test = J("2026"), J("long"), J("fresh"), J("test")
d, r = A.load(sys.argv[1])
v = np.array([P["v"][k] for k in A.NAMES])
g = np.random.default_rng(1)
st = A.filt(v, r, P["mu"], 4000, g)[1][len(r)]
i = g.integers(0, 4000, 200)
c = np.r_[0, np.cumsum(r)]
falls = {}
for name, a, b in (("2000–2007", "2000-01", "2000-12"), ("2007–2012", "2007-06", "2007-12")):
    k = np.where((d >= a) & (d < b))[0] + 1
    top = int(k[c[k].argmax()])
    back = np.where(c[top + 1:] >= c[top])[0]
    e = top + 1 + int(back[0]) if len(back) else len(c) - 1
    falls[name] = [round(float(100 * (np.exp((x - c[top]) / 100) - 1)), 1) for x in c[top:e + 1:10]]
    print(name, "top", d[top - 1], "bottom", min(falls[name]), "back after years", (e - top) / 252)
out = {"v": {k: round(x, 5) for k, x in P["v"].items()}, "last": P["last"], "st": [np.round(s[i], 4).tolist() for s in st], "phase": L["B"]["now"], "P": np.round(L["B"]["P"], 5).tolist(),
       "drift": np.round(np.array(L["B"]["drift"]) * 2 * L["curve"][0], 4).tolist(), "mu": K["mu"], "se": K["se"], "s": K["s"], "rho": K["rho"],
       "folds": {n: {"choice": f["choice"], "MC": f["MC"], "old": f["old"], "new": f["test"]} for n, f in K["folds"].items()},
       "short": {n: {str(k): {m: x[m][str(k)]["skill"] for m in ("agenti", "GARCH")} for k in (21, 63, 252)} for n, x in (("1963–1998", fresh["score"]), ("2016–2026", test["score"]))}, "falls": falls}
print("share today", st[0].mean(), "x", st[1].mean(), "fear", st[3].mean(), "k", st[4].mean(), "phase", out["phase"], out["mu"], out["se"], out["drift"])
open(os.path.join(sys.argv[1], "data-agents.js"), "w", encoding="utf-8", newline="").write("window.AGENTS = " + json.dumps(out, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + ";\n")
