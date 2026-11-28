"""Guaranteed cover number (guar.cover_number) of the 'PEEL FAIL' matrices in a log of tstrict2.py / tmixed.py.

Usage: failcov.py LOG [KMAX=8] [MAXN=40]
Prints the distribution of the least number of elements and one witness set per matrix.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from guar import cover_number  # noqa: E402


def main():
    log = sys.argv[1]
    kmax = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    maxn = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    dist = {}
    cnt = 0
    for line in open(log, encoding="utf-8"):
        if not line.startswith("PEEL FAIL"):
            continue
        parts = line.split(" ", 4)
        n, m = int(parts[2]), int(parts[3])
        rest = parts[4]
        cell = json.loads(rest[: rest.index("]]") + 2])
        rows = [2 * i + 2 for i in range(n)]
        cols = [2 * n + 3 + 2 * j for j in range(m)]
        k, sets = cover_number(rows, cols, cell, kmax=kmax, want_sets=False)
        dist[k] = dist.get(k, 0) + 1
        if cnt < 8:
            print(n, m, "k", k, sets[:1])
        cnt += 1
        if cnt >= maxn:
            break
    print("distribution of guaranteed cover numbers:", sorted(dist.items(), key=lambda t: (t[0] is None, t[0] or 0)))


if __name__ == "__main__":
    main()
