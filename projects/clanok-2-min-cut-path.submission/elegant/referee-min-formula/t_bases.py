"""Which planted bases of zz_design.py give a tie-free P (no two elements of A_P, or of B_P, tied); a few seeds per base, P verified shortest."""
import random
import sys
from collections import Counter

import rcheck
sys.path.insert(0, rcheck.CHECKS)
from zz_core import Budget  # noqa: E402
from zz_design import BASES  # noqa: E402


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    for base in BASES:
        if base == "all":
            continue
        st = Counter()
        for s in range(n):
            rng = random.Random(1000 + s)
            d = BASES[base](rng)
            I, P = d.build()
            if not I.p2():
                st["P2 fails"] += 1
                continue
            try:
                if I.shortest_walk(bound=len(P) - 1, budget=60000) is not None:
                    st["not shortest"] += 1
                    continue
            except Budget:
                st["budget"] += 1
                continue
            r = rcheck.check(I, P, st, "")
            st["|A_P|=%d |B_P|=%d" % (len(r["A"]), len(r["B"]))] += 1
        print(base, {k: v for k, v in sorted(st.items()) if "far pair" not in k and "|A_P| =" not in k})


if __name__ == "__main__":
    main()
