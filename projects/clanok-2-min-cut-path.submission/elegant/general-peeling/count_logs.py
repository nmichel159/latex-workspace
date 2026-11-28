"""Sum the 'instances' counters of the last line of each log (analyses per frame) and count FAIL lines."""
import ast
import re
import sys

for path in sys.argv[1:]:
    lines = open(path, encoding="utf-8").read().splitlines()
    last = [ln for ln in lines if ln.startswith("END") or re.match(r"^\d+ s ", ln)][-1]
    items = ast.literal_eval(last[last.index("["):last.rindex("]") + 1])
    tot = sum(v for k, v in items if k.endswith("instances"))
    mins = sum(v for k, v in items if k.startswith("min(primal"))
    fails = sum(1 for ln in lines if ln.startswith("FAIL"))
    print(path, "analyses", tot, "instances with min counter", mins, "FAIL", fails, "final" if last.startswith("END") else "partial")
