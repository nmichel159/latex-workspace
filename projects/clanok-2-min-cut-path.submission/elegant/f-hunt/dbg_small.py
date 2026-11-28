"""Why are passed random block designs in the trivial case?  Usage: dbg_small.py SEED N"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fh_core  # noqa: E402
from fh_abs import rand_design, build_checked  # noqa: E402
from zz_proof import Walk  # noqa: E402
from gp_core import classes  # noqa: E402

seed, n = int(sys.argv[1]), int(sys.argv[2])
rng = random.Random(seed)
found = 0
while found < n:
    d = rand_design(rng, r=rng.randint(24, 36), nties=rng.randint(1, 3), block=True)
    b = build_checked(d)
    if b is None:
        continue
    found += 1
    I, P = b
    W = Walk(I, P)
    print("word", "".join(d.word), "E", len(d.E()), "F", len(d.F()), "classes E", len({d.cls[p] for p in d.E()}),
          "classes F", len({d.cls[p] for p in d.F()}), "|A_P|", len(W.A), "|B_P|", len(W.B), "clA", len(classes(I, W.A)),
          "clB", len(classes(I, W.B)), "A names", [I.names[a] for a in W.A][:10], "strict", len(d.strict))
