"""Results of articles.py -> data-articles.js of the talk. python articles_results.py <talk folder>"""
import json
import os
import sys

import numpy as np
import pandas as pd
import torch

from articles import KINDS, YEARS
from nets import RAW, load, month_ends, simulate, stats

PERIODS = {"2000–2026": ("1999-12-31", "2026-12-31"), "2000–2009": ("1999-12-31", "2009-12-31"), "2010–2019": ("2009-12-31", "2019-12-31"), "2020–2026": ("2019-12-31", "2026-12-31")}
NAMES = {"LSTM-Sharpe": "LSTM (Sharpe)", "DMN-LSTM": "LSTM momentum", "Transformer": "Transformer momentum", "NN3": "NN3 predikcia"}


def main(talk):
    df = load()
    me = month_ends(df)
    res = torch.load(os.path.join(RAW, "articles.pt"), weights_only=True)
    rff = {i: np.asarray(w) for i, w in torch.load(os.path.join(RAW, "rff.pt"), weights_only=True).items()}
    s = open(os.path.join(talk, "data-sp500.js"), encoding="utf-8").read().strip()
    j = json.loads(s[len("window.SP500 = "):].rstrip(";"))
    spy = pd.Series(j["c"]["SPY"], index=pd.to_datetime(j["d"]))
    rf, ten = df["RF"].to_numpy(), np.r_[np.full(10, 0.1), 0.0]
    year_end = {y: df.index.searchsorted(pd.Timestamp(f"{y}-12-31"), side="right") - 1 for y in YEARS}

    def weights(kind, macro, mode, seeds):
        """mode frozen: the networks of 1999; mode retrain: the last networks trained before the decision"""
        W = {}
        for i in me:
            y = 1999 if mode == "zmrazené 1999" else max(a for a in YEARS if year_end[a] <= i)
            W[i] = np.mean([tab[(kind, macro, y, q)][i] for q in seeds], 0)
        return W
    tab = {(r["kind"], r["macro"], r["year"], r["seed"]): dict(zip(r["i"], r["W"].numpy())) for r in res}
    S = sorted({r["seed"] for r in res})
    out = {"modes": {}, "macro": {}}
    for mode in ("zmrazené 1999", "doučené každých 5 rokov"):
        P, seedW = {}, {}
        for k in KINDS:
            for m in (False, True):
                n = NAMES[k] + (" + P/E a krivka" if m else "")
                P[n] = weights(k, m, mode, S)
                seedW[n] = [weights(k, m, mode, [q]) for q in S]
        P["RFF ridge (P/E, krivka)"] = rff
        P["1/10 mesačne"] = {i: ten for i in me}
        block = {"lines": {}, "stats": {}, "seeds": {}, "cash": {n: round(float(np.mean([w[10] for w in W.values()])), 3) for n, W in P.items()}}
        for per, (a, b) in PERIODS.items():
            i0, i1 = df.index.get_loc(pd.Timestamp(a)), df.index.searchsorted(pd.Timestamp(b), side="right") - 1
            days, f = df.index[i0:i1 + 1], rf[i0 + 1:i1 + 1]
            r = {n: simulate(df, W, i0, i1) for n, W in P.items()}
            r["Kúp a drž S&P 500 (SPY)"] = (0.999 * spy.reindex(days).to_numpy() / spy.loc[days[0]], 0.0)
            block["stats"][per] = {n: {x: round(y, 5) for x, y in stats(*q, f).items()} for n, q in r.items()}
            block["seeds"][per] = {n: [{x: round(y, 4) for x, y in stats(*simulate(df, w, i0, i1), f).items()} for w in l] for n, l in seedW.items()}
            if per == "2000–2026":
                keep = list(range(0, len(days) - 1, 5)) + [len(days) - 1]
                out["d"] = [days[k].strftime("%Y-%m-%d") for k in keep]
                block["lines"] = {n: np.round(q[0][keep] / q[0][0], 4).tolist() for n, q in r.items()}
        out["modes"][mode] = block
        pd.set_option("display.width", 200)
        for per in PERIODS:
            print(mode, per, "\n", pd.DataFrame(block["stats"][per]).T.round(3).assign(cash=pd.Series(block["cash"])).to_string())
        print({n: [round(min(x["sharpe"] for x in l), 2), round(max(x["sharpe"] for x in l), 2)] for n, l in block["seeds"]["2000–2026"].items()})
    f = os.path.join(talk, "data-articles.js")
    open(f, "w", encoding="utf-8", newline="").write("window.ARTICLES = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
    print(os.path.getsize(f))


if __name__ == "__main__":
    main(sys.argv[1])
