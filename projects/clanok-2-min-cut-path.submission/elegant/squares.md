# Solver squares: shorter proofs for Sections 3 and 4 of article 2

Started 2026-11-07 (resume of the paused work of 2026-11-02 in `squares/`). The files of 2026-11-02
(`sec3-new.tex`, `sec4-new.tex`, `core.py`, `run_lemmas.py`, `run_compare.py`, `mut_check.py`, `splice.py`, `logs/`)
are kept unchanged. Nothing outside this report and `squares/` was written, except build copies under
`tmp/squares/`.

## State

- [x] diff of the 2026-11-02 proposals against the current `main.tex` (Section 1)
- [x] proofs re-checked line by line, repaired; new versions `squares/sec3-v2.tex`, `squares/sec4-v2.tex`,
      `squares/prelim-v2.tex` (Section 2)
- [x] tests by program: `squares/run_v2.py` (40,000 instances), `squares/run_hardness.py` (3,000 formulas),
      all passing (Section 3)
- [x] spliced into copies under `tmp/squares/` by `squares/splice_v2.py`, compiled with latexmk, no error, no
      undefined reference, no overfull box; savings counted (Section 4)

Background processes: none running (PIDs 1438 and 1485 of Git Bash ran `run_v2.py` and `run_hardness.py` and
have finished).

## 1. Diff of the 2026-11-02 proposals against main.tex of 2026-11-07

Current text: Section 3 = lines 453-656 (16,068 characters), Section 4 = lines 657-1199 (40,427 characters) of
`main.tex` (1918 lines, 133,969 characters as counted by Python; 135,891 bytes).

### Section 3 (`sec3-new.tex`)

- `main.tex` has *fillers* (the `2L` further clique vertices) and proves diameter three with two fillers; the
  proposal uses the anchors `w_1, z_1` instead. Both are correct; with the anchors the fillers need no name.
- **The proposal drops the words "positive"/"negative" occurrence vertex, but `rem:zz-no-p2` (line 1434) uses
  them.** v2 keeps them.
- `main.tex` line 558 has a typo: `s(A_\tau) = 0` should be `k(A_\tau) = 0` (the count of synchronization edges is
  `k(A)` in `lem:dt-cuts`). Not fixed (not my file). For "Known problems" if v2 is not taken; v2 has no such
  sentence.
- The proposal merges `lem:dt-forcing` into `lem:dt-cuts`; `lem:dt-forcing` is cited only inside Section 3
  (lines 539, 642). `thm:dt-hardness`, `cor:dt-consequences`, `sec:dt-diameter-three` are cited outside
  (lines 199, 270, 1434, 1871) and keep their statements.

### Section 4 (`sec4-new.tex`)

The proposal replaces pieces, links, general paths and `thm:structure` by the strong components ("layers") of
the residual digraph of a flow of value two. Re-checked line by line on 2026-11-07. Problems found and repaired
in v2:
1. **`lem:terminals` cited `lem:zz-sides`(b)**, which is in Section 5 under the standing assumption "instance of
   the open case". Its proof does not use that assumption, but a forward citation into another standing
   assumption is not acceptable. Repair: the definition of a minimum side and `lem:zz-sides` (unchanged, same
   label) move to the Preliminaries after `lem:uncrossing` (`prelim-v2.tex`) and are deleted from Section 5
   (lines 1290-1311). Pure relocation; Section 5 cites the lemma by the same label.
2. **"Minimum side" was used but never defined before Section 5.** Same repair; v2 of Section 3 uses the term too.
3. The sentence "the two numbers are equal" (edges entering vs. leaving `X_j`) was false for `j = 0, t`. v2
   defines a square by "`delta(A_{j-1})` and `delta(A_j)` are disjoint", with `A_{-1} = ∅` and `A_t = V`; the
   counting remark and the old `lem:layers`(c) are no longer needed.
4. The figures `square-terminals.pdf` and `worked-example.pdf` print `S_i` and `S_1..S_4`; the proposal never named
   squares `S_i`. v2 names the squares `S_1, ..., S_k` in the order of their indices.
5. `cor:two-edges`: the proof omitted `|p| = d(x, y)` and the case `x = y`. Repaired.
6. `lem:criterion` proof: "because `s_{j-1}` is an edge of `G - R`" did not say why the tail of `s_{j-1}` is in `Z`
   (choice of `j`) and was undefined for `j = 0`. Repaired.
