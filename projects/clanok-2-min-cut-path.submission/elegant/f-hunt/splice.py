"""Copy the project files (no sub-folders) to tmp/f-hunt/ and insert frag-detours.tex after the figure of the two
detours (before the subsection on atoms)."""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
SRC = os.path.join(ROOT, "projects", "clanok-2-min-cut-path")
DST = os.path.join(ROOT, "tmp", "f-hunt")
os.makedirs(DST, exist_ok=True)
for f in os.listdir(SRC):
    p = os.path.join(SRC, f)
    if os.path.isfile(p):
        shutil.copy2(p, os.path.join(DST, f))
text = open(os.path.join(SRC, "main.tex"), encoding="utf-8").read()
mark = "\\subsection{Atoms and Formulas}"
assert text.count(mark) == 1
ins = open(os.path.join(HERE, "frag-detours.tex"), encoding="utf-8").read()
text = text.replace(mark, ins + "\n" + mark)
open(os.path.join(DST, "main.tex"), "w", encoding="utf-8").write(text)
print("spliced into", DST)
