"""Structure of a hard design: per element, the number of working 4-sets that contain it; for 4-sets that do not work, the least number
of uncovered pairs and the pairs that stay uncovered in the 4-sets that come closest.  Usage: analyze.py DESIGN.json"""
import itertools
import json
import sys
from collections import Counter

import kh_core
from gen import Abs


def main():
    d = Abs.from_json(json.load(open(sys.argv[1], encoding="utf-8")))
    I, P = d.build()
    T = kh_core.Tester(I)
    reps = kh_core.all_reps(T)
    nm = I.name
    inv = {i: lh for lh, i in T.rp.items()}
    per = Counter()
    near = Counter()
    best_unc = 99
    close = []
    for X in itertools.combinations(reps, 4):
        c = T.cover(X)
        u = min(bin(w & ~c).count("1") for w in T.need)
        if u == 0:
            for x in X:
                per[nm(x)] += 1
        else:
            if u < best_unc:
                best_unc, close = u, []
            if u == best_unc:
                close.append(X)
    print("working 4-sets per element", dict(per))
    print("least number of uncovered pairs over failing 4-sets", best_unc, "attained by", len(close), "sets")
    for X in close:
        c = T.cover(X)
        for w in T.need:
            if bin(w & ~c).count("1") == best_unc:
                for i in kh_core.bits(w & ~c):
                    near[(nm(inv[i][0]), nm(inv[i][1]))] += 1
                break
    print("pairs left uncovered by the closest failing sets", near.most_common(12))
    print("closest failing sets", [" ".join(nm(x) for x in X) for X in close[:12]])


if __name__ == "__main__":
    main()
