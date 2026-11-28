# Solver min-formula: how many elements does a description of the down-set need?

Working file of an AI agent; nothing here is a result until an independent referee has read it. Programs: `min-formula/`. Logs: `min-formula/runs/`.
Status: partial (session interrupted once at about 10:12 on 2026-11-02, resumed 20:06; third session 2026-11-06 09:38-09:55, no process left). Labels: proved, tested, conjecture.
Short state (2026-11-06): over the atoms `dn, nup, S, T, EP, FR, ER` and all walks, tie-free instances need **4 distinct elements** (`k4-b`, `k4-c`: no 3-element formula, trivial bound 5 and 6) and **5 slots** (`cost5-a`); no instance needing 5 distinct elements was found; no bound is proved. Details: Sections 3.3-3.6 and 5.

## 0. State

### Programs
- `mf_core.py`: class `Measure`: exact least formula in the free grammar by a Pareto dynamic programme on values `(D cap B_P, D cap A_P)`; union and intersection are monotone for domination, so only maximal values per cost are kept. Atoms: `dn x`, `Q - up x`, `S(x) = dn x - [x]`, `T(x) = Q - (up x - [x])`, `EP(x)`, `FR(x, y)`, `ER(x, y)`. Cost = element slots of the tree.
- `gen.py`: hub-free planted instances (class `Abs`), `sa.py`: adversarial annealing, `t_base*.py`, `t_block.py`: first measurements.

### Findings so far
1. **Tested.** All planted bases of `zz_design.py` have a formula with **one or two elements** (one seed per base, 13 bases): `S(a)` for a high `a` of the block `A*`, or `EP(a)`, without strict atoms; `allstrict` needs 2. So these families reach Shapes A, B of the proof but are trivial for the free grammar.
2. **Proved (one line).** For `a in A_P`, the set `S(a) = dn a - [a]` is a down-set that misses `U_P` and contains every `b in B_P` with `b < a`. So `EP` and `S'` can be dropped from `F^1`: this saves six elements of the F-formula at once.
3. Tie-free case: see Section 3 (to be written): `R_0 x C_0` is all strict.
4. **Tested (2026-11-02 runs, `runs/sa11, sa12, sa21, sa22`).** Adversarial annealing over hub-free planted instances (ties and strict pairs mutated, P shortest by the exact solver, P2 asserted), about 200 s each, 82k-229k evaluated designs per run: the least free formula never exceeded **3** (histogram of the best costs: cost 1 in about 70%, cost 2 in about 25%, cost 3 in about 3%). Example of cost 3: `runs/sa21.txt.best.json`, `dn(F2) | (FR(E5,E5) & EP(F3))`, `|B_P| = |A_P| = 4`.

### Session 2026-11-06 (resumed)
Plan: (a) longer and larger annealing runs (20 min each) to see whether cost 4 appears; (b) Section 3: a proof attempt for the tie-free case; (c) ties.
5. **Tested: the least formula reaches 4 (counterexample to "at most 3").** Run `sa33` (annealing restarted from the cost-3 design) found at 12 s the design `runs/cost4-a.json` (saved copy): word `FFFFEEEEE`, all nine core classes distinct (no ties inside `A_P cup B_P`), `|B_P| = 4`, `|A_P| = 5`, `m = 50`, walk length 21. Least formula for `P` (Pareto programme, exact): cost 4, `dn(F3) | (FR(E5,E5) & (dn(F1) | EP(E8)))`.
   New program `allwalk.py` (brute force over distinct values of all formulas of cost `<= 4` over the same atoms, connectivity tested in `G_D` directly, so it covers every valid walk, not only `P`): no connecting down-set of cost 1, 2 or 3 (160 distinct candidate down-sets tested); cost 4 is reached, e.g. by `dn F0 cup dn F1 cup dn F2 cup dn F3` (the four lows). Log `runs/allwalk-cost4-a.txt`. So **k = 3 is refuted over the whole atom set, even with ties excluded**; the example does not refute k = 4, because `|B_P| = 4` there.
   Second design `runs/cost4-b.json` (from `sa33` at 72 s): word `FFFFFEEEEE`, ten distinct core classes, `|B_P| = |A_P| = 5`, `m = 63`; least for `P`: 4, `T(F1) & nup(E6) & (EP(F3) | FR(E7,E7))`; over all walks (`allwalk.py`, 428 distinct down-sets tested): none of cost `<= 3`, cost 4 by `dn F1 cup dn F3 cup (EP(F2) cap FR(E7,E7))` (indices shifted by 2 in the log: element `p + 2` is core position `p`). Log `runs/allwalk-cost4-b.txt`.
