# Referee report on the solver "squares" (2026-11-07)

Referee: referee-squares. Stance: adversarial. Status: DONE (verdicts in Section 7). Reviewed files were re-hashed at
the end: unchanged.

## 0. Files reviewed (SHA-256 at start)

```
1b92cc0810ea6e1dd2dbf9c51785be53ffab7fa9e83a70f3b0e3f0680e05e036  squares.md
a6d54dc26b448dd147aba8c931d9e8bdf01da3de89a9e38c6338cf743c432340  squares/core.py
8003793cc56b3e7f482dea1ed1c121a1685cfcb2b64b18effaf1abc2a570296e  squares/fix_v2.py
e782e422594da3d08bf91a1cb7cb0c2f4da579b492f4b7218e3ed32de3ea4fa7  squares/mut_check.py
26f319a59c043adfb6f87f85b238aa678affe87c7332e6a092d90e1c1224722d  squares/prelim-v2.tex
8e68f9b5849e9b5b049e5dffac916fdaeb579bb2c42fe03d680327f8e2f014b1  squares/run_compare.py
691e4e8f144e2b79257bb5c668d41f43867ad28b28f1debfbe7e2f7bdd7ea034  squares/run_hardness.py
6baffa730838167a2774b7862c18cd4e5ad739d7f89c9fe63d91ca5facfaad7a  squares/run_lemmas.py
f2e67f72aed893ecd183dea40d40892b45e88fd1392c87983ac6b73086e48c33  squares/run_v2.py
d52f3e4fce35afd5e9cf7a93e733aa7686a38c1cd795c53e2ffed96576ffa001  squares/sec3-new.tex
2de947952910b0cabc5a07dc4ddd64e6b9646f072692c3fe6ab62cae6fd9dd07  squares/sec3-v2.tex
a00b8e0dd5e25a1fa4eec226229743362017dceb36e357d157f0ff5803c56353  squares/sec4-new.tex
6953242b0129e4f10f0413ee7143a69d159af2fc94bd3036555b4e7e0abceee3  squares/sec4-v2.tex
e3ea9a05c87d7d96a4d66ef7978c18faf2e11a2259d78f6c3e3dbf1d1570f936  squares/splice.py
f06a2266195801ae1ee75cbec8ade669bb37770a6ec06ef8133c913ea8f46b32  squares/splice_v2.py
4694ddcf22ed00b4aa604bf3d394db1f7f95d536cec28662121d9965e80ef7bd  squares/logs/compare-11.log
6cb155acc0e41026adb0ff39879c410e9ac90b24f5bed15d87a8acaa2cea1534  squares/logs/compare-12.log
cdd372630b103460c40876e69613fd133a9e1c70fc52c6c75ac130a6ffa4f423  squares/logs/hardness-31.log
3a331729ecf7e7b2887a7e6a7a9142e31e877db290b017f8f0a0c942b030009a  squares/logs/lemmas-13.log
166fec3911fee7458aa82cd4b7cddd28ee7c48db6c1f748c4333e62094ddd581  squares/logs/v2-21.log
67519c535bceaf567293e2d8ee62e11fbcd48a78dcf7fb29fd8813859474acd5  ../clanok-2-min-cut-path/main.tex (reference, not edited)
```

The fragments refereed are sec4-v2.tex, sec3-v2.tex and prelim-v2.tex (the v2 versions); sec3-new/sec4-new are superseded.

## 1. State log

- Started: hashes recorded, folder referee-squares/ created.
- Read squares.md, sec4-v2.tex, sec3-v2.tex, prelim-v2.tex, splice_v2.py and the replaced parts of main.tex
  (lines 272-453, 453-656, 657-1199, 1286-1311, 140-271, 1428-1436, 1869-1886). Paper check of every proof done
  (Section 2 below). Next: own test programs (Section 3), splice and compile (Section 4).

- 22:38 own programs referee-squares/rs_core.py, rs4.py written (Write tool; one small Python patch was applied
  by a heredoc without backslashes, then Edit only). Worked example of sec4-v2 reproduced exactly. Background
  runs (Git Bash PIDs 1063/1070 -> python 1073; 1085/1090 -> python 1094): exhaustive n = 6 then general chains;
  20,000 mixed instances then DC chains. Logs in referee-squares/logs/.

