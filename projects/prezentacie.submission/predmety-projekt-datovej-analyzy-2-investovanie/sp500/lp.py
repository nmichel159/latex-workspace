"""Monthly weights of two linear programs on the nine sector funds -> lp.json (read by weights.js).
Min. MAD: least mean absolute deviation of the portfolio return; Min. CVaR 95 %: least mean of the 5 % worst days (Rockafellar-Uryasev).
Both long only, weights sum to 1, from the daily returns of the 249 days before each month end (as spTarget in widgets.js).
python lp.py <talk folder>"""
import json
import os
import sys

import numpy as np
from scipy.optimize import linprog

SPN = ["XLK", "XLF", "XLE", "XLV", "XLP", "XLY", "XLI", "XLB", "XLU"]


def min_mad(R):
    """min 1/T sum u_t  s.t.  u_t >= +-(R_t - m) w,  w >= 0,  sum w = 1; variables [w, u]"""
    T, n = R.shape
    D = R - R.mean(0)
    c = np.r_[np.zeros(n), np.ones(T) / T]
    A = np.vstack([np.c_[D, -np.eye(T)], np.c_[-D, -np.eye(T)]])
    res = linprog(c, A_ub=A, b_ub=np.zeros(2 * T), A_eq=np.r_[np.ones(n), np.zeros(T)][None], b_eq=[1], bounds=[(0, None)] * (n + T), method="highs")
    return res.x[:n]


def min_cvar(R, a=0.95):
    """min z + 1/((1-a) T) sum s_t  s.t.  s_t >= -R_t w - z,  s >= 0,  w >= 0,  sum w = 1; variables [w, z, s]"""
    T, n = R.shape
    c = np.r_[np.zeros(n), 1, np.ones(T) / ((1 - a) * T)]
    A = np.c_[-R, -np.ones(T), -np.eye(T)]
    res = linprog(c, A_ub=A, b_ub=np.zeros(T), A_eq=np.r_[np.ones(n), 0, np.zeros(T)][None], b_eq=[1],
                  bounds=[(0, None)] * n + [(None, None)] + [(0, None)] * T, method="highs")
    return res.x[:n]


if __name__ == "__main__":
    s = open(os.path.join(sys.argv[1], "data-sp500.js"), encoding="utf-8").read().strip()
    D = json.loads(s[len("window.SP500 = "):].rstrip(";"))
    d, C = D["d"], np.array([D["c"][k] for k in SPN]).T
    ends = [i for i in range(251, len(d) - 1) if d[i] >= "1999-12" and d[i][:7] != d[i + 1][:7]]
    out = {"Min. MAD (LP)": {}, "Min. CVaR 95 % (LP)": {}}
    for i in ends:
        t = i - 1                                                   # closes up to the day before
        R = C[t - 248:t + 1] / C[t - 249:t] - 1
        out["Min. MAD (LP)"][i] = np.round(min_mad(R), 5).tolist()
        out["Min. CVaR 95 % (LP)"][i] = np.round(min_cvar(R), 5).tolist()
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lp.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print(len(ends), "month ends", d[ends[0]], "to", d[ends[-1]])
