"""Referee splice: copies the project folder to tmp/referee-simplify-pa/proj, replaces main.tex lines from
'\\subsection{Atoms and Formulas}' up to the line before '\\section{Conclusion}' by the solver's fragment (read-only), and applies
the five constant edits listed by the solver, each of which must match exactly once.  Then lists every label referenced in the
spliced main.tex that is not defined, every label defined in the old block but not in the new one, and every occurrence of the
old constants that remains.
"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
PROJ = os.path.join(ROOT, "projects", "clanok-2-min-cut-path")
OUT = os.path.join(ROOT, "tmp", "referee-simplify-pa", "proj")
FRAG = os.path.join(HERE, "..", "simplify-pa", "pa-new.tex")
if len(sys.argv) > 2:  # optional: FRAGMENT OUTDIR-NAME (under tmp/referee-simplify-pa/)
    FRAG = os.path.abspath(sys.argv[1])
    OUT = os.path.join(ROOT, "tmp", "referee-simplify-pa", sys.argv[2])

EDITS = [
    ("$O(n^{30})$ time for $n = |V|$", "$O(n^{26})$ time for $n = |V|$"),
    ("over at most $28$ elements then", "over at most $24$ elements then"),
    ("a formula over at most 28 elements.", "a formula over at most 24 elements."),
    ("takes $O(n^{30})$ time (", "takes $O(n^{26})$ time ("),
    ("The exponent $30$ comes from the $28$ elements", "The exponent $26$ comes from the $24$ elements"),
]


def labels(text):
    defined = set(re.findall(r"\\label\{([^}]*)\}", text))
    used = set()
    for grp in re.findall(r"\\(?:[cC]ref|ref|eqref|autoref|pageref)\{([^}]*)\}", text):
        used |= {x.strip() for x in grp.split(",")}
    return defined, used


def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    shutil.copytree(PROJ, OUT)
    raw = open(os.path.join(PROJ, "main.tex"), encoding="utf-8", newline="").read()
    text = raw.replace("\r\n", "\n")
    lines = text.split("\n")
    i0 = [i for i, s in enumerate(lines) if s.startswith("\\subsection{Atoms and Formulas}")]
    i1 = [i for i, s in enumerate(lines) if s.startswith("\\section{Conclusion}")]
    assert len(i0) == 1 and len(i1) == 1
    i0, i1 = i0[0], i1[0]
    old = "\n".join(lines[i0:i1])
    new = open(FRAG, encoding="utf-8").read().replace("\r\n", "\n").rstrip("\n") + "\n"
    out = "\n".join(lines[:i0]) + "\n" + new + "\n" + "\n".join(lines[i1:])
    for a, b in EDITS:
        n = out.count(a)
        print("edit count %d: %s" % (n, a))
        assert n == 1
        out = out.replace(a, b)
    with open(os.path.join(OUT, "main.tex"), "w", encoding="utf-8", newline="\n") as f:
        f.write(out)
    print("replaced lines %d-%d (1-based), old block %d chars / %d lines, new %d chars / %d lines, saved %d chars"
          % (i0 + 1, i1, len(old), old.count("\n") + 1, len(new), new.count("\n"), len(old) - len(new)))
    d_old, _ = labels(old)
    d_new, _ = labels(new)
    print("labels of the old block missing in the new:", sorted(d_old - d_new))
    print("labels new in the fragment:", sorted(d_new - d_old))
    d_all, u_all = labels(out)
    print("referenced but undefined in spliced main.tex:", sorted(u_all - d_all))
    rest = out[:out.index(new)] + out[out.index(new) + len(new):]
    _, u_rest = labels(rest)
    print("labels removed but referenced outside the fragment:", sorted((d_old - d_new) & u_rest))
    for pat in (r"n\^\{30\}", r"m\^\{30\}", r"\b28\b", r"\$30\$", r"\\EP\b", r"\\win\b"):
        hits = [ln for ln in out.split("\n") if re.search(pat, ln) and not ln.lstrip().startswith("%")]
        print("remaining %s: %d" % (pat, len(hits)), [h[:90] for h in hits][:4])


if __name__ == "__main__":
    main()
