"""Referee's own splice of sec3-v2.tex, sec4-v2.tex and prelim-v2.tex into a copy of the project folder.

Usage: python rs_splice.py TARGET_DIR
Reads main.tex of the project, never writes it. Then lists the labels that are referenced but not defined,
the labels defined twice, and the removed labels that are still referenced.
"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'clanok-2-min-cut-path'))
SOL = os.path.abspath(os.path.join(HERE, '..', 'squares'))
target = sys.argv[1]
os.makedirs(target, exist_ok=True)
for f in os.listdir(PROJ):
    p = os.path.join(PROJ, f)
    if os.path.isfile(p) and f != 'main.tex':
        shutil.copy(p, target)


def rd(p):
    with open(p, encoding='utf8') as fh:
        return fh.read()


src = rd(os.path.join(PROJ, 'main.tex'))
orig = src
s3 = src.index('\\section{NP-Completeness on Graphs of Diameter Three}')
s4 = src.index('\\section{Pairs with Cut-Value at Most Two}')
s5 = src.index('\\section{From Pairs at Distance Two to a Zigzag Problem}')
src = src[:s3] + rd(os.path.join(SOL, 'sec3-v2.tex')) + '\n' + rd(os.path.join(SOL, 'sec4-v2.tex')) + '\n' + src[s5:]

# delete the minimum-side definition and lem:zz-sides from Section 5
a = src.index('A \\emph{minimum side} is a set $A \\subseteq V$ with $u \\in A$, $v \\notin A$ and $|\\delta(A)| = c$.')
b = src.index('\\end{proof}', src.index('\\label{lem:zz-sides}')) + len('\\end{proof}')
removed5 = src[a:b]
src = src[:a] + src[b:].lstrip('\n')
# insert prelim-v2.tex after the submodularity sentence
key = 'is the submodularity of the cut function.\n'
k = src.index(key) + len(key)
src = src[:k] + '\n' + rd(os.path.join(SOL, 'prelim-v2.tex')) + src[k:]

# the seven outside sentences, as listed in the solver's report, section 5
repl = [
    ('The minimum $u$--$v$ cuts divide the graph into a chain of subgraphs, the squares (\\cref{thm:structure}).',
     'The minimum $u$--$v$ cuts are described by the strong components of the residual digraph of a flow of value two (\\cref{lem:residual,lem:layers}), and the squares are the components that no edge passes over.'),
    ('For $c(u, v) = 2$, consecutive squares are joined by two general paths, and a $u$--$v$ path $R$ follows exactly one of them.',
     'For $c(u, v) = 2$, a $u$--$v$ path $R$ contains exactly one edge of every minimum $u$--$v$ cut.'),
    ('the square decomposition of \\cref{sec:structure} is an explicit form of these representations.',
     '\\cref{sec:structure} uses the strong components of the residual digraph of a flow of value two, which are the vertices of this acyclic digraph.'),
    ('We prove its properties directly, because', 'We keep the graphs inside the components, because'),
    ('Here the decomposition is defined by the union of all minimum $u$--$v$ cuts, and every statement on it has a complete proof.',
     'Here the squares are defined by the strong components of a residual digraph, and every statement on them has a complete proof.'),
    ('the computation of the decomposition', 'the computation of the squares'),
    ('the square decomposition is defined for cut-value two only', 'the squares are defined for cut-value two only'),
]
for x, y in repl:
    assert src.count(x) == 1, x
    src = src.replace(x, y)

with open(os.path.join(target, 'main.tex'), 'w', encoding='utf8') as fh:
    fh.write(src)


def labels(s):
    body = re.sub(r'(?m)^\s*%.*$', '', s)
    defs = re.findall(r'\\label\{([^}]*)\}', body)
    refs = []
    for grp in re.findall(r'\\(?:c|C)?ref\{([^}]*)\}|\\eqref\{([^}]*)\}', body):
        for g in grp:
            if g:
                refs += [r.strip() for r in g.split(',')]
    return defs, refs


d_old, r_old = labels(orig)
d_new, r_new = labels(src)
print('old: %d chars, %d lines; new: %d chars, %d lines' % (len(orig), orig.count('\n'), len(src), src.count('\n')))
print('undefined references:', sorted(set(r_new) - set(d_new)))
print('labels defined twice:', sorted({x for x in d_new if d_new.count(x) > 1}))
print('removed labels:', sorted(set(d_old) - set(d_new)))
print('new labels:', sorted(set(d_new) - set(d_old)))
print('labels defined but never referenced (new text):', sorted(set(d_new) - set(r_new) - set(d_old)))
print('removed text of Section 5 identical to prelim-v2 apart from the noted changes:')
print(removed5)