7. The proposal removed the notion "terminal", which the abstract (line 146), the introduction (lines 204, 231)
   and the conclusion (line 1881) use. v2 defines entering and leaving terminals (one sentence), so those lines
   stay valid.

## 2. The proposal v2

Files (all in `projects/clanok-2-min-cut-path.submission/elegant/squares/`):
- `sec3-v2.tex`: replaces Section 3 (from `\section{NP-Completeness on Graphs of Diameter Three}` up to
  `\section{Pairs with Cut-Value at Most Two}`).
- `sec4-v2.tex`: replaces Section 4 (up to `\section{From Pairs at Distance Two to a Zigzag Problem}`).
- `prelim-v2.tex`: inserted after the sentence "The inequality ... is the submodularity of the cut function."
  (line 352); the same text (definition of a minimum side, the sentence "By lem:minimum-cuts, the minimum
  u--v cuts are exactly ...", `lem:zz-sides` with its proof) is deleted from Section 5, lines 1290-1311; line 1289
  stays. The only change to the moved text: "and distinct minimum sides give distinct cuts" added to the
  sentence after the definition, and "Let `c = c(u, v)`." as the first line of the proof.
- `splice_v2.py TARGET [--only3|--only4]`: builds the spliced `main.tex` (reads `main.tex`, never writes it) and
  applies the seven sentence replacements outside Sections 3 and 4 listed in Section 5 below.

### Section 3, what changed

- `def:dt-graph`: "two disjoint cliques ... with `N > m + 3` vertices each"; fillers not named (the anchors serve
  the diameter argument). Positive/negative occurrence vertices kept. Edge count dropped (the vertex count gives
  polynomial size).
- `lem:dt-forcing` merged into `lem:dt-cuts` (one proof: the boundary formula `|delta(A)| = c_0 + k(A)`, the clique
  argument `N - 1 = c_0 + 1` edge-disjoint paths, then `k(A) = 0`). Statement: `c(u,v) = c_0`, the minimum sides
  are the sets `A_tau`, distinct for distinct `tau`, and the description of `delta(A_tau)`.
- `lem:dt-cut-graphs` now states directly "`delta(A_tau)` contains a u--v path iff `tau` satisfies `phi`" (the graph
  `H_tau` lives only in the proof); this removes a step from `thm:dt-hardness`. The proof lists the edges of
  `H_tau` once and uses them for both directions.
- `thm:dt-hardness`: diameter proof by "every vertex outside `K^v` lies in `K^u` or has a neighbour there" (and
  symmetric), the walk `x, u_m, v_m, y`, and `d(w_1, z_1) = 3` because the neighbours of `w_1` lie in `K^u` or are
  positive and those of `z_1` lie in `K^v` or are negative.
- `cor:dt-consequences` (b), (c): same arguments, two sentences shorter.
- `rem:dt-not-in-dc` with `w_1, z_1` instead of fillers; `rem:dt-shifted-class` one sentence shorter.

### Section 4, what changed

Structure: 4.1 Layers and Squares (`sec:structure`), 4.2 Separating Shortest Paths (`sec:separating`),
4.3 A Linear-Time Algorithm (`sec:algorithm`). The whole old 4.1 (`lem:orientation`, `def:pieces`,
`lem:pieces`, `lem:degrees`, `def:decomposition`, `thm:structure` with its five-part proof) is replaced by:
- a flow `H` of value two (any, not only two paths) and the balance identity `eq:balance`;
- the residual digraph `D` and `eq:closed`;
- `lem:residual`: a set `A` (u in A, v not in A) is a minimum side iff no arc of `D` leads out of `A`; then both
  edges of `delta(A)` lie in `H` and leave `A`. Three-line proof: `|delta(A)| = 2 + 2h + g`.
- layers = strong components numbered against the arcs, `A_j = X_0 ∪ ... ∪ X_j`;
- `lem:layers`: (i) `u in X_0`, `v in X_t`, `A_0, ..., A_{t-1}` are minimum sides; (ii) `G[X_j]` connected and no
  minimum side splits a layer;
- `def:squares`: `X_j` is a square iff `delta(A_{j-1})` and `delta(A_j)` are disjoint; entries (heads of
  `delta(A_{j-1})`), exits (tails of `delta(A_j)`).

Then `lem:criterion` and `thm:characterization` with the same content as before in the new notation (shorter:
`R` meets every `delta(A_j)` in exactly one edge `r_j`; the other edge is `s_j`). `lem:terminals` (the old
`thm:structure`(v)) moves to 4.3, where it is used, and is proved with `lem:zz-sides`(b) in five sentences instead
of twenty. The algorithm takes the flow `H` directly, so the paragraph that extracts two edge-disjoint paths from
the Ford-Fulkerson flow (9 sentences) and `lem:residual`(ii) (the criterion for `F`) disappear; the squares come
from one pass over the edges between layers.

Dropped (no result is lost; they are examples, figures or overview): the overview paragraph of the old 4.1
(Picard-Queyranne, strip, cactus; the same content stays in Related Work, lines 244-251), `fig:square-decomposition`,
`ex:decomposition`, `fig:decomposition-example`, `ex:criterion` (its `G_1` part is merged into `ex:worked`;
the `G_a` and `G_1''` parts dropped), `ex:two-edges`. The files `square-decomposition.pdf` and
`decomposition-example.pdf` would become unused and must then be retired from the project folder (packager rule).

### Proof check (claims labelled proved; complete proofs are the fragment files)

Every proof in `sec3-v2.tex`, `sec4-v2.tex` and `prelim-v2.tex` was re-checked line by line on 2026-11-07,
including the boundary cases `j = 0` and `j = t` (handled by `A_{-1} = ∅`, `A_t = V`, `alpha_0 = u`, `beta_t = v`).
Points that a referee should look at first:
- `lem:residual`: `h + 2` edges of `H` leave `A` (balance), so `|delta(A)| = 2 + 2h + g`; equality `2` iff
  `h = g = 0` iff (eq:closed) no arc leads out.
- Remark after `def:squares`: in a square, the heads of `delta(A_{j-1})` and the tails of `delta(A_j)` lie in `X_j`
  (an edge of `delta(A_{j-1})` not in `delta(A_j)` has its tail in `A_{j-1} ⊆ A_j`, so its head is in `A_j`).
- `lem:criterion`, converse: `alpha in Z`, `beta notin Z`, `s_{j-1} != s_j`; since neither `s` is on `R`, neither lies
  in both cuts, which puts `alpha, beta` in `X_j`; `G[X_j]` connected forces a vertex of `R` in `X_j`, so
  `r_{j-1} != r_j`; the four edges are distinct, so `X_j` is a square.
- `thm:characterization`, converse: an entry is an unordered pair, so `alpha_j != alpha` forces
  `(x, alpha) = (alpha_j, x_j)`, and the trace of `R` joins `alpha` to `x` before `p`.
- `lem:terminals`: `B` with `|delta(B)| <= 2` separating `x, y`; either it separates `u, v` (then a minimum side
  splits the layer) or one of `B`, `V - B` is a set `Y` avoiding `u, v`; `lem:zz-sides`(b) with `A_{j-1}` (if
  `x in Y`) or `A_j` (if `y in Y`) gives a minimum side splitting `X_j`.
- `lem:dt-cut-graphs`: the set `W = T_0 ∪ ... ∪ T_{k-1}` plus the true occurrence vertices of `C_1..C_{k-1}` has no
  leaving edge of `H_tau` when `C_k` has no true literal.

## 3. Tests (all passing)

`run_v2.py 21 40000` (log `squares/logs/v2-21.log`, 214 s): 40,000 random instances with `c(u,v) = 2` and at
most 13 vertices from the generators of `core.py` (sparse, chains of squares and links, mutants), each with a
flow changed along 0-3 random cycles of `D` and a random admissible numbering of the layers.
- V1 `lem:residual`, over all sets `A`: 40,000 instances.
- V2 `lem:layers` (i), (ii), over all minimum sides.
- V3 new square definition = squares of the 2026-11-02 proposal = squares of the current article (pieces of
  `G - F`, `F` the union of all minimum cuts); layers = pieces: 178,501 layers, 111,355 squares.
- V4 entries/exits lie in the square; V5 the one-pass rule of the running-time proof and "the end of the smaller
  index is the tail".
- V6 `lem:zz-sides`(b) for `c = 2`, all sets `Y` with `|delta(Y)| <= 2`: 173,121 sets `Y`, 246,226 cases `k = 1`.
- V7 `lem:terminals`: 94,444 pairs.
- V8 `lem:criterion`: 450,703 paths `R`.
- V9 `thm:characterization` against brute-force `cp`: 11,058 with `cp = d`, 28,942 with `cp = d + 1`.
- V10 the algorithm against brute force (all 40,000) and against the article's `checks/algorithm.py` (imported
  read-only) on the 36,623 instances in DC: same `cp`, and the same square vertex sets as the article's squares.
  Outcomes: 11,035 found, 28,433 none, 532 recorded pairs (all outside DC, all true witnesses).
