# Referee report: min-formula, Lemma 3.1 and Lemma 3.3

Independent referee of two claims of `elegant/min-formula.md` (Section 3.1). Working file of an AI agent; written 2026-11-06.
Programs and logs: `elegant/referee-min-formula/` (`rcheck.py` checker, `t_*.py` tests, `logs/`).
Status: final (10:18). No process of this referee is left.

Read: `brief.md`, `min-formula.md`; `main.tex` lines 1215-1284 (def:zz-zz, def:zz-valid, lem:zz-valid), 1438-1606 (sec:pa-polynomial up to the proof of lem:pa-atoms).

## 1. Verdicts

| Claim | Verdict | One line |
|---|---|---|
| min-formula L3.1 | holds | `dn B_P = L_P` and `Q - up A_P = Q - U_P` are lem:pa-basic(a); no far pair gives at most three positions of one parity in an interval of length 4. |
| min-formula L3.3 | holds | Tie-free gives `Pos[a] = {pos a}` by lem:pa-basic(b) and lem:zz-valid(d); lem:pa-one(b) with `y = a` applies. The bound `|C(a)| <= 4` is true but not sharp: it is at most 3. The tie-free hypothesis is necessary (Section 3.3). |

## 2. Lemma 3.1 (trivial bounds)

**Statement.** A connecting down-set has a formula over at most `min(|A_P|, |B_P|)` elements, namely `dn B_P` and `Q - up A_P`. If `A_P` (or `B_P`) has no far pair, it has at most 3 elements.

**Re-derivation.**
1. lem:pa-basic(a): `U_P = up A_P` and `L_P = dn B_P` (every high is above a minimal high and every low below a maximal low, `Q` finite). So `D_1 = dn B_P = L_P` and `D_2 = Q - up A_P = Q - U_P`.
2. Both are down-sets (`dn S` and the complement of `up S`, def. in main.tex line 1218), and `L_P subseteq D_i subseteq Q - U_P` because `L_P cap U_P = emptyset` (lem:zz-valid(a)). By lem:zz-valid(a), `u in D_i`, `v notin D_i`, and `u`, `v` are connected in `G_{D_i}`.
3. `D_1 = cup_{b in B_P} dn b` uses `|B_P|` atoms `dn x`; `D_2 = cap_{a in A_P} (Q - up a)` uses `|A_P|` atoms `nup x`. Both atoms are in the solver's atom set. (With ties one representative per class suffices, so the bound is in fact the number of classes.)
4. No far pair in `A_P`: elements of `A_P` are highs, so their positions have one parity; `P` is shortest, so each element has one position and distinct elements have distinct positions (lem:zz-valid(d)). No far pair means all pairwise distances are `< 6`, hence `<= 4` (even). So all positions lie in `[p_min, p_min + 4]`, which holds at most 3 positions of one parity. Hence `|A_P| <= 3` and `Q - up A_P` has at most 3 atoms. Dually for `B_P` (lows, `dn B_P`).

Hypotheses used: `P` shortest (for lem:zz-valid(d), needed in step 4 only; steps 1-3 hold for any valid walk). Nothing else. No gap.

**Tests** (checker `rcheck.py`, which recomputes `A_P`, `B_P`, `L_P`, `U_P` from the definitions and checks `D_1 = L_P`, `D_2 = Q - U_P`, down-set, betweenness, `u`/`v`, connectivity in `G_D` by search, and `|A_P|, |B_P| <= 3` when there is no far pair): no failure in any run (Section 4).

## 3. Lemma 3.3 (two-sided contacts are local, tie-free)

**Statement.** No ties inside `A_P` and inside `B_P`. For `a in A_P`, if `b, b' in C(a) = B_P cap MA(a)` lie on opposite sides of `pos(a)`, then `|pos b - pos b'| <= 4`. Hence `C(a)` lies on one side of `pos(a)`, or every element of `C(a)` is at `pos(a) +- 1` or `pos(a) +- 3` and `|C(a)| <= 4`. Dually for `C'(b) = A_P cap MB(b)`.

### 3.1 Re-derivation of the main step
Let `p = pos b < pos a < pos b' = p'`.
1. `Pos[a] = {pos a}`: a high `e <= a` is tied with `a` and lies in `A_P` (lem:pa-basic(b): `e < a` contradicts `a in A_P`, so `a <= e`; a high strictly below `e` would be strictly below `a`). With no ties inside `A_P`, `e = a`. `a` has one position (lem:zz-valid(d)) and is never a low (a low `a` would give the high `a <= ` the low `a`, against validity). So the only high `<= a` is `a` itself, at `pos a in (p, p')`.
2. lem:pa-one(b) with `y = a`: hypotheses are `b, b' in B_P cap MA(a)` (true, they are in `C(a)`), `p < p'` (true), and "no high at a position outside `(p, p')` is `<= a`" (step 1). Conclusion `p' - p <= 4`.
3. I re-checked lem:pa-one(b) itself directly (not only as a dual): with common upper neighbours `w` of `b, a` and `w'` of `b', a`, the walk `x_0..x_p, w, a, w', x_{p'}..x_q` (`w, w'` high, `a` low) has edges with the lower end at the low position; a new high `w <= ` a kept low `f` gives `b < w <= f`, against `b in B_P`; `w <= a` is impossible as `a < w`; a kept high `<= a` is excluded by the hypothesis; kept pairs are fine since `P` is valid; `p' < q` since `b'` is a low. Its length `p + 4 + q - p'` is `>= q`. Correct.

