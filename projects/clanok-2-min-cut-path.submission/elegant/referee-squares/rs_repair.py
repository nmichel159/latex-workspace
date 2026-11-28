"""Apply repairs.tex (R1, R2) to a spliced copy made by rs_splice.py.

Usage: python rs_repair.py SPLICED_DIR TARGET_DIR
"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
src_dir, target = sys.argv[1], sys.argv[2]
os.makedirs(target, exist_ok=True)
for f in os.listdir(src_dir):
    p = os.path.join(src_dir, f)
    if os.path.isfile(p) and (f.endswith(('.cls', '.bst', '.bib', '.pdf')) and f != 'main.pdf'):
        shutil.copy(p, target)
with open(os.path.join(src_dir, 'main.tex'), encoding='utf8') as fh:
    s = fh.read()
with open(os.path.join(HERE, 'repairs.tex'), encoding='utf8') as fh:
    rep = fh.read()
r1 = rep[rep.index('\\begin{lemma}'):rep.index('% End of repair R1.')]
r2 = rep[rep.index('(c) By'):rep.index('% End of repair R2.')]

a = s.index('\\begin{lemma}\n\\label{lem:terminals}')
b = s.index('\\end{proof}\n', a) + len('\\end{proof}\n')
s = s[:a] + r1 + s[b:]

c0 = s.index('(c) By \\cref{lem:basic-bounds}')
old2 = s[c0:s.index('If $d(u, v) = 2$, then $\\cp(u, v) \\in', c0)]
assert old2.count('\n') == 2, old2
s = s.replace(old2, r2)
with open(os.path.join(target, 'main.tex'), 'w', encoding='utf8') as fh:
    fh.write(s)
print('R1 old/new chars', b - a, len(r1), ' R2 old/new chars', len(old2), len(r2))
assert re.search('applied to', s)
