"""List all working k-sets (representatives of all of Q) of a design, with the frontier walk each covers, and validate the instance
(Inst.validate, P2, P valid, P shortest by the exact solver).  Usage: list_k.py DESIGN.json [K]"""
import itertools
import json
import sys

import kh_core
from gen import Abs


def main():
    d = Abs.from_json(json.load(open(sys.argv[1], encoding="utf-8")))
    I, P = d.build()
    I.validate()
    p2 = I.p2()
    valid = I.is_valid_walk(P)
    try:
        sw = I.shortest_walk(bound=len(P) - 1, budget=10 ** 6)
        short = sw is None
    except Exception:
        short = "budget"
    T = kh_core.Tester(I)
    reps = kh_core.all_reps(T)
    k, cnt = T.least(reps, 5)
    if len(sys.argv) > 2:
        k = int(sys.argv[2])
    nm = I.name
    print("validate ok, p2", p2, "P valid", valid, "P shortest", short, "len P", len(P) - 1, "m", I.m)
    print("word", "".join(d.word), "classes", d.cls)
    print("frontier", [([nm(x) for x in B], [nm(x) for x in A]) for B, A in T.fp])
    print("reps", [nm(x) for x in reps])
    print("least k", k, "count", T.count(reps, k))
    for X in itertools.combinations(reps, k):
        wi = T.witness(X)
        if wi is not None:
            print("  ", " ".join(nm(x) for x in X), "walk", wi)


if __name__ == "__main__":
    main()