- `ex:worked`: layers and squares of `G_1` and `G_1'` as in the text; brute force `cp = 5` and `cp = 6`.

`run_hardness.py 31 3000` (log `squares/logs/hardness-31.log`, 102 s): 3,000 random CNF formulas (1-4 variables,
1-4 clauses of 1-3 literals with repetitions, 30% with three literals per clause), graphs with up to 64 vertices.
- H1 size, degrees into the cliques, connectivity; H2 `c(u,v) = c_0`.
- H3 the minimum sides are exactly the sets `A_tau`, enumerated independently as the closed sets of the residual
  digraph of a maximum flow, and for 192 graphs with at most 19 vertices also by brute force over all sets.
- H4 the description of `delta(A_tau)`; H5 `delta(A_tau)` contains a u--v path iff `tau` satisfies `phi`
  (7,783 satisfying, 8,111 non-satisfying assignments), and the set `W` of the proof has no leaving edge
  (11,043 cases).
- H6 `d(u,v) = 2`, diameter exactly 3, `d(w_1, z_1) = 3`, `c(w_1, z_1) = c_0 >= 4`, neighbourhoods of the anchors.
- H7 the answer of PathInMinCut equals satisfiability (2,591 satisfiable, 409 not).
- H8 (`rem:zz-no-p2`) a positive and a negative occurrence vertex of different variables have no common
  neighbour (11,791 pairs).

