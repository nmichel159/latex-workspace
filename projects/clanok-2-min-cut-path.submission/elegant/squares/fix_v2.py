"""One-off text fixes of sec4-v2.tex found by check-text.ps1 (tilde before eqref, a long sentence)."""
import os
import re

p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sec4-v2.tex')
with open(p, encoding='utf8') as fh:
    s = fh.read()
s, k = re.subn(r'([Bb]y) \\eqref', r'\1~\\eqref', s)
print('eqref fixed', k)
a = ('A \\emph{flow of value two} is a set $H$ of edges of $G$, each with one end called its \\emph{tail} and the other end'
     ' called its \\emph{head}, such that the number of edges of $H$ with the tail $x$ minus the number of edges of $H$'
     ' with the head $x$ is $2$ for $x = u$, $-2$ for $x = v$ and $0$ for every other vertex $x$.\n')
b = ('A \\emph{flow of value two} is a set $H$ of edges of $G$, each with one end called its \\emph{tail} and the other end'
     ' called its \\emph{head}, with the following property.\n'
     'The number of edges of $H$ with the tail $x$ minus the number of edges of $H$ with the head $x$'
     ' is $2$ for $x = u$, $-2$ for $x = v$ and $0$ for every other vertex $x$.\n')
assert s.count(a) == 1
s = s.replace(a, b)
with open(p, 'w', encoding='utf8') as fh:
    fh.write(s)
