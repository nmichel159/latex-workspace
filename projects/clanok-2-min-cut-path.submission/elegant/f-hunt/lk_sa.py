"""Annealing of k5-hunt (k5-hunt/sa_k5.py, imported read-only) with the atoms of the article only:
dn x, Q - up x, dn x - [x], FR(x, y), ER(x, y) (x = y allowed); no Q - (up x - [x]), no EP.

Usage: lk_sa.py ARGS OF sa_k5.py   (SEED SECONDS NMIN NMAX LOG START.json|rand[:n[:tiep]] [SHORT] [SCORE])
       lk_sa.py --count DESIGN.json [...]   least k and number of working k-sets with the article atoms
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fh_core  # noqa: E402  (paths)
import kh_core  # noqa: E402
from gen import Abs  # noqa: E402


def article_atoms(self, x):
    I = self.I
    return [I.DN[x], I.ALL & ~I.UP[x], I.DSTR[x], I.FR(x, x), I.ER(x, x)]


kh_core.Tester.single_atoms = article_atoms

if __name__ == "__main__":
    if sys.argv[1] == "--count":
        for path in sys.argv[2:]:
            o = json.load(open(path, encoding="utf-8"))
            d = Abs.from_json(o.get("design", o))
            I, P = d.build()
            T = kh_core.Tester(I)
            reps = kh_core.all_reps(T)
            print(os.path.basename(path), "p2", I.p2(), "needs", len(T.need), "reps", len(reps),
                  "least (k, working k-sets)", T.least(reps, 5), flush=True)
    else:
        import sa_k5  # noqa: E402
        sa_k5.main()
