"""Copies the project folder to tmp/simplify-pa/proj and splices pa-new.tex into main.tex there.

Replaces the lines from '\\subsection{Atoms and Formulas}' up to the line before '\\section{Conclusion}' by the fragment, and applies the
one-line edits of the constants outside the fragment.  Prints character, line and word counts of the old and new text.
The project folder itself is only read.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
PROJ = os.path.join(ROOT, "projects", "clanok-2-min-cut-path")
OUT = os.path.join(ROOT, "tmp", "simplify-pa", "proj")
FRAG = os.path.join(HERE, sys.argv[1] if len(sys.argv) > 1 else "pa-new.tex")

EDITS = [
    ("in $O(n^{30})$ time for $n = |V|$", "in $O(n^{26})$ time for $n = |V|$"),
    ("A formula of unions and intersections over at most $28$ elements", "A formula of unions and intersections over at most $24$ elements"),
    ("is described by a formula over at most 28 elements.", "is described by a formula over at most 24 elements."),
    ("takes $O(n^{30})$ time (\\cref{thm:pa-open-case})", "takes $O(n^{26})$ time (\\cref{thm:pa-open-case})"),
    ("The exponent $30$ comes from the $28$ elements", "The exponent $26$ comes from the $24$ elements"),
]


def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    shutil.copytree(PROJ, OUT)
    with open(os.path.join(PROJ, "main.tex"), encoding="utf-8") as f:
        lines = f.read().split("\n")
    i0 = next(i for i, s in enumerate(lines) if s.startswith("\\subsection{Atoms and Formulas}"))
    i1 = next(i for i, s in enumerate(lines) if s.startswith("\\section{Conclusion}"))
    old = "\n".join(lines[i0:i1])
    with open(FRAG, encoding="utf-8") as f:
        new = f.read().rstrip("\n") + "\n"
    text = "\n".join(lines[:i0]) + "\n" + new + "\n" + "\n".join(lines[i1:])
    for a, b in EDITS:
        n = text.count(a)
        if n != 1:
            print("EDIT NOT APPLIED (count %d): %s" % (n, a))
        text = text.replace(a, b)
    with open(os.path.join(OUT, "main.tex"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    s0 = "\n".join(lines[lines.index("\\label{sec:pa-polynomial}") - 1:i1])
    print("old replaced block: lines %d-%d, %d chars, %d lines" % (i0 + 1, i1, len(old), old.count("\n") + 1))
    print("new fragment: %d chars, %d lines" % (len(new), new.count("\n")))
    print("old Section 6: %d chars" % len(s0))
    print("saved: %d chars" % (len(old) - len(new)))


if __name__ == "__main__":
    main()
