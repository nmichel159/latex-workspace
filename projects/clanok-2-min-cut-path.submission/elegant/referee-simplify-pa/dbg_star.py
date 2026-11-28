"""Debug: sizes of the (star) data on one base B instance."""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import refcheck  # noqa: E402,F401
from zz_design import BASES  # noqa: E402
from zz_core import bits  # noqa: E402

rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
base = sys.argv[2] if len(sys.argv) > 2 else "B"
for t in range(5):
    d = BASES[base](rng)
    I, P = d.build()
    if not I.p2():
        continue
    st = {}
    orig = refcheck.check
    labels = I.label_of(P)
    pos = {x: i for i, x in enumerate(P)}
    highs = [P[i] for i in range(len(P)) if labels[i] == "H"]
    lows = [P[i] for i in range(len(P)) if labels[i] == "L"]
    AP = [a for a in highs if not any(I.lt(e, a) for e in highs)]
    BP = [b for b in lows if not any(I.lt(b, f) for f in lows)]
    APm = sum(1 << a for a in AP)
    BPm = sum(1 << b for b in BP)
    ex = refcheck.check(I, P, rng, st)
    print("q", len(P) - 1, "|A_P|", len(AP), "|B_P|", len(BP), "exit", ex, {k: v for k, v in st.items() if "star" in k or "case" in k})
    nC = [bin(BPm & I.MA[a]).count("1") for a in AP]
    nCp = [bin(APm & I.MB[b]).count("1") for b in BP]
    print("  contacts per a", nC[:20])
    print("  contacts per b", nCp[:20])
