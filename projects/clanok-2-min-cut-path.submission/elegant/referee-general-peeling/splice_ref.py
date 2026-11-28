"""Copy the project folder to tmp/<DST> and insert a fragment before the subsection on the algorithm.

Usage: splice_ref.py [FRAGMENT [DST]]   default: the solver's fragment, tmp/referee-general-peeling
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
SRC = os.path.join(ROOT, "projects", "clanok-2-min-cut-path")
FRAG = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(os.path.join(HERE, "..", "general-peeling", "frag-one-side.tex"))
DST = os.path.join(ROOT, "tmp", sys.argv[2] if len(sys.argv) > 2 else "referee-general-peeling")
os.makedirs(DST, exist_ok=True)
for f in os.listdir(SRC):
    p = os.path.join(SRC, f)
    if os.path.isfile(p):
        shutil.copy2(p, os.path.join(DST, f))
text = open(os.path.join(SRC, "main.tex"), encoding="utf-8").read()
mark = "\\subsection{The Algorithm}"
assert text.count(mark) == 1
frag = open(FRAG, encoding="utf-8").read()
text = text.replace(mark, frag + "\n" + mark)
with open(os.path.join(DST, "main.tex"), "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("spliced", FRAG, "into", DST)
