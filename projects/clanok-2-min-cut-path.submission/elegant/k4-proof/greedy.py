"""Greedy spoiler padding: start with all z-spoilers (pad.py, mode z), then add dual g-spoilers (GLOWS=below, the strongest
kind) one at a time, keeping one only if P stays shortest (exact solver).  Then the least separating set over core elements.
Usage: greedy.py DESIGN.json K OUT.json
"""
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["GLOWS"] = "below"
from rect import Abs  # noqa: E402
from pad import pad, separating_sets  # noqa: E402


def main():
    d = Abs.from_json(json.load(open(sys.argv[1], encoding="utf-8")))
    K = int(sys.argv[2])
    core = list(range(2, 2 + len(d.word)))
    lows = [x for x in core if d.word[x - 2] == "F"]
    highs = [x for x in core if d.word[x - 2] == "E"]
    keep = set((fp, f) for fp in lows for f in lows if fp != f)
    for ap in highs:
        for a in highs:
            if a == ap:
                continue
            trial = keep | {(ap, a)}
            I, P, _, sp = pad(d, "zg", trial)
            ok = I.p2() and I.shortest_walk(bound=len(P) - 1, budget=400000) is None
            print("g", I.name(ap), I.name(a), "kept" if ok else "rejected", flush=True)
            if ok:
                keep = trial
    I, P, _, sp = pad(d, "zg", keep)
    print("final m", I.m, "spoilers", len(sp), "p2", I.p2(), "shortest", I.shortest_walk(bound=len(P) - 1, budget=400000) is None)
    k, good = separating_sets(I, P, core, K)
    print("core elements: least k", k, "sets", len(good), [" ".join(I.name(x) for x in X) for X in good[:20]], flush=True)
    json.dump(dict(design=sys.argv[1], keep=sorted(keep), k=k), open(sys.argv[3], "w"))


if __name__ == "__main__":
    main()