- 22:41 rs3.py (Section 3) written and run: 300 formulas PASS, all mutants caught. rs_splice.py (own splice)
  gives a main.tex byte-identical to the solver's splice_v2.py output; compiled in tmp/referee-squares/v2 with
  latexmk from PowerShell (pdflatex --miktex-disable-installer): 32 pages (base copy: 37), no LaTeX warning, no
  undefined reference, no overfull box, no "??" in the PDF text. Exhaustive n = 6: PASS (log rs4-exh6.log).

- 2026-11-08 15:20: rs4 mix (20,000 instances) PASS; rs3 3,000 formulas PASS (logs rs4-mix.log, rs3-3000.log).
  The general-chain run (python PID 1197) was stopped by PID (kill 1197) to keep at most two processes; the
  DC-chain run (python PID 1536) produced no progress line after many hours and is stopped by PID next; both are
  rerun with a smaller size bound.
- 15:22 rerun: python PID 795 (DC chains, 600, seed 43) and PID 799 (general chains, 400, seed 44), graphs with at
  most 24 vertices, all-path enumeration only up to 12 vertices. repairs.tex (R1, R2) written, applied by
  rs_repair.py in tmp/referee-squares/v2r and compiled: 32 pages, clean log.

## 2. Paper check (first pass, before tests)

Section 4 (sec4-v2.tex): every step re-derived; no mathematical error found so far. Points:
- eq:closed / lem:residual: correct (|delta(A)| = (h+2) + h + g).
- lem:layers (i): correct; uses eq:balance with a positive left side. (ii): correct.
- def:squares: I proved independently that the definition does not depend on the admissible numbering nor on
  H: for 0 < j < t the layer X_j is a square iff exactly two edges between layers have their head in X_j, and the
  layers are exactly the classes of "no minimum side separates" (two layers X_i, X_j, i < j, are separated by the
  minimum side A_i). The layers are the pieces of G - F (F = edges between layers = union of all minimum cuts),
  and the squares coincide with the article's. The fragment does not state this independence; it is not needed for
  any proof (every statement is proved for an arbitrary H and an arbitrary admissible numbering).
- lem:criterion: correct, both directions, including j = 0 and j = t.
- thm:characterization: correct.
- lem:terminals: correct (k >= 1 because x, resp. y, is an end of an edge of the cut; k <= 1 by lem:zz-sides(b)).
  Weaker than thm:structure(v) (only entry vs. exit), but only entry-vs-exit is used (cor:two-edges, thm:linear-time,
  conclusion item 2).
- thm:linear-time: correct; Tarjan order, one-pass rule, at most four edges at a square all check.
- Small repairs proposed so far: (R1) lem:terminals and cor:two-edges lie in sec:algorithm, outside the standing
  assumption "c(u,v) = 2" of sec:structure/sec:separating; lem:terminals should begin "Let c(u, v) = 2" (as the old
  lem:residual did).
Section 3 (sec3-v2.tex): every step re-derived; correct. Small repair: (R2) cor:dt-consequences(c) drops "the
values c(u,v) and d(u,v) are computed in polynomial time"; the coNP verifier needs the threshold c + d - 2, so the
clause should stay.

## 3. Proof check in detail (adversarial; every hypothesis of the cited lemmas checked)

### 3.1 Preliminaries move (prelim-v2.tex)

Diffed against main.tex lines 1290-1311 (rs_splice.py prints the removed text). Three changes, all harmless:
`= c` -> `= c(u, v)` in the definition (needed, `c` is not defined in the Preliminaries; the solver's report lists
only the other two), "and distinct minimum sides give distinct cuts" (true by the uniqueness part of
lem:minimum-cuts), and "Let $c = c(u, v)$." in the proof. The proof of lem:zz-sides uses only lem:uncrossing and
`u, v notin Y`; it never uses the open-case assumption, so it is valid in the Preliminaries. Section 5 keeps line
1289 ("... and $c = c(u, v)$"), and every later use of "minimum side" has the same meaning.

### 3.2 Section 4

- eq:balance: summing the vertex balances over Z; correct.
- eq:closed: the arcs leaving Z are one arc per edge of delta(Z) - H and the reversed arc of each H-edge entering Z;
  correct.
- lem:residual: h edges of H enter A, h + 2 leave (eq:balance), so |delta(A)| = 2 + 2h + g; minimum iff h = g = 0
  iff closed (eq:closed). Uses c(u,v) = 2 (standing assumption). Correct for every flow H, also with cycles.
