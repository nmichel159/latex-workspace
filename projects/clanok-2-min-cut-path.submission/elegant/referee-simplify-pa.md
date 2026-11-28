# referee-simplify-pa: referee report on the solver simplify-pa

Referee: referee-simplify-pa (working file of an AI agent). Started 2026-11-07 22:31, resumed 2026-11-08 15:20.
Stance: adversarial. Folder: `elegant/referee-simplify-pa/`.

## 0. State

- [x] brief read; solver report and fragment read; main.tex lines 1436-1868 read (again on 2026-11-08).
- [x] N1 (strict down-sets) re-derived (Section 3)
- [x] N2 (crossing ranges) re-derived (Section 4)
- [x] fragment: every result of the replaced part still proved; labels; splice compiles (Section 5)
- [x] own tests (exhaustive small + planted), sensitivity check (Section 6); last runs see Section 6.3
- Programs (own, written from the fragment's text; they import only `Inst` from `checks/zz_core.py` and the generators of `checks/zz_design.py`, `checks/run_planted.py`): `referee-simplify-pa/refcheck.py` (every step of the rewritten proof asserted, mutations via `REF_MUT`), `ref_run.py` (planted driver), `ref_small.py` (exhaustive small instances), `ref_splice.py` (splice and label check), `mut_driver.py` (sensitivity runs), `dbg_ce.py` (re-check of saved counterexamples), `dbg_star.py` (debug). Fragment with optional wording repairs: `pa-new-repaired.tex`. Test builds: `tmp/referee-simplify-pa/proj` (solver's fragment), `tmp/referee-simplify-pa/proj2` (repaired).
- Smoke run `logs/smoke-B.txt` (40 s, base B): 152 walks, cases 1/2 = 64/64, exits C0-empty 12, R0-empty 12, few classes 16, Shape A 64 walks, Shape B 48 walks (4 choices each), 0 failures. Base B gives no (star) quadruple (R_0 ∩ C'(h) is empty there).
- Background processes: 22:38:50 PID 30904 `ref_run.py 101 all 600 40 logs/ref-all-101.txt`, PID 32040 `ref_run.py 102 cross 600 40 logs/ref-cross-102.txt`; both ended by themselves (logs written 2026-11-08 15:20, the machine slept in between; neither PID running at 15:20).
  Results: `all` 852 walks, `cross` 308 walks, every exit reached, both crossing cases (318/317 and 116/116), 13.3 million `(star)` quadruples, 0 failures.
- Session resumed 2026-11-08 15:20 (first session cut by the usage limit); file hashes re-checked, unchanged.
- 15:24 sensitivity runs (`mut_driver.py`, one process each, 150 s per mutation): PID 15012 `noS:allstrict margin2:all stagefour:all`, PID 24264 `noreverse:all onepair:cross` (ended 15:29:07); logs `logs/mut-<mutation>-<base>.txt`.
- 15:29:20 PID 7712 `mut_driver.py 150 40 501 margin2:margin2 stagefour:far2` (the families designed for these two mutations). PID 15012 ended 15:31:39.
- 15:31:49 PID 9528 `mut_driver.py 75 40 601 none:allstrict none:ties none:two none:far2 none:margin2 none:local` (unmutated; `none` matches no mutation), ends about 15:39. PID 7712 ended 15:34:17.
- 15:34:22 PID 20148 `mut_driver.py 100 40 701 near:far2 near:all` (new mutation `near` added to `refcheck.py` because `stagefour` did not fail on `far2`); ended 15:37:46. PID 9528 ended 15:39:16.
- **No process of this referee is running** (checked 15:39:29). Review complete.
- `dbg_ce.py` re-reads a saved counterexample and reruns the unmutated check on it (passes for the first counterexample of `noS`, `noreverse`, `onepair`).

## 1. Files reviewed (SHA-256 at start of review, 22:31; unchanged at 15:20 on 2026-11-08)

| File | SHA-256 |
|---|---|
| `elegant/simplify-pa.md` | `c7aae44bca616fe8cf0079915336ca99d5d5f40698bba3252377c061ab3f474d` |
| `elegant/simplify-pa/pa-new.tex` | `82c2c31056661547b1a4f81f16dd156301e3ae2f4c7e16252c497c08c39884d1` |
| `elegant/simplify-pa/new_proof.py` | `ae738e370c24cac5d0d9342d54782ea7c1e174bb1e0f56ebdd3ea5d617f28ac6` |
| `elegant/simplify-pa/run_new.py` | `7c15abc04756da8ffaca4100c7d3c99f342681e88f602a774246da1fe72f6b6d` |
| `elegant/simplify-pa/splice.py` | `a84a5a2468dbe8c8f922a99e786b6b1be3a3a15895d2a0b9f46d7a54500193cc` |
| `elegant/simplify-pa/logs/mut-noS-allstrict.txt` | `d6e7f2191778446319e5ed22d61226c31b93215572a76c47f6743df47e7cb6f9` |
| `elegant/simplify-pa/logs/new-all-11.txt` | `8c26e4ddc7aa8f388ca0c797e4ede0f685148c1863099ed5a6709a1a10152832` |
| `elegant/simplify-pa/logs/new-allstrict-32.txt` | `c6d675b61587b165fd7e9ceee9984a4e79f646c4a949816566da34003b85b4b5` |
| `elegant/simplify-pa/logs/new-cross-12.txt` | `6f95bbe805a9d734f981f80e9565b4ecd72eda821a5e1a2bb383354e273d7a5f` |
| `elegant/simplify-pa/logs/new-ties-31.txt` | `6968b24fc50a22a60846507c7a28f6b8f48207dfd8cb44acad07b79c0ea035a4` |
| `elegant/simplify-pa/logs/smoke-B.txt` | `bc408446cfce4baf488d09c1630939db5dfd2351d83d33c34a47b50738977d1b` |
| `projects/clanok-2-min-cut-path/main.tex` | `67519c535bceaf567293e2d8ee62e11fbcd48a78dcf7fb29fd8813859474acd5` |

`simplify-pa/runs/ce/` holds 12 JSON counterexamples of the mutation run (not hashed one by one; read-only, not used).
The solver's programs were not run and not imported; every test below is the referee's own code.

## 2. Verdicts

| id | verdict | in one line |
|---|---|---|
| spa-N1 | holds | `dn a \ [a]` = `{x : x < a}` is a down-set missing `U_P`; the old EP term was used only for "misses `U_P`" and "contains every `h < a_i`", and the new term has both; the new `F^1` is a subset of the old one, and Shapes A/B use only the two properties, so every later step stays valid. |
| spa-N2 | holds | (i)-(iv) re-derived with every hypothesis of `lem:pa-one(a),(b)` and `lem:pa-basic(b)`; (iii) is a correct two-line case analysis; the reversal maps the second case to the first with `E_0, H_0, F*, E*, R_0, C_0` unchanged. |
| spa-frag | holds (minor wording repairs optional, Section 7) | every result of main.tex lines 1547-1868 is still proved; `tab:pa-exits` is the only label lost and it is not cited elsewhere; the spliced copy compiles with no undefined reference, 36 pages (current PDF 37); worst-case `O(m^26)` / `O(n^26)`. |

## 3. N1: strict down-sets replace EP (re-derived)

Notation: `S(a) = dn a \ [a]`; since `[a] = {y : y ≤ a, a ≤ y}`, `S(a) = {y : y < a}`.

1. Down-set: `y ≤ z < a` gives `y ≤ a`, and `a ≤ y` would give `a ≤ z`, against `z < a`; so `y < a`.
2. Misses `U_P` for `a ∈ A_P`: `x ∈ U_P` with `x < a` has a high `e ≤ x`, so `e < a` (same argument as 1), against minimality of `a` among highs. This is exactly fragment `lem:pa-atoms(c)`.
3. Contains every `b ∈ B_P` with `b < a`: by definition.
4. Relation to the old term: `S(a) ⊆ EP(a)` (if `y ≤ x ∈ S(a)` then `y ∈ S(a)`, so no element of `Γ = Q \ (MB(a) ∪ S(a))` is below `x`), and `S(a) ∩ up S' = ∅` because `up S' ⊆ U_P`. So `S(a) ⊆ EP(a) \ up S'` and the new `F^1` is a subset of the old `F^1`.
5. Where the old term was used (main.tex 1766-1779): (u1) `F^1` misses `U_P` (line 1768); (u2) `h < a_i` implies `h ∈ F^1` (line 1778, gives `eq:pa-not-below`). Nothing else: Shape A uses only that `B_P \ F^1` lies in classes of `C_1`, and Shape B uses only `g ∈ C(a_1) ∪ C(a_2)` (from `FR(a_1, a_2)`) and `eq:pa-not-below` for elements of classes of `C_1`. Both (u1) and (u2) hold for the new term by 2 and 3.
6. A smaller `F^1` can only enlarge `C_1`; Shapes A and B are a dichotomy on `|C_1|` and hold for any `C_1` with the properties of 5, so nothing breaks.
7. Count: F-formula has `x_1..x_6` and `S = H_0 ∪ H_1` with `|H_0| ≤ 12`, `|H_1| ≤ 4`: 22 elements. `win`, `S'`, `EP` and the old `lem:pa-atoms(c)` are no longer needed. The bound `|A_P ∩ MB(x)| ≤ 3` of `lem:pa-one(c)` is no longer cited (only "distance at most four" is, in `lem:pa-atoms(a)`).

Test: `refcheck.py` asserts 1-3 for every `a ∈ A_P` of every walk (`N1 tested`: 30,904 small k=3, 824,116 small k=4 sample, 32,774 + 18,010 planted), and asserts `eq:pa-not-below` for every element of every class of `C_1`. Sensitivity: without `S(a_i)` (mutation `noS`) `eq:pa-not-below` fails (Section 6.2).

Verdict spa-N1: **holds**.

## 4. N2: crossing ranges (re-derived)

Standing: `R_0, C_0 ≠ ∅`, `eq:pa-ranges-r/c`, hence `τ* - σ* ≥ 12` and `r* - ℓ* ≥ 12` (positions of `R_0` lie in `[σ*+6, τ*-6]`, of `C_0` in `[ℓ*+6, r*-6]`).

(i) Let `h ∈ C_0`, `p = σ(h)`, `p' = τ(h)`; the elements at `p, p'` lie in `C'(h) = A_P ∩ MB(h)`, `p < p'` and `p' - p ≥ τ* - σ* ≥ 12 > 4` (`σ(h) ≤ σ*`, `τ(h) ≥ τ*`).
`lem:pa-one(a)` with `x = h` (hypotheses: `a, a' ∈ A_P ∩ MB(x)`, `pos a < pos a'`) gives a low `f ≥ h` at a position outside `(p, p')`; `lem:pa-basic(b)` (`f ≥ h ∈ B_P`, `f` low) makes `f ~ h`, so `pos f ∈ Pos[h]`.
`pos f` is a low position, `p, p'` are high positions, so `pos f < p ≤ σ*` or `pos f > p' ≥ τ*`: outside `[σ*, τ*]`. Correct.

(ii) Dual, by `lem:pa-one(b)` with `y = a ∈ R_0`, positions `ℓ(a) ≤ ℓ*`, `r(a) ≥ r*`, `r(a) - ℓ(a) ≥ 12`, and `lem:pa-basic(b)` for highs `e ≤ a`. Correct (the fragment says only "Dually"; `lem:pa-one(b)` is then cited nowhere, see Section 7).

(iii) If `[σ*, τ*] ⊇ [ℓ*, r*]`, a class of `C_0` (nonempty) has all positions in `[ℓ*+6, r*-6] ⊆ [σ*, τ*]`, against (i). If `[ℓ*, r*] ⊇ [σ*, τ*]`, a class of `R_0` lies in `[ℓ*, r*]`, against (ii).
`σ* ≠ ℓ*`, `τ* ≠ r*` by parity (high vs low positions; all four are finite, shown before).
`σ* < ℓ*` and `r* < τ*` is containment, excluded; `ℓ* < σ*` and `τ* < r*` is containment, excluded. Two cases remain, as the fragment says. Correct.
Reversal: positions `q - p`; `ℓ` of the reversal is `q - r`, so the order by non-increasing `ℓ` of the reversal is the order by non-decreasing `r` (same tie-breaks), the first three elements and the far pair (as a set) coincide, the margin sets map onto each other; so `E_0, H_0, F*, E*, R_0, C_0` are unchanged and `(ℓ*, r*, σ*, τ*) ↦ (q-r*, q-ℓ*, q-τ*, q-σ*)`. The second case `ℓ* < σ*, r* < τ*` becomes `q-τ* < q-r*` and `q-σ* < q-ℓ*`, i.e. the first case. The reversal is a shortest valid walk (main.tex line 1247, walks have the ends in either order) with the same `A_P, B_P, U_P, L_P`. Correct.

(iv) In the first case, every position of a class of `C_0` is `≥ ℓ* + 6 > σ*`; with (i) one is `> τ*`. Correct.

What it replaces: old cases "σ* < ℓ*, r* < τ*" (excluded by `lem:pa-one(a)`) and "ℓ* < σ*, τ* < r*" (excluded by `lem:pa-one(b)`), the reversal paragraph, and "Positions of C_0" (a second application of `lem:pa-one(a)`). The new paragraph applies each of `lem:pa-one(a)`, `(b)` once. Same strength, shorter.

Test: `refcheck.py` asserts (i), (ii), (iii) on `P` and on its reversal, the equality of `E_0, H_0, F*, E*, R_0, C_0` and of the transformed thresholds under reversal, that the reversal of case 2 gives case 1, and (iv). Both cases occur about equally often (318/317, 116/116, 64/64). Sensitivity: skipping the reversal (mutation `noreverse`) fails (Section 6.2).

Verdict spa-N2: **holds**.

## 5. The fragment as replacement text

### 5.1 Every result of the replaced block is still proved

Checked statement by statement against main.tex 1547-1868:
- `def:pa-atoms`: F-formula now `FR×3 ∪ S(x_5) ∪ S(x_6) ∪ dn S`, `|S| ≤ 16`; E-formula unchanged. Every value is a down-set (sentence after the definition, now with "`y ≤ z < x` implies `y < x`"). Counts 22 and 24 correct.
- `lem:pa-atoms(a),(b)`: text identical to the old one. `(c)`: new statement, proof one line, correct (Section 3).
- `thm:pa-formulas`: statement identical. Proof re-checked step by step:
  - small sets, `(†)`: unchanged.
  - thresholds: `r*` defined by the reversal (correct: `pos(b) > r*` iff the reversed position `< q - r*`); `σ*, τ*` "dually" (correct: the far pair of the first four in the order by `σ`, `lem:pa-atoms(b)`, all positions in `C'(b^σ_i)` are `≥ σ*`). The general remark "any four elements ... far pair" is now said for the first four elements; the same fact.
  - `E_0, H_0, F*, E*, R_0, C_0`, exits `C_0 = ∅`, `R_0 = ∅`: unchanged. Finiteness of thresholds: one example given ("for instance ℓ* = +∞"), the other three are the same argument; acceptable.
  - classes: compressed; still correct (a tied high is `≤ a`, so in the down-set `E*` and in `A_P` by `lem:pa-basic(b)`; a tied low `f ≥ h` is in `B_P` and outside `F*` since `h ≤ f`).
  - `eq:pa-ranges-r/c`: unchanged except "The argument for h is the same" (the old clause "since h lies outside FR_ℓ ∪ FR_r and h ∉ H_0" dropped; obvious from the definition of `C_0`).
  - crossing ranges: Section 4.
  - `(⋆)`: all hypotheses of `lem:pa-two` checked: `a ∈ A_P`, `h ∈ B_P`, `h ≰ a`; `p_1 = σ(h) ≤ σ*`, `p_4 = r(a) ≥ r*`; `α ∈ [σ*+6, τ*-6] ⊆ [σ*+6, r*-6]` (as `τ* < r*`), `β ∈ [ℓ*+6, r*-6] ⊆ [σ*+6, r*-6]` (as `σ* < ℓ*`), `Z` inside the same interval; so `p_1 < p_2 < p_3 < p_4` with gaps `≥ 6`, the element at `p_1` and at `α` in `A_P ∩ MB(h)`, at `p_4` and at `β` in `B_P ∩ MA(a)`, and `Z ⊆ (p_1, p_4)`. Correct.
  - Stage 1 ("One more far pair"): few classes exit correct (an `a ∈ A_P ∩ E*` is in `R_0` and tied with a representative; the fragment leaves "misses `A_P`" implicit, Section 7). `p* ≤ τ* - 6` gives every class of `C_0` a tail position (by (iv)). `a_1, a_2` far (four distinct last positions of one parity). `F^1` misses `U_P` (N1). `C_1` classes entirely outside `F^1`. `eq:pa-not-below` (N1). "κ_i have no position in the tail" is no longer stated but is immediate (their last positions are `≤ p*`); it is used in Shape B ("misses `Pos[a']`").
  - Shape A: the formula is exactly `FR(a^ℓ) ∪ FR(a^r) ∪ FR(a_1,a_2) ∪ S(a_1) ∪ S(a_2) ∪ dn(H_0 ∪ H_1) = F^1 ∪ dn H_1`, 6 + 16 = 22 elements; correct.
  - Shape B: text identical to the old one; re-checked: five distinct classes give five distinct same-parity positions, `h_1,h_2` and `h_3,h_4` far; `Λ` has high and low positions; consecutive `α, β`; `g` in at most one of the four classes; `a'' ∈ C'(h)` by `lem:pa-atoms(b)`; `g ∈ C(a')`; `(⋆)` applies to `a', h` (`a' ∈ R_0`, `h ∈ C_0`, `eq:pa-not-below`); interval in the tail misses `Pos[a']`, its interior misses `Pos[h]`, endpoints not in `Pos[h]`; contradiction. 24 elements.
- `cor:pa-zz`: `O(m^24)` tests (constant number of omission patterns, `(m+1)^24` choices), `O(m^2)` each: `O(m^26)`. Correct.
- `thm:pa-open-case`: `O(n^26)`; the reduction is `O(n^5)` (`thm:zz-reduction`), flow `O(n^3)`. Correct.

### 5.2 Labels and splice

`ref_splice.py` (own program) copies the project to `tmp/referee-simplify-pa/proj`, replaces lines 1547-1868 (from `\subsection{Atoms and Formulas}` to the line before `\section{Conclusion}`) by the fragment, and applies the five constant edits, each matching exactly once (lines 210, 239, 1442, 1872, 1877).
- Old block 21,497 chars / 322 lines, new 17,556 chars / 239 lines: saves 3,941 chars.
- Labels of the old block missing in the new: only `tab:pa-exits`; it is referenced nowhere outside the block. New labels: none.
- Referenced but undefined in the spliced file: none. Remaining `n^{30}`, `m^{30}`, `28`, `$30$`: none. `\EP`, `\win` remain only as `\newcommand` in the preamble (unused; remove if adopted).
- Build (PowerShell, `latexmk -pdf` with `pdflatex -disable-installer`, nonstopmode, halt-on-error): exit 0, final log without undefined references or overfull boxes (the three `T1/cmr/m/scit` font warnings are also in the current build), no `??` in the PDF text, **36 pages** (current `outputs/clanok-2-min-cut-path/main.pdf`, built after the last change of main.tex: 37 pages).
- Other places that would need updating if adopted (not in the article): `projects/clanok-2-min-cut-path.md` mentions `O(n^30)` and "28 elements".

## 6. Tests (own code)

### 6.1 Unmutated runs

`refcheck.check(I, P)` runs the fragment's proof on a shortest valid walk `P` and asserts every step: `lem:pa-basic(a)`, N1 for all `a ∈ A_P`, `lem:pa-atoms(a),(b)` on up to 60 sampled far pairs each, threshold pairs far and their atom properties, `|E_0|, |H_0| ≤ 12`, `(†)`, finiteness, class closure, `eq:pa-ranges-r/c`, gaps `≥ 12`, N2 (i)-(iv), the reversal identities, `(⋆)` for all (or 4000 sampled) pairs `a, h` and all `α, β`, distinct last positions, tail facts, `a_1, a_2` far, `F^1 ∩ U_P = ∅`, `C_1` facts and `eq:pa-not-below`, Shape A covering, Shape B for 4 random choices of the five classes; every final value is checked to be a down-set with `L_P ⊆ D ⊆ Q \ U_P`, `u ∈ D`, `v ∉ D`, `u, v` connected in `G_D`, and formula size `≤ 22` (F) or `≤ 24` (E). Tie-breaks are random per walk.
Each instance is validated, P2-checked, and `P` is verified shortest by the exact solver; each is checked on `P`, `P` reversed, the reversed instance, and both.

| run | walks | exits | failures |
|---|---|---|---|
| small k=3, all preorders and all R (`logs/small-k3.txt`) | 30,904 | all `|A_P| ≤ 3` | 0 |
| small k=4, 1500 random R per preorder (`logs/small-k4-sample.txt`) | 821,112 | all `|A_P| ≤ 3` | 0 |
| planted B, 40 s (`logs/smoke-B.txt`) | 152 | every exit; Shape A 64, Shape B 48×4 | 0 |
| planted all, seed 101 (`logs/ref-all-101.txt`) | 852 | C0 empty 109, R0 empty 108, few classes 118, Shape A 367, Shape B 150×4; cases 318/317 | 0 |
| planted cross, seed 102 (`logs/ref-cross-102.txt`) | 308 | Shape A 116, Shape B 116×4; cases 116/116; 10.9 M `(⋆)` quadruples | 0 |

Limits: the exhaustive small instances (at most 6 elements) cannot reach `|A_P| ≥ 4` (that needs a walk of length at least 7 with distinct elements), so they test only N1 and the first exits. The deep part (thresholds, crossing, `(⋆)`, Shapes A and B) is tested only on the planted families of `checks/zz_design.py` with hill-climbing moves; `max elements` reached: F 21, E 22 (bounds 22, 24 not reached with equality).

### 6.2 Sensitivity (mutations; each must fail)

Each mutation changes one step of the fragment in `refcheck.py` (environment or `mut_driver.py`); the rest of the check is unchanged. 150 s each.

| mutation | what it removes | family | walks | failures | failing assert |
|---|---|---|---|---|---|
| `noS` | the strict down-sets `S(a_1), S(a_2)` in `F^1` (N1) | allstrict | 652 | 420 | `eq:pa-not-below` |
| `noreverse` | the reversal in the second crossing case (N2) | all | 1,000 | 374 (= every walk in case 2) | N2(iv) |
| `onepair` | the second pair `h_3, h_4` of Shape B | cross | 252 | 110 | Shape B: `D` meets `A_P` |
| `margin2` | margins 6 -> 2 in `E_0, H_0` and the ranges | all | 880 | 0 | (not sensitive on this family) |
| `margin2` | same | margin2 | 10,920 | 911 | N2(i) |
| `stagefour` | thresholds at the third element (pairs may not be far) | all | 844 | 0 | (not sensitive on this family) |
| `stagefour` | same | far2 | 692 | 0 | (not sensitive: the first and last of three by position are still far there) |
| `near` | threshold pairs = first two of each order (not far) | far2 | 428 | 4 | `FR_l`/`FR_r` meets `U_P` (2), dually `ER_s`/`ER_t` misses `L_P` (2) |
| `near` | same | all | 696 | 0 | (not sensitive on this family) |

The first `near` counterexample (`m` = 187, length 135) also passes the unmutated check (exit Shape A).
Every step changed by the solver (N1, the reversal in N2) and three steps kept from the article (margins, far threshold pairs, two pairs in Shape B) are seen by the harness on at least one family; `margin2` and the far-pair mutations need their designed families, so the generic families alone would not detect them.

The first saved counterexample of each failing mutation (`logs/mut-*.ce1.json`, `m` = 179, 204, 415, 44) passes the unmutated check (`dbg_ce.py`: exits Shape A, Shape B, Shape B, C0 empty). So the asserts can fail, the failures are caused by the mutated step, and the unmutated fragment survives exactly these instances.
The `noreverse` result also shows that the second crossing case is not vacuous: it occurs as often as the first (374/374), so the reversal argument of N2 is needed.
My `noS` rate (420/652) is higher than the solver's (8/276); the two harnesses differ (the solver's program was not read), and the direction is the same.