Background runs started 09:41:48, 1100 s each: PID 9660 `sa.py 31 1100 12 22 runs/sa31.txt 1`; PID 37412 `sa.py 32 1100 18 28 runs/sa32.txt 1`; PID 19048 `sa.py 33 1100 8 20 runs/sa33.txt 1 runs/sa21.txt.best.json` (restarts from the cost-3 design).
09:44: PID 37412 (slow, best 3) stopped by PID; PID 15092 started: `sa.py 34 900 8 20 runs/sa34.txt 1 runs/cost4-b.json`.
09:45: PID 9660 (random restarts, best 3 after 210 s, 172k designs) stopped by PID; PID 30104 started: `sa2.py 35 900 30 runs/sa35.txt runs/cost4-b.json` (new `sa2.py`: restarts from the best design, score `1000 cost + 10 min(nb, na) + pureF + pureE`, so it climbs in size; designs of cost `>= 5` saved as `runs/sa35.txt.cost5.json`).

## 3. Tie-free case

Here *tie-free* means that no element of `A_P cup B_P` is tied with another element (fillers tied with `u` or `v` are allowed, as in `gen.py`). Notation of the article: `C(a) = B_P cap MA(a)`, `C'(b) = A_P cap MB(b)`, `win(a) = A_P cap MB(a)`.

### 3.1 What is proved

**Lemma 3.1 (trivial bounds; proved).** A connecting down-set has a formula with at most `min(|A_P|, |B_P|)` elements: `dn B_P` and `Q - up A_P`. If `A_P` has no far pair, then `|A_P| <= 3` (positions of one parity, pairwise distance at most 4), so at most 3 elements suffice; dually for `B_P`.
*Proof.* `dn B_P = L_P`, and `Q - up A_P = Q - U_P` (every high lies above an element of `A_P`), both lie between `L_P` and `Q - U_P`.

**Lemma 3.2 (S-atom; proved, finding 2).** For `a in A_P`, `S(a) = dn a - [a]` misses `U_P` and contains `B_P cap dn a`. Dually `T(b) = Q - (up b - [b])` contains `L_P` and misses `A_P cap up b`.

**Lemma 3.3 (two-sided contacts are local; proved, tie-free).** Let `a in A_P`. If `b, b' in C(a)` lie on opposite sides of `pos(a)`, then `|pos b - pos b'| <= 4`. Hence either `C(a)` lies on one side of `pos(a)`, or every element of `C(a)` is at position `pos(a) +- 1` or `pos(a) +- 3`, and `|C(a)| <= 4`. Dually for `C'(b)`.
*Proof.* Let `p = pos b < pos b' = p'`. A high `e <= a` of `P` has `pos(e) in Pos[a]` (`lem:pa-basic`(b)); in the tie-free case `Pos[a] = {pos a}` (a shortest walk visits `a` once as a high, and never as a low since `a <= a`). As `p < pos a < p'`, no high at a position outside `(p, p')` is `<= a`, and `lem:pa-one`(b) with `y = a` gives `p' - p <= 4`. If `l, r in C(a)` with `pos l < pos a < pos r`, then `pos a - 3 <= pos r - 4 <= pos l` and `pos r <= pos l + 4 <= pos a + 3`; every element of `C(a)` on the left is compared with `r` and every one on the right with `l`, and positions of `B_P` have the parity of `pos(a) + 1`.

Consequence (proved, but weak): if `a_1, a_2` is a far pair whose contact sets are both two-sided, then `FR(a_1, a_2) cup dn(C(a_1) cup C(a_2))` works with at most `2 + 8 = 10` elements. One-sided contact sets are unbounded, and they are exactly what the block designs below use (all lows left of all highs: then `lem:pa-one`(b) never applies to `C(a)`, and `lem:pa-two` never applies, as it needs an element of `A_P` left of an element of `B_P`).

