"""The hostile designs of open-cases/r7-lb (switch form) realised as ZZ instances (zzl.sw_to_zz, read-only import), then the least number of
distinct elements over all of Q (kh_core).  Usage: t_r7.py FILE.json [FILE.json ...]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OC = os.path.normpath(os.path.join(HERE, "..", "..", "open-cases"))
sys.path.insert(0, os.path.join(OC, "verify", "rv-r6-core"))
sys.path.insert(0, os.path.join(OC, "r7-lb"))

import kh_core  # noqa: E402
from zz_core import Inst  # noqa: E402
import lbcore  # noqa: E402
import zzl  # noqa: E402


def main():
    for path in sys.argv[1:]:
        name = os.path.basename(path)
        try:
            S = lbcore.load(path)[0]
            q, u, v, le, R, swi = zzl.sw_to_zz(S)[:6]
            if le is None:
                raise ValueError("no realisation (le is None)")
        except Exception as ex:
            print(name, "load/convert failed:", repr(ex)[:120], flush=True)
            continue
        up = []
        for x in range(q):
            mask = 0
            for y in range(q):
                if le[x][y]:
                    mask |= 1 << y
            up.append(mask)
        I = Inst(q, up, R, u, v)
        try:
            I.validate()
            ok = "valid"
        except Exception as ex:
            ok = "INVALID " + repr(ex)[:80]
        p2 = I.p2()
        T = kh_core.Tester(I)
        reps = kh_core.all_reps(T)
        k, cnt = T.least(reps, 5)
        print(name, "q", q, ok, "p2", p2, "frontier", len(T.need), "reps", len(reps), "least k", k, "count", cnt, flush=True)


if __name__ == "__main__":
    main()