Only "no two distinct elements of `A_P` are tied" is used for `C(a)`, and only "no two distinct elements of `B_P` are tied" for the dual. Each is implied by the stated hypothesis. In fact the per-element hypothesis "`a` is tied with no other high of `P`" suffices; this is what the checker tests.

### 3.2 Re-derivation of the consequence
Positions of `B_P` have the parity of `pos(a) + 1`. If `l, r in C(a)` with `pos l < pos a < pos r`, then `pos l <= pos a - 1`, `pos r >= pos a + 1`, and `pos r - pos l <= 4`, so `pos l >= pos a - 3` and `pos r <= pos a + 3`. Any left element `c` is compared with `r` (`pos c >= pos r - 4 >= pos a - 3`), any right element with `l`. So `C(a) subseteq {pos a - 3, pos a - 1, pos a + 1, pos a + 3}` (as positions; one element per position), `|C(a)| <= 4`. Correct.

**Repair (sharpening, optional).** The bound 4 is never attained: positions `pos a - 3` and `pos a + 3` are on opposite sides at distance 6, so both cannot occur, and `|C(a)| <= 3` in the two-sided case. The value 3 is attained (tests: two-sided `|C| = 3` occurs, `|C| = 4` never). With this, the "consequence" paragraph of min-formula 3.1 gives `2 + 6 = 8` elements instead of `2 + 8 = 10`.

### 3.3 The tie-free hypothesis is necessary (counterexample without it)
`t_tieexample.py` (log `logs/tieexample.txt`): `zz_design.Design`, word `E1 F2 E3 F4 E5 F6 E7 F8 E9` (walk `u E1 F2 ... E9 t v`, length 11), every low below every high, contacts `F2, F8 in C(E5)` (a private top witness each), and `E5` tied with `E9` (or with `E1`). P2 holds, `P` is shortest (exact solver), and `F2`, `F8` are on opposite sides of `E5` at distance 6. Without the tie the solver finds a walk of length 9 (the detour of lem:pa-one(b)). Larger variants reach distance 10 (`E7`, contacts `F2, F12`, tie with `E13`). In the planted families with ties the conclusion fails with spans up to 258 (Section 4). So the lemma cannot be extended to ties as stated; a class of `A_P` with positions on both sides of the contacts blocks the detour.

## 4. Tests

All instances: `Inst.validate()` (from `checks/zz_core.py`, imported read only), P2 asserted, every walk checked is shortest by the exact solver `shortest_walk` (or is one of the walks listed by `all_shortest` at the shortest length). Each walk is checked as given, reversed, and on the reversed instance (which exchanges `A_P` and `B_P`, `C` and `C'`), except where noted.

- **Exhaustive, all instances with `m <= 6` elements** (`t_exhaustive.py`; every preorder with `u` below all, `v` above all, `u < v`, one per isomorphism class of the other elements, every set `R` of strict pairs, every shortest walk up to 30 and their reversals): `m = 6`: 69 orders, 298868 instances with P2, 218432 yes-instances, 501460 walks; `m <= 5`: 7316 walks. No failure (`logs/exh5.txt`, `logs/exh6.txt`). Limitation: with `m <= 7` a shortest walk has length at most 5, so no far pair exists and two-sided contacts have span 2 or 4; both claims hold there for trivial reasons. This range checks the definitions and the checker, not the substance.
- **Planted families of `zz_design.py`** (`t_bases.py`, 3 seeds per base, `logs/bases.txt`): all 13 bases pass. Only `allstrict`, `local`, `far2`, `two` give a tie-free `P`; the zipper-based bases (`A`, `B`, `stair`, `ties`, `small`, `mix`, `cross`, `kappa`, `margin2`) have tied classes `A*`, `B*`, and there the conclusion of L3.3 fails for tied `a` (not a counterexample: the hypothesis fails).
- **Hill climbing on the planted families** (`t_planted.py`, design and instance moves of `checks/run_planted.py` imported read only, plus own attacks `far2S/far2T` = two contacts of `a` on opposite sides at walk distance `>= 6`, `near2S/near2T` = at distance `<= 4`, `tieS/tieT` = tie `a` with a far high, then the far attack): see numbers below.
- **Random instances** (`t_random.py`, own generator independent of `zz_design`: planted walk of length 9-31, random relations, contacts by private witnesses concentrated around a centre, random strict edges, P2 repair; checks every shortest walk of the instance, up to 10): see numbers below.
- **The solver's designs** (`t_designs.py`, all 25 `min-formula/runs/*.json`, built with its `gen.Abs`, imported read only; `logs/designs.txt`): all valid, P2, `P` shortest, all checks pass; contacts are one-sided in every one (block designs), as min-formula 3.5 says.