Earlier logs of 2026-11-02 (`logs/compare-11.log`, `compare-12.log`: 120,000 instances, algorithm vs brute
force; `logs/lemmas-13.log`) concern the same algorithm and remain valid.

What the tests cannot reach: graphs with more than 13 vertices for Section 4 (except the chains of the
generators), formulas with more than 10 literals for Section 3.

## 4. Build and savings

Built from PowerShell with `latexmk -pdf "-pdflatex=pdflatex -disable-installer %O %S"` in
`tmp/squares/{base,v2,only3,only4}/` (copies of the project folder; `base` = current `main.tex`). All four
compile; no undefined reference, no overfull box (one 10.5 pt overfull box in `eq:closed` was fixed by `\iff`).

| Version | Characters of main.tex | Lines | Pages |
|---|---|---|---|
| current | 133,969 | 1918 | 37 |
| Section 3 only (`--only3`, with the move) | 129,203 (-4,766) | 1863 (-55) | 36 (-1) |
| Section 4 only (`--only4`, with the move and the outside sentences) | 116,006 (-17,963) | 1689 (-229) | 33 (-4) |
| both (`v2`) | 111,168 (-22,801) | 1633 (-285) | 32 (-5) |

Per part: Section 3 16,068 -> 11,230 characters (-4,838, -56 lines); Section 4 40,427 -> 22,279 characters
(-18,148, -230 lines); the moved lemma +72 characters, +1 line; the seven outside sentences +113 characters.
Figures 12 -> 10, examples 6 -> 3, numbered definitions/lemmas/propositions/theorems/corollaries 44 -> 40.

## 5. Labels and text outside Sections 3 and 4

