"""Test of Lemma 8 (two paths) of k4-proof.md, Section 13, with the tie version of 13.1.

predict(I, P) -> None, or a description of a configuration of Lemma 8 whose bound fails (then P is NOT shortest).
The search is partial but sound: for each pair of rows b, b' and columns a, a' with disjoint segments it takes a shortest
upper path, then a shortest lower path that respects (iii) and (iv) against it, and the same in the other order.
Modes:
  t8.py files F1.json F2.json ...         saved designs (P is claimed shortest: any prediction refutes the lemma)
  t8.py rand SEED SECONDS LOG             random designs of gen.rand_abs (mixed words, strict cells, ties):
                                          a prediction must come with 'not shortest' (exact solver)
"""
import json
import os
import random
import sys
import time
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rect import load  # noqa: E402  (also puts min-formula and checks on sys.path)
from gen import rand_abs  # noqa: E402
from zz_core import bits  # noqa: E402
from zz_proof import Walk  # noqa: E402


def _path(src, dst, nodes, isB, meet, forbid):
    """Shortest list of inner nodes x_1..x_r (r >= 1) with src, x_1, ..., x_r, dst consecutive meeting (meet(x, y)),
    no two consecutive in B (src, dst are in the same part); nodes: allowed inner nodes; forbid: set of excluded nodes."""
    # src and dst lie in the part where two consecutive are forbidden for the upper path (B) - caller passes isB
    start = [x for x in nodes if x not in forbid and meet(src, x) and not (isB(src) and isB(x))]
    par = {x: None for x in start}
    dq = deque(start)
    while dq:
        x = dq.popleft()
        if meet(x, dst) and not (isB(x) and isB(dst)):
            out = []
            while x is not None:
                out.append(x)
                x = par[x]
            return out[::-1]
        for y in nodes:
            if y in par or y in forbid:
                continue
            if isB(x) and isB(y):
                continue
            if meet(x, y):
                par[y] = x
                dq.append(y)
    return None


def predict(I, P):
    W = Walk(I, P)
    A, B = list(W.A), list(W.B)
    Aset, Bset = set(A), set(B)
    pos = W.pos
    PosA = {x: W.Pos(x) for x in A}
    PosB = {x: W.Pos(x) for x in B}
    cl = {x: I.CL[x] for x in A + B}
    mA = lambda x, y: bool(I.MA[x] >> y & 1)
    mB = lambda x, y: bool(I.MB[x] >> y & 1)
    inB = lambda x: x in Bset
    inA = lambda x: x in Aset
    for i1 in range(len(B)):
        for i2 in range(i1 + 1, len(B)):
            b, b2 = B[i1], B[i2]
            lo1, hi1 = sorted((pos[b], pos[b2]))
            for j1 in range(len(A)):
                for j2 in range(j1 + 1, len(A)):
                    a, a2 = A[j1], A[j2]
                    lo2, hi2 = sorted((pos[a], pos[a2]))
                    if not (hi1 < lo2 or hi2 < lo1):
                        continue
                    span = (hi1 - lo1) + (hi2 - lo2)
                    if span <= 8:
                        continue
                    upnodes = [x for x in A if all(lo2 < p < hi2 for p in PosA[x])] + B
                    lonodes = [t for t in B if all(lo1 < p < hi1 for p in PosB[t])] + A
                    for order in (0, 1):
                        if order == 0:
                            up = _path(b, b2, upnodes, inB, mA, set())
                            if up is None:
                                continue
                            forb = set()
                            for t in lonodes:
                                for x in up:
                                    if cl[t] >> x & 1 or (inB(t) and inA(x) and I.lt(t, x)):
                                        forb.add(t)
                            lo = _path(a, a2, lonodes, inA, mB, forb)
                        else:
                            lo = _path(a, a2, lonodes, inA, mB, set())
                            if lo is None:
                                continue
                            forb = set()
                            for x in upnodes:
                                for t in lo:
                                    if cl[t] >> x & 1 or (inB(t) and inA(x) and I.lt(t, x)):
                                        forb.add(x)
                            up = _path(b, b2, upnodes, inB, mA, forb)
                        if up is None or lo is None:
                            continue
                        if 2 * (len(up) + 1) + 2 * (len(lo) + 1) < span:
                            nm = I.name
                            return dict(b=nm(b), b2=nm(b2), a=nm(a), a2=nm(a2), up=[nm(x) for x in up],
                                        lo=[nm(x) for x in lo], span=span,
                                        rows_in_up=sum(inB(x) for x in up), cols_in_lo=sum(inA(x) for x in lo))
    return None


def main():
    if sys.argv[1] == "files":
        for path in sys.argv[2:]:
            d, I, P = load(path)
            W = Walk(I, P)
            ties = sum(1 for x in list(W.A) + list(W.B) if len(W.Pos(x)) > 1)
            r = predict(I, P)
            print(path, "word", "".join(d.word), "tied A/B elements", ties, "prediction", r)
        return
    seed, secs, log = int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    rng = random.Random(seed)
    f = open(log, "w", encoding="utf-8")
    st = {}
    t0 = time.time()
    while time.time() - t0 < secs:
        d = rand_abs(rng, r=rng.randint(8, 14), pstrict=rng.uniform(0, 0.4), pA=rng.uniform(0.3, 0.7))
        if rng.random() < 0.3:
            Es, Fs = d.E(), d.F()
            grp = Es if rng.random() < 0.5 else Fs
            if len(grp) >= 2:
                p, q = rng.sample(grp, 2)
                d.tie(p, q)
        try:
            I, P = d.build()
            if not I.p2() or not I.is_valid_walk(P, I.label_of(P)):
                st["skip"] = st.get("skip", 0) + 1
                continue
            r = predict(I, P)
        except Exception as ex:  # noqa: BLE001
            st["err"] = st.get("err", 0) + 1
            if st["err"] <= 2:
                print("error", repr(ex), file=f, flush=True)
            continue
        Wsh = I.shortest_walk(bound=len(P) - 1, budget=200000)
        key = ("pred" if r else "nopred") + "/" + ("short" if Wsh is None else "notshort")
        if r and r["rows_in_up"] + r["cols_in_lo"] > 0:
            key += "/mixedpath"
        st[key] = st.get(key, 0) + 1
        if r and Wsh is None:
            print("LEMMA 8 REFUTED?", json.dumps(d.to_json()), r, file=f, flush=True)
    print("%.0f s stats %s" % (time.time() - t0, sorted(st.items())), file=f, flush=True)


if __name__ == "__main__":
    main()
