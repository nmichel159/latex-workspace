# simplify-pa: a shorter proof that the open case is polynomial

Solver: simplify-pa (working file of an AI agent; nothing here is a result until an independent referee has read it).
Started 2026-11-07. Folder: `elegant/simplify-pa/`.
Goal: a much shorter, transparent, complete proof (all instances, no promise class) replacing
`sec:pa-polynomial` (main.tex lines ~1438-1868), at any polynomial exponent.

## 0. State
- [x] read brief, main.tex Section 6 (lines 1436-1870), k4-proof.md (all), referee-k4-proof-2.md (Sections 0, 5-7), referee-direct.md Section 6.
- [x] design (Sections 1-4); tests (`simplify-pa/logs/`); fragment `simplify-pa/pa-new.tex`; compiled in `tmp/simplify-pa/proj` (36 pages); savings counted. Session ended 22:31, summary in Section 5.
- Background processes: 22:14:59 PID 37492 `run_new.py 11 all 600 40 logs/new-all-11.txt`, PID 38872 `run_new.py 12 cross 600 40 logs/new-cross-12.txt`; both ended by themselves (checked 22:25).
  Results: `all` 1,512 walks (C_0 empty 212, R_0 empty 203, few classes 210, Shape A 601 (204 with C_1 nonempty), Shape B 286; orientation direct 549, reversed 548), `cross` 680 walks (Shape B 254, Shape A 258): **no failure**.
- 22:25:24 PID 29768 `run_new.py 31 ties 300 40 logs/new-ties-31.txt`, PID 23976 `run_new.py 32 allstrict 300 40 logs/new-allstrict-32.txt`; both ended by themselves at 22:30:29.
  Results: `ties` 596 walks (few classes 160, Shape A 274 (118 with C_1 nonempty), Shape B 54), `allstrict` 572 walks (Shape A 408, few classes 140): **no failure**.
- **No process of this solver is running** (checked 22:30:29).
- (Clock times in Sections 2-3 are approximate; the PID lines carry the real times.)
- Programs: `simplify-pa/new_proof.py` (the shortened proof with asserts; imports checks/ read-only), `simplify-pa/run_new.py` (checks/run_planted.py with `construct` replaced; counterexamples would go to `simplify-pa/runs/ce`).
  Smoke run `logs/smoke-B.txt` (40 s, base B): 152 walks, every exit reached (Shape A 58, Shape B 36, few classes 22, C_0 empty 18, R_0 empty 18), both orientations 58/58, no failure.

Labels referenced outside Section 6 (must stay): `sec:pa-polynomial` (lines 270, 451), `thm:pa-formulas` (239, 1877), `thm:pa-open-case` (210, 222).
Text outside Section 6 that names the constant: line 210 (`O(n^{30})`), 239 ("at most 28 elements"), 1872, 1877 ("exponent 30 ... 28 elements").

## 1. Observations (proved, short)

**O1 (S replaces EP).** `S(a) = dn a \ [a]` misses `U_P` for `a in A_P` (a high `e <= x < a` gives `e < a`) and contains every `b in B_P` with `b < a`.
In Stage 1 the term `(EP(a_1) cup EP(a_2)) \ up S'` is used only through: it misses `U_P` and contains every `h in B_P` with `h < a_i`.
`S(a_1) cup S(a_2)` has both properties with 2 elements already present, so `EP`, `win`, `S'` (6 elements) and `lem:pa-atoms(c)` disappear.
F-formula: 6 + 12 + 4 = 22 elements (was 28).

## 2. Version 1 of the fragment (22:30): compression of the present proof
`simplify-pa/pa-new.tex` replaces main.tex lines 1547-1868 (`\subsection{Atoms and Formulas}` up to the line before `\section{Conclusion}`).
Changes: (1) atom `EP`, `win`, `S'` and `lem:pa-atoms(c)` replaced by `dn x \ [x]` (O1); (2) the four thresholds written once, the other three by reversal and duality;
(3) the orientation (four cases, reversal paragraph) and "Positions of C_0" merged into one paragraph "Crossing ranges": every class of `C_0` has a position outside `[sigma*, tau*]` (lem:pa-one(a)), dually for `R_0`, so neither interval contains the other, so the ranges cross, and the reversal exchanges the two crossing cases;
(4) `tab:pa-exits` dropped (label used only inside the proof); (5) constants: F-formula 22, E-formula 24 elements, exponent 26.
Labels kept: all except `tab:pa-exits` (removed); `eq:pa-not-below`, `eq:pa-ranges-r/c`, `fig:positions` kept. Macros `\EP`, `\win` become unused.
One-line edits outside the fragment (applied by `splice.py`): line 210 `O(n^{30})` -> `O(n^{26})`; 239 "28" -> "24"; 1442 "28" -> "24"; 1872 `O(n^{30})` -> `O(n^{26})`; 1877 "exponent 30 ... 28" -> "26 ... 24".
Splice and build: `simplify-pa/splice.py` -> `tmp/simplify-pa/proj`, latexmk with `--miktex-disable-installer`: exit 0, no undefined references, **36 pages (was 37)**.
Count: replaced block 21,497 chars / 322 lines -> 17,558 chars / 240 lines: **saves 3,939 chars (18 % of the block, 14 % of Section 6), 82 lines, about one page.**
Verdict on version 1: a compression, not a new proof. Not "much shorter". Next: look for a structural cut (Section 3).
Update 22:45: classes paragraph tightened; fragment 17,447 chars / 239 lines, **saves 4,050 chars**; rebuilt: exit 0, 36 pages; `check-text.ps1` on the fragment: one finding (`~` before `\eqref`), fixed.
Runs (22:15-22:25, `logs/new-all-11.txt` 992 walks, `logs/new-cross-12.txt` 432 walks at 6 min): every exit reached, both orientations, **no failure** of any assert of the new proof.