### 3.2 What is tested, measured in slots (superseded in part by 3.3 and 3.4: slots reach 5; distinct elements reach 4)
- Cost-4 designs, all tie-free and all *block* designs (word `F^n E^n`, or nearly so): `runs/cost4-a.json` (`|B_P| = 4`), `runs/cost4-b.json` (`|B_P| = |A_P| = 5`), `runs/rand-s1-t0.json` (random block matrix, `n = 5`). For the last two the least over **all** walks (`allwalk.py`) is 4 while the trivial bound is 5; for all three no down-set of cost `<= 3` connects (852, 428, 160 distinct down-sets tested).
- Random block matrices without strict pairs (`t_rand.py`, `runs/rand1.txt`): 11 of 12 are rejected because `P` is not shortest; the walk-shortness is the binding constraint, so random matrices are not the way to grow `n`.
- Climbing annealing `sa2.py` (`runs/sa35.txt`): reached `|B_P| = 7`, `|A_P| = 8` (`m = 122`) at cost 4, e.g. `EP(E14) | S(E8) | (EP(F3) & FR(E10,E10))`; at 150 s it reached 5 slots (`cost5-a`, Section 3.3; histogram at 303 s: 1:71, 2:3321, 3:22038, 4:34994, 5:12333).

### 3.3 Correction (09:50): slots versus distinct elements
`Measure` and `allwalk.py` count atom *slots* with multiplicity. The exponent counts *distinct* elements (the algorithm enumerates tuples of elements and a constant number of formula shapes over them). New program `distinct.py`: for every set `X` of `k` elements, the whole lattice generated by the atoms on `X` (all `dn, nup, S, T, EP, FR, ER` on elements and pairs of `X`, closed under union and intersection) is tested for connectivity in `G_D` (so all walks count).
- `runs/cost5-a.json` (from `sa35`, word `F^6 E^6`, tie-free, `|B_P| = |A_P| = 6`, `m = 88`): **no formula with at most 4 slots** connects (`allwalk.py`, 1435 distinct down-sets; log `runs/allwalk-cost5-a.txt`); the least formula for `P` has 5 slots, `S(E8) | (EP(E10) & (FR(F4,F4) | (EP(E8) & nup(E9))))`, but only 4 distinct elements.
- Distinct core elements (`distinct.py ... core`): `cost4-a`, `cost4-b`, `cost5-a` all need exactly **3** (none with 2 core elements; found `{F1, F2, F3}`, `{F0, F4, E6}`, `{F0, F4, E7}`).
So: **k = 4 slots is refuted (tested), but in distinct elements every design found so far needs at most 3.** Finding 5's sentence "k = 3 is refuted" holds for slots only. The annealing objective must be the distinct count (next step).
Processes: 09:49:56 PIDs 19048 (`sa33`) and 15092 (`sa34`) stopped by PID (both stuck at 4 slots); started PID 14000 `sa3.py 41 600 30 runs/sa41.txt runs/cost5-a.json` and PID 39300 `sa3.py 42 600 30 runs/sa42.txt runs/cost4-b.json` (new `sa3.py`: annealing on the distinct-core measure, score `1000 k + 100 (9 - min(9, cnt)) + min(nb, na)`, designs with `k >= 4` saved as `runs/sa4*.txt.k4.json`). PID 30104 (`sa35`, slots) still running until about 10:00:40.
09:50:13: PIDs 14000, 39300 stopped by PID (their score drifted to designs with `min(nb, na) <= k`, where `k` is trivial); `sa3.py` now subtracts 1500 when `min(nb, na) <= k`. Started PID 1496 `sa3.py 43 540 30 runs/sa43.txt runs/cost5-a.json` and PID 26968 `sa3.py 44 540 30 runs/sa44.txt runs/cost4-b.json` (end about 09:59:15).

### 3.4 Distinct elements: k = 3 is refuted (tested, 09:50)
`runs/k4-a.json` (found by the first `sa3` run, PID 39300, before the score fix): word `F^4 E^4`, tie-free, no strict pair, `m = 42`, walk length 19. Matrix (rows `F`, columns `E`; `A`: `f in C(e)`, `B`: `e in C'(f)`):
```
       E4  E5  E6  E7
   F0   B   B   A   B
   F1   A   A   B   B
   F2   A   B   A   A
   F3   B   B   B   A
```
`distinct.py runs/k4-a.json 4 all` (every element of `Q`, every formula over the atoms on the chosen elements, all walks): **no set of 3 elements works**, 4 elements do (`dn F0 cup ... cup dn F3`); log `runs/distinct-k4-a.txt`. `allwalk.py`: no formula with `<= 3` slots. So the least number of distinct elements is 4 here, equal to the trivial bound `min(|B_P|, |A_P|) = 4`. **k <= 3 is false; k <= 4 is not refuted** (it needs a design with `min(|B_P|, |A_P|) >= 5` and no 4-element formula).
09:50:59: PID 30104 (`sa35`, slot measure; best 5 slots, histogram 1:71, 2:3321, 3:22038, 4:34994, 5:12333 at 303 s) stopped by PID; PID 17600 started: `sa3.py 45 480 30 runs/sa45.txt runs/k4-a.json` (grow `k4-a` while keeping 4).
`runs/k4-b.json` (from `sa43` at 27 s): word `F^5 E^5`, tie-free, one strict pair, `|B_P| = |A_P| = 5`, `m = 60`. Matrix:
```
       E5  E6  E7  E8  E9
   F0   B   B   B   A   A
   F1   A   B   B   A   A
   F2   s   B   A   A   A
   F3   A   A   B   A   A
   F4   B   A   B   B   B
```
`distinct.py runs/k4-b.json 3 all`: no set of 3 elements of `Q` works (674 distinct down-sets tested, 0.6 s; log `runs/distinct-k4-b.txt`); 4 core elements work (`sa3`). So the least is **4 < 5 = trivial bound**: a genuine (non-trivial) instance with `k = 4`.

