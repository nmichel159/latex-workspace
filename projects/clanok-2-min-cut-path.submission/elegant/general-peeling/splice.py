"""Copy the project files (no sub-folders) to tmp/general-peeling/ and insert the fragment before the algorithm subsection."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
SRC = os.path.join(ROOT, "projects", "clanok-2-min-cut-path")
DST = os.path.join(ROOT, "tmp", "general-peeling")
frag = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "frag-one-side.tex")
os.makedirs(DST, exist_ok=True)
for f in os.listdir(SRC):
    p = os.path.join(SRC, f)
    if os.path.isfile(p):
        shutil.copy2(p, os.path.join(DST, f))
text = open(os.path.join(SRC, "main.tex"), encoding="utf-8").read()
mark = "\\subsection{The Algorithm}"
assert text.count(mark) == 1
ins = open(frag, encoding="utf-8").read()
text = text.replace(mark, ins + "\n" + mark)
open(os.path.join(DST, "main.tex"), "w", encoding="utf-8").write(text)
print("spliced into", DST)