### 6.3 Further unmutated runs

`mut_driver.py 75 40 601 none:<family>` (unmutated check, 75 s per family):

| family | walks | exits | failures |
|---|---|---|---|
| allstrict | 408 | Shape A 375 (all with `C_1 = ∅`), few classes, C0/R0 empty; cases 192/192 | 0 |
| ties | 480 | Shape A 204, Shape B 34×4, few classes 86, C0/R0 empty 78/78; cases 162/162; `C_1` up to 15 | 0 |
| two | 2,356 | all C0 empty | 0 |
| far2 | 312 | Shape A 254 (`C_1 = ∅`), few classes 42, C0/R0 empty 8/8; cases 148/148 | 0 |
| margin2 | 6,556 | C0 empty 5,572, `|A_P| ≤ 3` / `|B_P| ≤ 3` | 0 |
| local | 4,152 | C0 empty 4,144, small sets 8 | 0 |

In all, the unmutated check ran on 30,904 + 821,112 small walks and 152 + 852 + 308 + 408 + 480 + 2,356 + 312 + 6,556 + 4,152 = 15,576 planted walks (11 families), with 0 failures; Shape B was reached on families B, all, cross and ties (48 + 150 + 116 + 34 = 348 walks, 4 choices of the five classes each).

## 7. Minor points (optional wording repairs; none affects correctness)