### 3.5 Observations for a proof (not proved)
- All designs with a large least formula are *block* designs (all of `B_P` left of all of `A_P` on `P`). There `lem:pa-one`(b) never bounds `C(a)` (Lemma 3.3: contact sets are one-sided), and `lem:pa-two` as stated never applies (it needs an element of `A_P` left of an element of `B_P`).
- The binding constraint is a **mirrored two-detour** shortcut, which `lem:pa-two` does not state: random block matrices are rejected (11 of 12 for `n = 5..7`, `why.py`, seed 7: 4 of 4) because of walks such as `u s F0 w E7 w' F4 s t E5 z F2 z' E9 t v`, i.e. first a detour `F0 -> E7 (as a low) -> F4` over `F0, F4 in C(E7)`, then a detour `E5 -> F2 (as a high) -> E9` over `E5, E9 in C'(F2)`. This is `lem:pa-two` with the two detours in the other order (the a-detour before the h-detour); the nine checks of its proof go through unchanged in this order (checked by reading, not by a referee). In a block design with lows two positions apart, it says: for a non-strict cell `(h, a)`, if `h` lies strictly inside the span of `C(a)` and `a` strictly inside the span of `C'(h)`, the two spans (in index units) sum to at most 4.
- The first sets found by `distinct.py` contained the first and the last element of `B_P` (`{F0, F4, E6}`, `{F0, F4, E7}`), which suggested "a far pair of extremes plus one element". **Refuted by listing** (`list_sets.py`, logs `runs/sets-k4-b.txt`, `runs/sets-cost5-a.txt`): in `k4-b` none of the 22 working 4-sets contains both `F0` and `F4`; working sets include `{E5, E6, E7, E8}` and `{F1, F2, F3, F4}` (all but one element of one side). In `cost5-a` 7 working 3-sets, e.g. `{E8, E9, E10}`, `{F1, F3, F4}`. No uniform pattern is visible yet.

## 4. Next steps
1. Grow the non-trivial `k = 4` design `k4-b` (`sa3.py` from `runs/k4-b.json`, larger `rmax`) and look for `k = 5` with `min(|B_P|, |A_P|) >= 6`; verify every candidate with `distinct.py ... all`.
2. If `k` stays at 4: prove the block case from the mirrored two-detour constraint (the matrix has no two crossing wide spans), then the mixed words.
3. Ties (`zz_design` `ties`, `mix`) with `distinct.py`: not started.
Validation (09:53): for `k4-a` and `k4-b`, `Inst.validate()` passes (preorder, `u <= x <= v`, `u < v`, every edge strict), `p2()` holds, `P` is a valid walk, and the exact solver finds no shorter walk (budget `10^6`). The lower bounds of 3.4 do not use the shortness of `P`: they need only a yes-instance with P2 and the exhaustive `distinct.py ... all` search.
`runs/k4-c.json` (from `sa45` at 83 s): word `F^5 E^6 F` (not a pure block: one low after the highs), tie-free, `|B_P| = |A_P| = 6`, `m = 79`, walk length 23. Matrix:
```
       E5  E6  E7  E8  E9 E10
   F0   A   A   B   B   A   A
   F1   A   A   A   B  sA   B
   F2   B   B   B   A   A   A
   F3   A   B   A   B  AB   A
   F4   s   B   B   B   A   s
  F11   B   B   B   B   B   s
```
No set of 3 elements of `Q` works (`distinct.py ... all`, 1322 down-sets, log `runs/distinct-k4-c.txt`); 4 core elements work. Least **4**, trivial bound 6.
09:52:56: PID 26968 (`sa44`, best `k = 3` after 136 s, histogram 1:88, 2:1801, 3:3274, 4:19) stopped by PID; PID 12984 started: `sa3.py 46 360 32 runs/sa46.txt runs/k4-c.json` (ends about 09:58:56). Running: PIDs 1496 (`sa43`, ends about 09:59:15), 17600 (`sa45`, ends about 09:59:00), 12984 (`sa46`).

