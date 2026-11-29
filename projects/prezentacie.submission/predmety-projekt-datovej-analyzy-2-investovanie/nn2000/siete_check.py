"""The code of the slide (siete.py) trained again must give the results shown on the slide (growth.pt through data-articles.js)."""
import json
import os
import sys

os.environ["OMP_NUM_THREADS"] = os.environ["MKL_NUM_THREADS"] = "1"
from concurrent.futures import ProcessPoolExecutor

import torch

import siete


def job(a):
    torch.set_num_threads(1)
    return a, siete.otestuj(siete.nacitaj(), *a)


if __name__ == "__main__":
    J = json.loads(open(sys.argv[1] + "/data-articles.js", encoding="utf-8").read().strip()[len("window.ARTICLES = "):-1])
    S = J["modes"]["zmrazené 1999"]["stats"]["2000–2026"]
    E = {(t["arch"], "výnosy" if t["set"] == "výnosy" else "články"): t["epochs"] for t in J["folds"]}
    print("epochs as on the slide:", E == siete.EPOCHY)
    with ProcessPoolExecutor(12) as ex:
        for a, r in ex.map(job, list(siete.EPOCHY)):
            s = S[a[0] + ("" if a[1] == "výnosy" else " + P/E a krivka")]
            print(a, round(float(r["koniec zo 100"]), 1), "slide", round(100 * s["end"], 1), flush=True)