- **Structured exhaustive family** (`t_struct.py`, `logs/struct11.txt`, `logs/struct15.txt`): alternating word `E1 F2 ... ` of odd length `n = 5..15`, all low-high pairs strict, one core element `x`, **every** subset of the opposite core elements as contacts of `x`, and `x` untied or tied with each other element of its type. 36384 walks checked (P and the reversed instance), no failure. Every design with two-sided contacts at distance `>= 6` and `x` untied has `P` not shortest (none survived); with `x` tied, 4288 such designs keep `P` shortest (spans up to 12). Two-sided tie-free cases: 192 for `C(a)`, spans 2 and 4, `|C| = 3` in 72 of them, never 4.

Final numbers of the long runs (all `FAILURES: none`):

| Run | Walks checked | Tie-free two-sided `C(a)` / `C'(b)` | Spans (tie-free) | `|C|` (tie-free, two-sided) | Attacks at distance `>= 6`, tie-free | Without the hypothesis |
|---|---|---|---|---|---|---|
| `t_planted.py 11 900 40 allstrict,local,far2,two notie` (`logs/planted-notie-11.txt`) | 22364, all tie-free, 22356 with a far pair | 5062 / 5062 | 2 (2072), 4 (2990) | 2: 4390, 3: 672, 4: 0 | `far2S` 496 rejected, 0 accepted; `far2T` 500 rejected, 0 accepted | not reached (tie moves rejected) |
| `t_planted.py 12 900 30 every` (`logs/planted-all-12.txt`) | 23388 (624 tie-free), 13-14 seeds per base | 2032 / 2032 | 2 (388), 4 (1644) | 2: 1058, 3: 974, 4: 0 | (tie attacks allowed) | conclusion fails 268122 times, largest span 258 |
| `t_random.py 21 600 0.3` (`logs/random-21.txt`) | 140190 (25582 instances; shortest lengths 1-13, mostly 5-7) | 785 / 785 | 2 (209), 4 (576) | 2: 740, 3: 45, 4: 0 | n/a | 10 two-sided cases, none with span `> 4` |

L3.1b in these runs: 22356 + 23334 + 145 walks with a far pair; whenever there was no far pair, `|A_P|, |B_P| <= 3` (counts 1, 2, 3 all occur, e.g. 16841 with 3 in `t_random`).
`logs/planted-test.txt` is a 40 s trial of an earlier version of the checker (spans listed one by one); same outcome.

What the tests could not reach: the exhaustive range (`m <= 6`) is too small for far pairs; the long walks come from planted or random families, which may miss structures that no generator produces. The claims rest on the proofs of Sections 2 and 3, which I re-derived; the tests only failed to refute them.

## 5. Processes
- 09:59:21 PID 21816 `t_exhaustive.py 6` (ended by itself, 30 s).
- 10:02:28 PID 3356 `t_planted.py 11 900 40 logs/planted-notie-11.txt allstrict,local,far2,two notie` (ended by itself, 10:17).
- 10:02:28 PID 19068 `t_planted.py 12 900 30 logs/planted-all-12.txt every` (ended by itself, 10:17).
- 10:04:49 PID 29848 `t_random.py 21 600 logs/random-21.txt 0.3` (ended by itself, 10:15).
- Foreground: `t_bases.py`, `t_designs.py`, `t_tieexample.py`, `t_struct.py 11`, `t_struct.py 15`. No process was stopped; none is left.

## 6. Summary for the solver
- L3.1 holds; L3.3 holds; both are short consequences of lem:pa-basic, lem:pa-one(b) and lem:zz-valid(d), whose hypotheses are met.
- Repair of L3.3 (optional): in the two-sided case `|C(a)| <= 3`, not 4.
- Ties: L3.3 is false without the tie-free hypothesis (Section 3.3), so any use of it in a proof of the general case must handle classes of `A_P` with several positions separately.
- Effect on the exponent: none. L3.1 bounds the formula by `min(|A_P|, |B_P|)`, which is unbounded; L3.3 bounds only two-sided contact sets, while the hard designs found by the solver have one-sided contact sets only. Neither lemma gives a bounded formula, and min-formula does not claim one.