1. Fragment line 137 (few classes of `R_0`): "is an E-formula as required, by `(†)`" leaves "misses `A_P`" implicit. Suggested: "... then `E^* \setminus \upp A_\kappa` is an E-formula with `S = E_0 \cup A_\kappa`; it contains `L_P` by `(\dagger)`, and it misses `A_P`, because every element of `R_0` is tied with an element of `A_\kappa`."
2. Fragment line 114: "Dually, every class of `R_0` ..." could cite `\cref{lem:pa-one}(b)`; otherwise `lem:pa-one(b)` is cited nowhere in the article (it is still used, through "dually").
3. Fragment line 138-139: the old sentence "The classes `\kappa_i` have no position in the tail" is used later ("so it misses `Pos[a']`"); immediate, but a half-sentence would help the reader.
4. Fragment line 66 (proof overview): "at most two more far pairs finish the proof" counts the far pairs added to the formula; the Shape B argument also uses the pair `a_1, a_2`. Accurate as written, slightly misleading.
Repairs 1-3 are applied in `referee-simplify-pa/pa-new-repaired.tex` (the solver's fragment with three sentences changed or added, nothing else).
Spliced by `ref_splice.py pa-new-repaired.tex proj2` into `tmp/referee-simplify-pa/proj2`: same five edits, no undefined reference, no lost label except `tab:pa-exits`; latexmk exit 0, no overfull box, 36 pages; saves 3,725 chars (instead of 3,941). `check-text.ps1`: 0 findings (also 0 on the solver's fragment).
5. If adopted: delete `\newcommand{\EP}` and `\newcommand{\win}` (unused), optionally drop "so `|A_P \cap \MB(x)| \leq 3`" from `lem:pa-one(c)` (no longer cited), and update the project notes (`O(n^30)`, 28 elements).

## 8. Exponent

`O(m^26)` for ZZ with P2 and `O(n^26)` for the open case are **worst-case** bounds for all instances (no promise class): the enumeration tests every F-formula (22 elements) and every E-formula (24 elements), `O(m^24)` choices, `O(m^2)` per test. The exponent is now set by the E-formula of Shape B (`8 + 12 + 4`), not by the F-formula.

## 9. Conclusion

- **spa-N1 holds.** Proved in Section 3 (four lines); the old EP machinery (`EP`, `win`, `S'`, old `lem:pa-atoms(c)`) is replaced by `S(a) = dn a \ [a]`, which is a subset of the old term and has the only two properties used. F-formula: 28 -> 22 elements.
- **spa-N2 holds.** Proved in Section 4; one application each of `lem:pa-one(a)` and `(b)` replaces the four-case orientation analysis and the "Positions of C_0" paragraph.
- **spa-frag holds.** Every result of main.tex 1547-1868 is still proved; labels intact except `tab:pa-exits` (uncited elsewhere); the spliced copy compiles without undefined references; 37 -> 36 pages, 3,941 characters saved (3,725 with the three optional wording repairs of Section 7, file `pa-new-repaired.tex`).
- **Exponent:** worst-case `O(m^26)` for ZZ with P2 and `O(n^26)` for the open case, for all instances (not a promise bound); the bottleneck is now the E-formula of Shape B (24 elements).
- **Length:** a compression of about 18 % of the replaced block, one page; not a much shorter proof (the solver says so too).
- Tests: 0 failures of the unmutated check on 867,592 walks (852,016 small exhaustive or sampled walks, 15,576 planted walks of 11 families); of the seven mutations, `noS`, `noreverse`, `onepair`, `margin2` and `near` fail on at least one family (`stagefour` never fails, it keeps the pairs far in practice; Section 6.2), and the failing instances pass the unmutated check.
- What the tests could not reach: the deep part of the proof is tested only on the planted families; exhaustive small instances never get past `|A_P| ≤ 3`. The formula sizes reached in tests are at most 21 (F) and 22 (E).
