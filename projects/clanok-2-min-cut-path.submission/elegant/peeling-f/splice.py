"""Splice the C16 proof (frag-c16-proof.tex) and the changed counts into a copy of the project folder.

  splice.py SRC_DIR DST_DIR
Copies SRC_DIR to DST_DIR (files only), replaces the proof of thm:pa-formulas by the fragment and the numbers 24/26 by
16/18 at the places listed in REPL; every replacement must match exactly once.  Prints the size changes of main.tex.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

REPL = [
    ("a down-set of this kind is described by a formula over at most 24 elements.",
     "a down-set of this kind is described by a formula over at most 16 elements."),
    ("For elements $x_1, \\dots, x_8$ and a set $S \\subseteq Q$ with $|S| \\leq 16$,",
     "For elements $x_1, \\dots, x_8$ and a set $S \\subseteq Q$ with $|S| \\leq 8$,"),
    ("An F-formula is built from at most $6 + 16 = 22$ elements and an E-formula from at most $8 + 16 = 24$ elements.",
     "An F-formula is built from at most $6 + 8 = 14$ elements and an E-formula from at most $8 + 8 = 16$ elements."),
    ("Its running time is $O(m^{26})$.", "Its running time is $O(m^{18})$."),
    ("Since each formula is built from at most 24 elements, there are $O(m^{24})$ tests",
     "Since each formula is built from at most 16 elements, there are $O(m^{16})$ tests"),
    ("in $O(n^{26})$ time.\n\\end{theorem}", "in $O(n^{18})$ time.\n\\end{theorem}"),
    ("construct a minimum cut-path in $O(n^{26})$ time", "construct a minimum cut-path in $O(n^{18})$ time"),
    ("takes $O(n^{26})$ time (\\cref{thm:pa-open-case})", "takes $O(n^{18})$ time (\\cref{thm:pa-open-case})"),
]


def main(src, dst):
    if os.path.exists(dst):
        shutil.rmtree(dst)
    os.makedirs(dst)
    for f in os.listdir(src):
        p = os.path.join(src, f)
        if os.path.isfile(p):
            shutil.copy2(p, os.path.join(dst, f))
    path = os.path.join(dst, "main.tex")
    t = open(path, encoding="utf-8").read()
    old = t
    for a, b in REPL:
        n = t.count(a)
        assert n == 1, ("replacement must match once", a[:60], n)
        t = t.replace(a, b)
    i = t.index("\\label{thm:pa-formulas}")
    j = t.index("\\begin{proof}", i)
    k = t.index("\\end{proof}", j) + len("\\end{proof}")
    assert "\\subsection{The Algorithm}" in t[k:k + 200]
    frag = open(os.path.join(HERE, "frag-c16-proof.tex"), encoding="utf-8").read().rstrip("\n")
    old_proof = t[j:k]
    t = t[:j] + frag + t[k:]
    open(path, "w", encoding="utf-8", newline="\n").write(t)
    print("proof: old %d chars, %d lines; new %d chars, %d lines" % (
        len(old_proof), old_proof.count("\n") + 1, len(frag), frag.count("\n") + 1))
    print("main.tex: old %d chars, %d lines; new %d chars, %d lines" % (
        len(old), old.count("\n"), len(t), t.count("\n")))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
