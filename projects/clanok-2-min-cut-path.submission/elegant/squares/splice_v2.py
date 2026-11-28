"""Build a trial copy of main.tex with sec3-v2.tex, sec4-v2.tex and prelim-v2.tex, in a scratch folder argv[1].

Usage: splice_v2.py TARGET [--only3 | --only4]
Reads projects/clanok-2-min-cut-path/main.tex, never writes to it. Places are found by text, not by line numbers.
--only3: only Section 3 and the move of the minimum sides (Section 3 uses the term).
--only4: only Section 4, the move and the sentences outside Section 4 that name its notions.
Prints the character and line counts of the old and new text of each replaced part.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'clanok-2-min-cut-path'))
target = sys.argv[1]
only3 = '--only3' in sys.argv
only4 = '--only4' in sys.argv
os.makedirs(target, exist_ok=True)
for f in os.listdir(ROOT):
    if os.path.isfile(os.path.join(ROOT, f)) and f != 'main.tex':
        shutil.copy(os.path.join(ROOT, f), target)


def rd(name):
    with open(os.path.join(HERE, name), encoding='utf8') as fh:
        return fh.read()


with open(os.path.join(ROOT, 'main.tex'), encoding='utf8') as fh:
    src = fh.read()
old_total = (len(src), src.count('\n'))
S3 = '\\section{NP-Completeness on Graphs of Diameter Three}'
S4 = '\\section{Pairs with Cut-Value at Most Two}'
S5 = '\\section{From Pairs at Distance Two to a Zigzag Problem}'


def replace_between(s, a, b, new, name):
    i = s.index(a)
    j = s.index(b, i)
    old = s[i:j]
    print('%-10s old %6d chars %4d lines   new %6d chars %4d lines   saved %6d chars %4d lines'
          % (name, len(old), old.count('\n'), len(new), new.count('\n'), len(old) - len(new),
             old.count('\n') - new.count('\n')))
    return s[:i] + new + s[j:]


if not only4:
    src = replace_between(src, S3, S4, rd('sec3-v2.tex') + '\n', 'Section 3')
if not only3:
    src = replace_between(src, S4, S5, rd('sec4-v2.tex') + '\n', 'Section 4')

# move: minimum sides and lem:zz-sides from Section 5 to the Preliminaries
a = ('A \\emph{minimum side} is a set $A \\subseteq V$ with $u \\in A$, $v \\notin A$ and $|\\delta(A)| = c$.\n'
     'By \\cref{lem:minimum-cuts}, the minimum $u$--$v$ cuts are exactly the sets $\\delta(A)$ for the minimum sides $A$.\n'
     '\n')
i = src.index(a)
j = src.index('\\end{proof}\n', src.index('\\label{lem:zz-sides}')) + len('\\end{proof}\n\n')
moved_old = src[i:j]
src = src[:i] + src[j:]
key = ('The inequality $|\\delta(A \\cap B)| + |\\delta(A \\cup B)| \\leq |\\delta(A)| + |\\delta(B)|$'
       ' is the submodularity of the cut function.\n\n')
assert key in src
prelim = rd('prelim-v2.tex')
src = src.replace(key, key + prelim + '\n')
print('%-10s old %6d chars %4d lines   new %6d chars %4d lines   (moved from Section 5 to Section 2)'
      % ('move', len(moved_old), moved_old.count('\n'), len(prelim) + 1, prelim.count('\n') + 1))

# sentences outside Sections 3 and 4 that name notions of the old Section 4
repl = [
    ('The minimum $u$--$v$ cuts divide the graph into a chain of subgraphs, the squares (\\cref{thm:structure}).\n',
     'The minimum $u$--$v$ cuts are described by the strong components of the residual digraph of a flow of value two (\\cref{lem:residual,lem:layers}), and the squares are the components that no edge passes over.\n'),
    ('For $c(u, v) = 2$, consecutive squares are joined by two general paths, and a $u$--$v$ path $R$ follows exactly one of them.\n',
     'For $c(u, v) = 2$, a $u$--$v$ path $R$ contains exactly one edge of every minimum $u$--$v$ cut.\n'),
    ('For a pair with $c(u, v) = 2$, the square decomposition of \\cref{sec:structure} is an explicit form of these representations.\n',
     'For a pair with $c(u, v) = 2$, \\cref{sec:structure} uses the strong components of the residual digraph of a flow of value two, which are the vertices of this acyclic digraph.\n'),
    ('We prove its properties directly, because \\cref{sec:separating,sec:algorithm} use the terminals',
     'We keep the graphs inside the components, because \\cref{sec:separating,sec:algorithm} use the terminals'),
    ('Here the decomposition is defined by the union of all minimum $u$--$v$ cuts, and every statement on it has a complete proof.\n',
     'Here the squares are defined by the strong components of a residual digraph, and every statement on them has a complete proof.\n'),
    ('the linear running time that includes the computation of the decomposition',
     'the linear running time that includes the computation of the squares'),
    ('and the square decomposition is defined for cut-value two only.',
     'and the squares are defined for cut-value two only.'),
]
if not only3:
    for x, y in repl:
        assert src.count(x) == 1, x
        src = src.replace(x, y)
        print('%-10s %+d chars' % ('sentence', len(y) - len(x)))

with open(os.path.join(target, 'main.tex'), 'w', encoding='utf8') as fh:
    fh.write(src)
print('main.tex old %d chars %d lines, new %d chars %d lines, saved %d chars %d lines'
      % (old_total[0], old_total[1], len(src), src.count('\n'), old_total[0] - len(src), old_total[1] - src.count('\n')))
print('written', os.path.join(target, 'main.tex'))