- Numbering: "no arc from X_i to X_j if i < j" makes every A_j closed. Correct.
- lem:layers (i): a directed u-v path would leave a minimum side, so t >= 1; A_0 and A_{t-1} are closed, nonempty,
  not V; eq:closed + nonempty boundary + eq:balance give u in, v out; then every A_j (0 <= j < t) is closed with u in
  and v out, hence a minimum side. (ii): a directed path inside a strong component stays in it; a directed path from
  inside a minimum side to outside has a leaving arc. Correct.
- def:squares and the paragraph after it: for a square, an edge of delta(A_{j-1}) not in delta(A_j) has its tail in
  A_{j-1} subset A_j, hence its head in A_j - A_{j-1} = X_j; symmetric for the tails of delta(A_j). Correct.
  Independence (my proof, not in the fragment): every edge between layers lies in delta(A_i) for i = its smaller
  layer index, so it is in H and its tail is in the smaller layer under every admissible numbering; the edges with
  head in X_j are exactly the edges of delta(A_{j-1}) not in delta(A_j); so for 0 < j < t, X_j is a square iff
  exactly two edges enter X_j, which does not depend on the numbering. Two different layers X_i, X_j (i < j) are
  separated by the minimum side A_i, and lem:layers(ii) shows that no minimum side separates a layer, so the
  layers are the classes of "not separated by a minimum side" and do not depend on H. With F = union of all
  minimum cuts = edges between layers, the pieces of G - F are the layers and the article's squares (pieces with u,
  with v, or entered by two F-edges) are exactly the new squares. Tested (T3 below).
- eq:crossing and the trace: correct (R meets each 2-edge minimum cut in an odd number, so exactly one, edge).
  For a square, r_{j-1} != r_j and the head of r_{j-1} lies in X_j, so the trace is nonempty.
- lem:criterion. Forward: Q in G - R contains s_{j-1} (j >= 1) and s_j (j < t); for a square these lie only in their
  own cut, so Q's vertices in X_j run from alpha_j to beta_j inside G[X_j] - R. Converse: choice of j gives alpha in
  Z (tail of s_{j-1} in Z, s_{j-1} not on R), beta not in Z (choice of j, or beta = v); s_{j-1} != s_j; an s-edge in
  both cuts would equal the other s-edge; so alpha, beta in X_j; G[X_j] connected forces an R-edge in X_j, hence
  r_{j-1} != r_j; the four edges are distinct, X_j is a square. Boundary cases j = 0, j = t checked. Correct.
- thm:characterization. Forward: correct (R shortest gives (i); edges of R inside X_j are the trace edges, so
  G[X_j] - R = G[X_j] - p). Converse: the walk R_x p R_y of length d(u,v) is a path; R's vertices in X are
  consecutive, so the trace contains p; if alpha != alpha_j then alpha = x_j and x = alpha_j and the trace from x_j to
  x avoids p; same at the exit; (ii) separates alpha_j from beta_j in G[X] - p, hence in G[X] - R; lem:criterion and
  lem:basic-bounds finish. Correct.
- lem:terminals. Both cases checked; the number k of lem:zz-sides(b) is >= 1 because x (resp. y) is an end of an
  edge of delta(A_{j-1}) (resp. delta(A_j)), so k = 1; A_{j-1} cup Y contains x, not y (y in X_j, y notin Y);
  A_j - Y contains x (x in X_j subset A_j, x notin Y), not y. Uses c(u,v) = 2 for "B or V - B is a minimum side"
  (|delta(B)| <= 2 and delta(B) a u-v cut). Correct; R1 makes the hypothesis c(u,v) = 2 explicit (the lemma is in
  sec:algorithm, outside the standing assumption) and writes "k = 1" (repairs.tex).
  The old thm:structure(v) also covered two entering terminals; nothing outside Section 4 uses that case (grep of
  thm:structure: line 203 only, which is replaced). For information: on all tested instances two distinct entering
  terminals also had c >= 3 (counter "info entry-entry pairs", no exception).
- cor:two-edges: p with (i) is a shortest x-y path (remark after the theorem); x = y gives 0; x != y gives
  c(x,y) >= 3, so d(x,y) <= 2 in DC. Correct. The dropped first sentence of the old corollary ("every shortest u-v
  path has at most two edges in every square") follows because the trace of a shortest path satisfies (i) (proof of
  thm:characterization); the introduction (line 232) still states it with \cref{cor:two-edges}; acceptable.