### 3.6 Slots versus distinct elements: what the exponent needs
An algorithm "enumerate `k`-tuples of elements, then test a fixed finite list of formula trees over their atoms" has exponent `k + 2` only if the **number of slots** (tree size) is also bounded, since the list of trees grows with it. The slot measure grows faster than the distinct measure in the designs: `cost5-a` needs 5 slots (no formula with `<= 4` slots, `allwalk.py`) but only 3 distinct elements. Alternatively, for a fixed tuple `X` one can test the whole lattice `L(X)` generated by the atoms on `X` (as `distinct.py` does): every member is a union of the sets `J_x = cap {G in atoms(X) : x in G}`, `x in Q`, so `|L(X)| <= 2^(number of distinct J_x)`, which is at most `2^(2^g)` with `g = 7k + k^2` generators: constant for fixed `k`, but galactic; in all runs the closure had at most a few thousand members. A polynomial test "does `L(X)` contain a connecting down-set" without enumerating `L(X)` is open (idea: for a down-set `Z`, the largest member of `L(X)` inside `Z` is `cup {J_x : J_x subseteq Z}`).

## 5. End of session 2026-11-06

**Proved** (short proofs in Section 3.1, not refereed): Lemma 3.1 (trivial bounds: `min(|A_P|, |B_P|)` elements; at most 3 when one side has no far pair), Lemma 3.2 (`S(a)` and `T(b)`), Lemma 3.3 (tie-free: contacts on both sides of `pos(a)` are within distance 3 of `a`, so `|C(a)| <= 4` unless `C(a)` is one-sided). Nothing proved gives a bounded formula.

**Tested (all walks, exhaustive over formulas, instances validated):**
- `k <= 3` distinct elements is **false** even without ties: `k4-a` (`4 x 4`, least 4 = trivial), `k4-b` (`5 x 5`, least 4 < 5), `k4-c` (`6 x 6`, least 4 < 6). In every one no set of 3 elements of `Q` gives a connecting down-set by any formula over the atoms `dn, nup, S, T, EP, FR, ER`.
- Slots: at least 5 needed in `cost5-a` (3 distinct elements suffice there).
- No design with least distinct count `>= 5` was found (`sa3.py` runs `sa43, sa45, sa46`, numbers below).

**What would change in the article:** nothing yet. If `k <= 4` (distinct, with bounded tree size) were proved, the exponent would drop from 30 to 6; the designs show that no argument can give fewer than 4 elements over this atom set, so the best possible exponent of this method is 6.

**New exponent:** none.

**What failed and why:** (1) "every planted base has a 1-2 element formula" does not extend: adversarial block designs (all lows of `P` left of all highs) need 4; the planted families of `zz_design.py` are easy because their contact sets are not one-sided. (2) The guess "a far pair of extreme lows plus one element" is refuted by the list of working sets. (3) Random block matrices are mostly not shortest because of the mirrored two-detour shortcut (Section 3.5), so random constructions do not scale; annealing does.

Final run numbers (all stopped by PID at 09:54:11; no process of this solver is left): `sa43` (from `cost5-a`): best `k = 4` at `5 x 5` (`k4-b`), no `k = 5`; `sa45` (from `k4-a`): best `k = 4` at `6 x 6` (`k4-c`), no `k = 5`; `sa46` (from `k4-c`, 33 s of evaluations): histogram of `k` over 1331 valid designs 1:29, 2:625, 3:667, 4:10, no `k = 5`. The `sa3` score caps the number of working `k`-sets at 9, so it has no gradient among `k = 4` designs; the next run should use the full count of working 4-sets (fewer = harder) and larger designs (`n >= 8`).
Programs added this session: `allwalk.py` (slots, all walks), `distinct.py` (distinct elements, all walks, lattice closure), `list_sets.py`, `sa2.py`, `sa3.py`, `show.py`, `t_rand.py`, `why.py`. Designs: `runs/cost4-a.json`, `cost4-b.json`, `cost5-a.json`, `rand-s1-t0.json`, `k4-a.json`, `k4-b.json`, `k4-c.json`.
