"""Copy the project folder to the scratch build folder and apply the proposed replacements (exact old -> new)."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, "..", "..", "..", "clanok-2-min-cut-path"))
DST = sys.argv[1]

REPL = [
    ("Two far-apart members of $A_P$, or of $B_P$, determine a down-set that separates all but few pairs, because an element that met two far-apart members would shorten $P$.\n",
     "Two far-apart members of $A_P$ determine a down-set that contains no high of $P$ and every element of $B_P$ that meets neither member above, because an element that lies above a high and meets both members below would give a shorter walk (\\cref{lem:pa-one,lem:pa-atoms}).\n"
     "The dual statement holds for $B_P$.\n"),
    ("A formula of unions and intersections over at most $24$ elements then gives a down-set that contains the solution (\\cref{thm:pa-formulas}), and the algorithm tries all such formulas.\n",
     "A formula over at most $24$ elements, built from such down-sets by unions, intersections and differences, then gives a down-set that contains the lows of $P$ and none of its highs (\\cref{thm:pa-formulas}), and the algorithm tries all such formulas.\n"),
    ("For a subgraph $H$ of $G$ and a set $M \\subseteq E$, the graph $H \\setminus M$ is obtained from $H$ by removing the edges of $M$.\n",
     "For a subgraph $G'$ of $G$ and a set $M \\subseteq E$, the graph $G' \\setminus M$ is obtained from $G'$ by removing the edges of $M$.\n"),
    ("Distances and cut-values in a subgraph $H$ are written $d_H$ and $c_H$.\n", ""),
    ("Let $Q$ be a $u$--$v$ path of $G \\setminus R$ and let $X_j$ be a square.\n",
     "Let $R'$ be a $u$--$v$ path of $G \\setminus R$ and let $X_j$ be a square.\n"),
    ("By~\\eqref{eq:crossing}, $Q$ contains $s_{j-1}$",
     "By~\\eqref{eq:crossing}, $R'$ contains $s_{j-1}$"),
    ("where \\cref{lem:pa-two} gives a separation property $(\\star)$ and at most two more far pairs finish the proof.\n",
     "where \\cref{lem:pa-two} gives a separation property $(\\star)$, and one more far pair in $A_P$ and two in $B_P$ finish the proof.\n"),
]

if os.path.exists(DST):
    shutil.rmtree(DST)
shutil.copytree(SRC, DST)
p = os.path.join(DST, "main.tex")
s = open(p, encoding="utf-8").read()
for old, new in REPL:
    n = s.count(old)
    if n != 1:
        sys.exit("old text found %d times: %r" % (n, old[:60]))
    s = s.replace(old, new)
open(p, "w", encoding="utf-8", newline="").write(s)
print("applied", len(REPL))