Kept with the same meaning: `sec:dt-diameter-three`, `sec:dt-construction`, `def:dt-graph`, `fig:dt-construction`,
`sec:dt-correctness`, `lem:dt-cuts`, `lem:dt-cut-graphs`, `sec:dt-results`, `thm:dt-hardness`,
`cor:dt-consequences`, `rem:dt-*`, `sec:squares`, `sec:structure`, `sec:separating`, `sec:algorithm`,
`fig:square-terminals`, `fig:worked-example`, `ex:worked`, `lem:criterion`, `thm:characterization`,
`cor:two-edges`, `lem:residual`, `alg:cut-two`, `thm:linear-time`, `cor:class-pairs`, the line labels except two.
Statements changed in notation only: `lem:criterion`, `thm:characterization` (squares from layers),
`lem:residual` (now the closed-set criterion only), `cor:two-edges` (the first sentence "every shortest u--v path
has at most two edges in every square" is dropped; the second implies it for traces), `lem:dt-cuts`,
`lem:dt-cut-graphs`.
Removed: `lem:dt-forcing`, `lem:orientation`, `def:pieces`, `lem:pieces`, `lem:degrees`, `def:decomposition`,
`thm:structure`, `fig:square-decomposition`, `ex:decomposition`, `fig:decomposition-example`, `ex:criterion`,
`ex:two-edges`, `line:paths`, `line:residual`. Of these only `thm:structure` is cited outside (line 203).
New: `eq:balance`, `eq:closed`, `eq:crossing`, `lem:layers`, `def:squares`, `lem:terminals`; `lem:zz-sides` moves.

Sentences outside Sections 3-4 to replace (exact old and new text in `splice_v2.py`, list `repl`):
1. line 203 (`thm:structure`) -> "The minimum u--v cuts are described by the strong components of the residual
   digraph of a flow of value two (lem:residual, lem:layers), and the squares are the components that no edge
   passes over."
2. line 230 ("general paths") -> "For c(u,v) = 2, a u--v path R contains exactly one edge of every minimum u--v cut."
3. line 250 ("square decomposition of sec:structure") -> "... sec:structure uses the strong components of the
   residual digraph of a flow of value two, which are the vertices of this acyclic digraph."
4. line 251 "We prove its properties directly" -> "We keep the graphs inside the components".
5. line 269 "Here the decomposition is defined by the union of all minimum u--v cuts" -> "Here the squares are
   defined by the strong components of a residual digraph".
6. line 270 "computation of the decomposition" -> "computation of the squares".
7. line 1885 "the square decomposition is defined" -> "the squares are defined".
Line 145 of the abstract ("the minimum cuts divide the graph into a chain of subgraphs") and lines 146, 204, 231,
1881 ("terminals") stay valid.

## 6. Noticed, not changed (for the notes, "Known problems")

- `main.tex` line 558: `s(A_\tau) = 0` should be `k(A_\tau) = 0`.
- `projects/clanok-2-min-cut-path/clanok-2-min-cut-path.submission/elegant/referee-k4-proof/` is an empty folder
  tree inside the project folder (created 2026-11-06 by another agent); the packager rejects sub-folders. Not
  touched.

## 7. End

**Proved** (complete proofs in `sec3-v2.tex`, `sec4-v2.tex`, `prelim-v2.tex`, re-checked by me, not yet by an
independent referee): all results of Sections 3 and 4 (`thm:dt-hardness`, `cor:dt-consequences`, the three
remarks, `lem:criterion`, `thm:characterization`, `cor:two-edges`, `thm:linear-time`, `cor:class-pairs`) with the
new lemmas `lem:residual` (new form), `lem:layers`, `lem:terminals`, `lem:dt-cuts` (merged), `lem:dt-cut-graphs`
(new form). Tested as in Section 3.

**What would change in the article:** Sections 3 and 4 replaced by the fragments, the minimum sides and
`lem:zz-sides` moved from Section 5 to Section 2, seven sentences outside, two figure files retired. Saves
22,801 characters, 285 lines and 5 pages (37 -> 32): 1 page from Section 3 and 4 pages from Section 4.

**Exponent:** not touched; the open case stays `O(n^30)`. The pairs with `c(u,v) <= 2` stay linear.

**What failed or was given up:** the forward citation of `lem:zz-sides` in the 2026-11-02 proposal (repaired by
the move; a fallback without touching Section 5 is to repeat the four-line proof of `lem:zz-sides`(b) inside
`lem:terminals`, about +600 characters). Dropping the words positive/negative in Section 3 (would break
`rem:zz-no-p2`). A direct proof of `lem:terminals` from strong connectivity in `D` was tried on paper and
abandoned: the case analysis on the edges of `delta(Y)` is longer than the submodularity argument.