Mutation test (`MUT_NO_S=1`, F^1 without the strict down-sets, base `allstrict`, 90 s, `logs/mut-noS-allstrict.txt`): 8 failures of `eq:pa-not-below` in 276 walks, so the new atom is needed and the harness detects its absence (counterexamples in `simplify-pa/runs/ce/`).

Final state of the fragment (22:27): proofread against every hypothesis of lem:pa-one(a), lem:pa-two, lem:pa-atoms; three justifications made explicit (`tau(h) - sigma(h) >= tau* - sigma* >= 12`; "as R_0 and C_0 are nonempty"; "it has a position outside [sigma*, tau*]").
**17,568 chars / 239 lines replacing 21,497 chars / 322 lines: saves 3,941 chars and 83 lines (18 % of the block, 14 % of Section 6); built PDF 36 pages (was 37).** `check-text.ps1`: 0 findings.

## 3. Structural ideas tried
1. **Types instead of thresholds (tie-free only).** Tie-free, lem:pa-one(b) makes every column an L-column (all contacts `<= pos a + 3`) or an R-column (all `>= pos a - 3`); dually for rows.
   Then `FR(c_1, c_4)` for the four leftmost L-columns covers all rows right of `c_4 + 3`, and `FR(d_4, d_1)` for the four rightmost R-columns all rows left of `d_4 - 3`: no orders, no `ell`, `r`, no margins.
   **Fails with ties:** with a class of several positions, contacts may lie between positions of the class, so a column has no type (example: class positions 10, 30, contacts 5, 20 is allowed by lem:pa-one). The threshold method is the one that survives ties.