- thm:linear-time: H read off the Ford-Fulkerson net flow is a flow of value two in the sense of the fragment
  (net flow per edge in {-1,0,1}); Tarjan outputs a component after every component it reaches, which is the
  required numbering; the one-pass rule is correct (an edge between X_i and X_i', i < i', lies in delta(A_j) exactly
  for i <= j < i' and its tail is in X_i); exits of a square are the edges whose smaller-index end is in it;
  |delta(X_j)| <= 4; C = delta(X_0) = delta(A_0) is a minimum cut. Correctness paragraphs unchanged in substance.
  Running time O(|V| + |E|) is worst case on every connected input (no promise); the promise G in DC is used only
  for "the second outcome does not occur", and outside DC the second outcome carries a certificate.
- cor:class-pairs: unchanged, correct.
- ex:worked: reproduced by program (layers {u},{1,2,3},{4},{5},{6,7},{8},{v}, numbering unique; squares S_1..S_4 as
  stated; cp = 5 by brute force; u,1,3,6,7,v is a cut-path; in G_1' the only paths with (i) and an edge are 13, 23,
  67 and cp = 6 by brute force). The figure worked-example.pdf (rendered) draws all edges between layers as blue
  arrows and the links as ellipses, which matches the new caption.

### 3.3 Section 3

- def:dt-graph: N = c_0 + 2 = m + 3 + 2L > m + 3, so the named vertices fit; positive/negative kept (needed by
  rem:zz-no-p2, line 1435). Connectivity: every occurrence vertex has neighbours in both cliques and L >= 1. Correct.
- lem:dt-cuts (merged with lem:dt-forcing): boundary formula c_0 + k(A) for K^u subset A subset V - K^v; clique
  argument with N - 1 = c_0 + 1 edge-disjoint paths; c(u,v) <= c_0 from K^u, >= c_0 from any minimum side; minimum
  sides = sets with k(A) = 0 = the sets A_tau; distinct because every O_i is nonempty. Correct.
- lem:dt-cut-graphs: edge list of H_tau checked case by case (positive/negative x true/false); T_k neighbourhoods;
  W has no leaving edge of H_tau when C_k has no true occurrence vertex; u in W, v = v_m notin W. Correct.
- thm:dt-hardness: NP membership; reduction via the prelim sentence "minimum cuts = delta(minimum sides)"; distances:
  u_0 v_m not adjacent (only rung at u_0 is u_0 v_0, m >= 1), u, u_m, v; the three cases (both outside K^v, both
  outside K^u, one in each clique) cover all pairs; N(w_1) in K^u or positive, N(z_1) in K^v or negative, disjoint,
  so d(w_1,z_1) = 3. Correct.
- cor:dt-consequences: (a), (b) correct; (c) needs R2 (polynomial computation of the threshold c + d - 2), else
  correct.
- rem:dt-not-in-dc: the proof of lem:dt-cuts with w_1, z_1 in place of u, v gives c(w_1,z_1) = c_0 >= 4
  (m >= 1, L >= 1). Correct. rem:dt-bounded-cut-value unchanged; rem:dt-shifted-class correct.

### 3.4 Text outside Sections 3-4 and labels

My own splice (rs_splice.py) of the three fragments and the seven sentence replacements of the solver's report
gives a main.tex byte-identical to the solver's splice_v2.py. Labels: no undefined reference, no label defined
twice, every new label is referenced. Removed labels: def:decomposition, def:pieces, ex:criterion, ex:decomposition,
ex:two-edges, fig:decomposition-example, fig:square-decomposition, lem:degrees, lem:dt-forcing, lem:orientation,
lem:pieces, line:paths, line:residual, thm:structure (none referenced any more). The bibliography (35 bibitem lines
in main.bbl) is unchanged. square-decomposition.pdf and decomposition-example.pdf become unused and must be retired
from the project folder before packaging.
Cosmetic, not a defect: (C1) replacement 3 (line 250) ends "which are the vertices of this acyclic digraph", but
the two cactus sentences (lines 248-249) stand between it and the strip of line 247; "of the acyclic digraph of
Picard and Queyranne" would be unambiguous. (C2) line 266 still says the thesis contains "the notion of a general
path", which the article no longer defines; true as a statement about the thesis. (C3) line 839 keeps the label
line:pieces for a line that computes layers (invisible).

## 4. Tests (own programs, not the solver's)

Programs in referee-squares/: rs_core.py (graphs, brute-force cut values over all vertex sets for n <= 12,
truncated augmenting paths above, own Ford-Fulkerson with random search order, flows changed along random residual
cycles, strong components by reachability, own Tarjan, random admissible numberings), rs4.py (Section 4),
rs3.py (Section 3), rs_splice.py, rs_repair.py. Each test compares the fragment's statement with an independent
computation; mutants check that the tests can fail.

rs4.py per instance with c(u,v) = 2, for 4 flows H (first from Ford-Fulkerson, then changed along random residual
cycles, or ALL flows of value two when |E| <= 8 in the exhaustive n = 5 run) and up to 8 admissible numberings:
T1 lem:residual (all sets A for n <= 12; minimum sides plus random closures and random sets above), T2 lem:layers,
T3 squares = article squares (F = union of brute-force minimum cuts, pieces, tails) and independence of H and of the
numbering, T4 entries/exits in the square and the one-pass rule, T5 lem:criterion with the trace claims over all
u-v paths (n <= 12) or all shortest plus 300 random paths, T6 thm:characterization vs cp (cp from separating
shortest paths, and for |E| <= 13 also cp from the literal definition over all edge sets), T7 lem:terminals,
T8 cor:two-edges on DC instances, T9 Algorithm 1 as written (own implementation: FF flow, Tarjan numbering, one-pass
squares) vs brute force, including the cut-path returned and the certificate pair.

| Run | Instances | Result |
|---|---|---|
| exhaustive: all graphs on 6 labelled vertices, u = 0, v = 5, c(u,v) = 2 | 11,048 | PASS |
| exhaustive n = 5, all flows of value two | 306 graphs, 714 extra flows | PASS |
| mix (random, chains of squares with links and chords, ladders) seed 31 | 20,000 | PASS |
| article's planted DC chains (checks/chains.py, imported read-only), n <= 24, seed 43 | 600 | PASS (T3 34,701 squares; T5 900,312 paths; T6 234 cp = d, 2,842 cp = d + 1; T7 11,345 pairs; T8 600 DC; T9 44 found, 556 none, 0 pairs) |
| article's planted general chains (not in DC), n <= 24, seed 44 | 400 | PASS (T3 23,736 squares; T5 687,284 paths; T6 89 cp = d, 2,200 cp = d + 1; T7 8,794 pairs; T9 15 found, 376 none, 9 certificate pairs) |

Mix run counts: T1 6,571,744 sets; 150,198 numberings; T3 387,893 squares; T5 404,061 paths; T6 3,834 with
cp = d and 55,290 with cp = d + 1 (per flow/numbering); T7 96,518 pairs; T8 19,180 DC instances; T9 1,288 found,
18,707 none, 5 certificate pairs; cp from the definition on 19,020 instances. Exhaustive n = 6: T3 101,124
squares, T5 119,582 paths, T7 26,055 pairs.
Mutants caught (each > 0): squares with "at most one common edge" (125,978), criterion over all layers (126,362),
criterion without X_0, X_t (3,797), characterization without (ii) (55,290), "c(x,y) >= 4" for terminals (89,918),
algorithm testing only edges xw of q (27).

rs3.py: 3,000 random CNF formulas (1-4 variables, 1-4 clauses, 1-3 literals, repetitions allowed), seed 77:
H1 size/degrees/connectivity, H2 c(u,v) = c_0 (own flow), H3 minimum sides = {A_tau} found independently as the
closed sets of the residual digraph of a maximum flow (all 3,000) and by brute force over all vertex sets (335
graphs with 13 vertices), H4 description of delta(A_tau), H5 path iff satisfied (7,310 / 6,594 assignments), the
H_tau neighbourhoods of T_k and of true occurrence vertices, the set W (8,438), H6 d(u,v) = 2, diameter 3,
d(w_1,z_1) = 3, c(w_1,z_1) = c_0 >= 4, the two "neighbour in K^u / K^v" claims and N(w_1), N(z_1), H7 the
PathInMinCut answer equals satisfiability (2,772 / 228), H8 rem:zz-no-p2 (10,273 pairs). All PASS.
Mutants caught: "iff some clause is satisfied" (5,609), witness u_1, z_1 for the diameter (3,000), no
synchronization edges (38 of 60), cliques of size c_0 (32 of 60), cliques of size m + 3 (60 of 60).

What the tests cannot reach: Section 4 graphs above 24 vertices; all-path checks only up to 12 vertices;
Section 3 brute force over vertex sets only for one-literal formulas (13 vertices); formulas with more than 12
literals.

## 5. Build

tmp/referee-squares/base (current main.tex): 37 pages. tmp/referee-squares/v2 (fragments spliced): 32 pages,
111,168 characters, 1,633 lines (current 133,969 / 1,918): the solver's numbers are confirmed. tmp/referee-squares/v2r
(v2 plus repairs.tex R1, R2): 32 pages. All built with latexmk from PowerShell, pdflatex --miktex-disable-installer;
the only log warnings are the three "Font shape T1/cmr/m/scit undefined" warnings that the base build has too; no
undefined reference, no overfull box, no "??" in the PDF text. scripts/check-text.ps1 on the three fragments: 0
findings.

## 6. Noticed, not changed

- main.tex line 558: `s(A_\tau) = 0` should be `k(A_\tau) = 0` (confirmed; disappears with sec3-v2).
- projects/clanok-2-min-cut-path/clanok-2-min-cut-path.submission/elegant/referee-k4-proof/ exists (empty folders)
  inside the project folder (confirmed); the packager will reject it. Not touched.
- The solver's report omits the change "= c" -> "= c(u, v)" in the moved definition (harmless).

## 7. Verdicts

| Claim | Verdict | Note |
|---|---|---|
| S4-residual | holds | |delta(A)| = 2 + 2h + g; valid for every flow of value two, also with directed cycles; T1 on all sets (n <= 12) and all flows of value two (n = 5). |
| S4-layers | holds | (i) and (ii) re-derived; T2. |
| S4-squares | holds | Proved here: independent of the numbering and of H, layers = pieces of G - F, squares = the article's squares (two edges enter). T3 on 387,893 + 101,124 + 58,437 squares. An optional one-sentence remark on the independence would replace the old "determined by G, u and v"; no proof needs it. |
| S4-criterion | holds | Both directions, j = 0 and j = t included; T5 on over 2 million paths. |
| S4-characterization | holds | T6 against cp from separating shortest paths and from the literal definition. |
| S4-terminals | holds with repair | R1 (repairs.tex): add "Let c(u, v) = 2" (the lemma is in sec:algorithm, outside the standing assumption) and state "k = 1" before using lem:zz-sides(b). Needs the move of lem:zz-sides to the Preliminaries, which is a pure relocation (three trivial changes, checked). Covers entry-exit pairs only, which is all that is used. |
| S4-linear | holds | Worst-case O(|V| + |E|) on every connected input, no promise; DC is used only for "the second outcome does not occur". T9 own implementation vs brute force; 9 certificate pairs checked outside DC. |
| S3-cuts | holds | Merged proof correct; H3 by brute force and by residual closed sets. |
| S3-paths | holds | Proof correct incl. the set W; H5. |
| S3-diameter | holds | Anchors w_1, z_1; fillers unnamed; c(w_1,z_1) = c_0 >= 4; H6, H8. |
| cor:dt-consequences(c) (not in the solver's list) | holds with repair | R2: keep "the values c(u,v) and d(u,v) are computed in polynomial time" in the coNP membership. |
| splice, labels, build | holds | Own splice byte-identical to splice_v2.py; no undefined label; 37 -> 32 pages; repaired copy also 32 pages, clean. |

## 8. End

- Proved (re-derived by this referee): every result of the proposed Sections 3 and 4 with the two small repairs R1,
  R2; the independence of the squares from H and the numbering; their equality with the article's squares.
- Article: Sections 3 and 4 replaced by sec3-v2.tex and sec4-v2.tex with repairs.tex applied, prelim-v2.tex inserted
  after the submodularity sentence, Section 5 lines 1290-1311 deleted, seven outside sentences replaced (C1 wording
  suggested for the third), square-decomposition.pdf and decomposition-example.pdf retired. Saves 22,801 characters
  (+ about 170 for R1, R2), 285 lines, 5 pages (37 -> 32).
- Exponent: unchanged. The open case stays O(n^30); pairs with c(u,v) <= 2 stay worst-case linear.
- Failed or not reached: nothing in the proposal failed. Tests do not reach Section 4 graphs above 24 vertices or
  Section 3 brute force beyond 13 vertices.
- Processes: all mine finished or were stopped by PID (1197, 1536); none left running. Other python processes seen
  (gp_run.py, mut_driver.py) belong to other agents and were not touched.

Status: DONE (2026-11-08).
