"""How likely is a crash: logit of the agents' own probability and of the inversion, every January only from outcomes known then. -> agents_mood.json"""
import json
import os

import agents_fit as A
import numpy as np
from scipy.optimize import minimize

C = json.load(open(os.path.join(A.HERE, "agents_curve.json"), encoding="utf-8"))["path"]
D = np.array([x[0] for x in C])
p = np.clip(np.array([x[1] for x in C]), 0.01, 0.99)
y = np.array([np.nan if x[2] is None else x[2] for x in C])
u = np.array([x[3] for x in C])
z = np.log(p / (1 - p))
KIND = {"len dlhodobý priemer": np.c_[np.ones(len(p))], "agenti": np.c_[np.ones(len(p)), z], "krivka": np.c_[np.ones(len(p)), u], "agenti + krivka": np.c_[np.ones(len(p)), z, u]}


def logit(X, y):
    f = lambda b: np.logaddexp(0, -(2 * y - 1) * (X @ b)).sum() + 0.5 * (b[1:] ** 2).sum()
    return minimize(f, np.zeros(X.shape[1])).x


def auc(y, q):
    a, b = q[y == 1], q[y == 0]
    return float(((a[:, None] > b[None]) + 0.5 * (a[:, None] == b[None])).mean())


out, now = {}, {}
pred = {k: np.full(len(p), np.nan) for k in KIND}
for k, X in KIND.items():
    for Y in range(1970, 2027):
        tr = (D < f"{Y - 1}-01") & ~np.isnan(y)                                # outcomes need 252 days: the last year is left out
        te = np.char.startswith(D, str(Y))
        pred[k][te] = 1 / (1 + np.exp(-(X[te] @ logit(X[tr], y[tr]))))
    ok = ~np.isnan(y)
    b = logit(X[ok], y[ok])
    now[k] = {"b": b.tolist(), "p": float(1 / (1 + np.exp(-(X[-1] @ b))))}
pred["agenti bez úpravy"] = p
g = np.random.default_rng(3)
for n, (a, b) in {"1970–2026": ("1970", "2027"), "1970–1998": ("1970", "1999"), "1999–2015": ("1999", "2016"), "2016–2026": ("2016", "2027")}.items():
    ok = (D >= a) & (D < b) & ~np.isnan(y)
    out[n] = {"n": int(ok.sum()), "freq": float(y[ok].mean())}
    for k, q in pred.items():
        e = (q[ok] - y[ok]) ** 2 - (pred["len dlhodobý priemer"][ok] - y[ok]) ** 2
        L = 24
        bs = [np.concatenate([e[j:j + L] for j in g.integers(0, len(e) - L + 1, len(e) // L + 1)]).mean() for _ in range(2000)]
        out[n][k] = {"auc": auc(y[ok], q[ok]), "brier": float(((q[ok] - y[ok]) ** 2).mean()), "diff": [float(np.quantile(bs, 0.05)), float(np.quantile(bs, 0.95))]}
        print(n, k, {i: np.round(j, 3).tolist() for i, j in out[n][k].items()})
print("now", now, "u", u[-1], "agents", p[-1])
json.dump({"walk": out, "now": now, "u": float(u[-1]), "p_agents": float(p[-1]), "series": [[d, None if np.isnan(a) else round(float(a), 3), None if np.isnan(b) else b, c] for d, a, b, c in zip(D, pred["agenti + krivka"], y, u)]}, open(os.path.join(A.HERE, "agents_mood.json"), "w", encoding="utf-8"), ensure_ascii=False)