2. **Thresholds as Stage-1 pair.** Every row of `C_0` is a contact of `a^l_1` or `a^l_2` (it lies outside `FR_l`), so one might skip Stage 1. Fails: `(star)` needs a contact of `a'` beyond `r*` (the `p_4` of lem:pa-two) and `a'` in the range of `R_0`; the threshold columns have neither.
3. **Shape B with one pair** (tie-free: the leftmost row `g` of `C_1` is the only one that can block, so one far pair from `C_1 \ {g}` suffices). With ties `g` is not known in advance and its class can hold `h`; the two pairs and the consecutive positions of `Lambda` are needed. No cut.
4. **Dropping margins** (`E_0`, `H_0` positional parts): the gap `alpha - sigma(h) >= 6` needs remaining columns away from `sigma*`; values of `sigma` of different rows can coincide, so a gap through the order alone is impossible. No cut.
5. **Section 5** (lines 1200-1437) read: definitions, `lem:zz-valid`, `lem:zz-sides`, `lem:zz-q`, `lem:zz-instance`, `thm:zz-reduction`; every lemma is used, proofs are already one line per step. No cut found (the referee's one-flow preorder would replace two sentences of the Time paragraph by an argument of the same length).

**O2 (lem:pa-two covers both inner orders).** In `(star)` the inner positions `p_2, p_3` are `min, max` of `alpha, beta`; `lem:pa-two` reads the middle part backwards, so no case split on the order of `alpha, beta` is needed (already so in the article).

## 4. The two new arguments (proved; complete text in `simplify-pa/pa-new.tex`)

**N1 (strict down-sets replace EP).** For `a in A_P`, `dn a \ [a]` is a down-set (`y <= z < a` gives `y < a`), misses `U_P` (a high `e <= x < a` gives `e < a`, against minimality) and contains every `b in B_P` with `b < a`.
In Stage 1 the old term `(EP(a_1) cup EP(a_2)) \ up S'` was used only for these two properties, so `F^1 = F* cup FR(a_1, a_2) cup (dn a_1 \ [a_1]) cup (dn a_2 \ [a_2])` keeps every later step, and `eq:pa-not-below` follows from `h notin F^1`.
Removed: `EP`, `win`, `S'`, `lem:pa-atoms(c)` old form, 6 elements.

**N2 (crossing ranges, replaces Orientation + Positions of C_0).** With `R_0, C_0` nonempty and the ranges `eq:pa-ranges-r/c`:
(i) every class of `C_0` has a position outside `[sigma*, tau*]` (lem:pa-one(a) with `x = h` and the contacts at `sigma(h) <= sigma*`, `tau(h) >= tau*`, distance `>= 12`; a low `>= h` is in the class by lem:pa-basic(b); positions of lows differ from `sigma(h)`, `tau(h)`);
(ii) dually every class of `R_0` has a position outside `[l*, r*]`;
(iii) so neither interval contains the other, and as `sigma* != l*`, `tau* != r*` (parities), the two remaining cases are `sigma* < l*, tau* < r*` and its mirror, exchanged by the reversal of `P`;
(iv) in the first case (i) gives a position `> tau*` in every class of `C_0`, because all its positions are `>= l* + 6 > sigma*`.
This is the old argument with the duplicate application of lem:pa-one(a) removed and the two impossible cases folded into (iii).

## 5. End of session (2026-11-07)

**Proved** (complete proofs in `simplify-pa/pa-new.tex`, checked by program, not refereed):
1. A rewrite of `sec:pa-atoms`, `sec:pa-formulas`, `sec:pa-algorithm` (main.tex lines 1547-1868) with N1 and N2: the same theorem `thm:pa-formulas` for **all** instances (no promise class), F-formula at most 22 elements, E-formula at most 24, so **`O(m^26)` for ZZ with P2 and `O(n^26)` for the open case** (was 28 elements, exponent 30).
2. Nothing else new; every other step is the article's (thresholds, ranges, `(star)`, Stage 1, Shapes A and B, the tail).

**Tested:** `simplify-pa/new_proof.py` asserts every claim of the rewrite (ranges, N2 (i)-(iv), reversal, `(star)` on samples, `eq:pa-not-below`, Shapes A/B, the final down-set connecting `u` and `v`) on the planted families of `checks/zz_design.py` with the moves of `checks/run_planted.py`, each instance P2-checked and `P` verified shortest by the exact solver, on `P`, its reversal, the reversed instance and both: `all` 1,512 walks, `cross` 680, `ties` 596, `allstrict` 572, smoke `B` 152 (3,512 walks in all), **0 failures**; Shape B reached 286 + 254 times, the reversed orientation 548 + 258 times.
Mutation: without the strict down-sets `eq:pa-not-below` fails (8 of 276 walks, `allstrict`), so N1 is needed and the harness sees it.

**What would change in the article:** replace lines 1547-1868 by the fragment; change "28" to "24" and "30" to "26" on lines 210, 239, 1442, 1872, 1877 (done by `splice.py` in the test copy); `tab:pa-exits` disappears (label used only inside the proof); macros `\EP`, `\win` become unused; optional: drop "so `|A_P cap MB(x)| <= 3`" from lem:pa-one(c), now unused.
Labels used elsewhere (`sec:pa-polynomial`, `thm:pa-formulas`, `thm:pa-open-case`) and all other labels are kept.
**Saving:** 3,941 characters, 83 source lines, one page (37 -> 36 pages in the test build `tmp/simplify-pa/proj/main.pdf`).

**New exponent:** 26 for all instances (from 30). No promise exponent.

**What failed and why** (Section 3): a much shorter proof was **not** found.
- Types of columns (L/R) would replace the four ordered thresholds and the margins, but only without ties: a tie class can have contacts between its positions.
- The peeling of `k4-proof` (Theorem 7, 10, 11) covers only pure, block, tie-free or short-tie walks (promise classes); strict cells need blocker steps whose number is bounded only by the induced matching number, and long tie classes block the chains. Not usable for all instances.
- The separation criterion (k4-proof Lemma 3) gives no saving: with the guaranteed atoms (full-row or full-column rectangles) a cover exists iff all rows are covered by row atoms or all columns by column atoms, which is exactly the F/E dichotomy the proof already uses.
- Lemma 8 (two paths) is more general than lem:pa-two but its proof is longer, and the proof uses lem:pa-two only once, in `(star)`, where the mirrored order is not needed after the reversal.
- Stage 1 cannot reuse the threshold pairs, and Shape B needs two pairs because of ties.
So the four steps (thresholds, crossing, `(star)`, one more far pair) look necessary for this method; the remaining text is close to one line per step.
Section 5 (`sec:zz-zigzag`): no cut found.

Programs: `simplify-pa/new_proof.py`, `run_new.py`, `splice.py`. Logs: `simplify-pa/logs/`. Counterexamples of the mutation run: `simplify-pa/runs/ce/`.
