# Solver k5-hunt: is there a yes-instance that needs 5 distinct elements?

Working file of an AI agent; nothing here is a result until an independent referee has read it. Programs: `k5-hunt/`. Logs: `k5-hunt/runs/`.
Status: final for this session (2026-11-06, about 10:25-11:15). Short state: no instance needing 5 distinct elements found; record design `runs/best-desc21-cnt5.json` has least 4 with only 5 working 4-sets; Lemma 1.1 (separation form) gives an exact, fast, uncapped test.
Question: a yes-instance of ZZ + P2 such that no set `X` of 4 elements of `Q` generates, over the atoms `dn, nup, S, T, EP, FR, ER` on `X` (closed under union and intersection), a down-set `D` with `u`, `v` connected in `G_D`. Such an instance refutes `k <= 4` for this atom set.

## 0. State
- Read: `brief.md`, `min-formula.md` (whole), `referee-min-formula.md` (whole), `min-formula/{distinct,sa3,gen,list_sets}.py`, `checks/zz_core.py` (class `Inst`).

## 1. A fast exact test (proved; program `k5-hunt/kh_core.py`)

**Lemma 1.1 (separation form; proved).** Let `G` be a finite family of down-sets of `(Q, <=)` and `L` its closure under union and intersection. `L` holds a down-set `D` with `u in D`, `v notin D`, `u`, `v` connected in `G_D` iff some valid walk `W` has: for every maximal low `l` of `W` and every minimal high `h` of `W` some `g in G` has `l in g`, `h notin g` ("`g` separates `(l, h)`").
*Proof.* (if) `D = cup_l cap_h g_{l,h}` is in `L` and is a down-set. Every maximal low is in `D`, so `L_W = dn(lows) subseteq D`. A minimal high `h` misses every term `cap_h' g_{l,h'}` (it misses `g_{l,h}`), so `h notin D`; every high is above a minimal high and `D` is a down-set, so `D cap U_W` is empty. By lem:zz-valid(a), `u`, `v` are connected in `G_D`. (only if) A `u`-`v` path of `G_D` is a valid walk `W` (lows in `D`, highs outside, so no high is `<=` a low). By distributivity `D = cup_i cap_{g in S_i} g` with `S_i subseteq G`. A maximal low `l in D` lies in some term `cap_{S_i}`; a minimal high `h notin D` misses that term, so some `g in S_i` contains `l` and misses `h`.

**Lemma 1.2 (frontier; proved).** If `L_W subseteq L_W'` and `U_W subseteq U_W'`, then the condition of 1.1 for `W'` implies it for `W`: a maximal low `l` of `W` is `<=` a maximal low `l'` of `W'`, a minimal high `h` of `W` is `>=` a minimal high `h'` of `W'`, and `g_{l',h'}` contains `l` and misses `h` (down-set). So only walks with Pareto-minimal `(U_W, L_W)` matter. The search `frontier()` visits states `(x, label, U, Dn)` (`U` up-closure of the highs so far, `Dn` down-closure of the lows) with dominance per state and against the entries already found at `v`; a dominated state has only dominated completions (closures only grow and its allowed moves are a subset), so the result is exactly the Pareto-minimal set.

**Lemma 1.3 (representatives; proved).** Two elements with the same separation masks of their seven one-element atoms and the same `sF(x) = MA[x] cup UP[x]`, `sE(x) = MB[x] cup DN[x]` are interchangeable in every set `X` (`FR(x, y) = dn(Q - sF(x) - sF(y))`, `ER(x, y) = Q - up(Q - sE(x) - sE(y))`), and "`X` works" is monotone in `X`. So the least `k` over all of `Q` equals the least `k` over one representative per such group (`all_reps`).

So a set `X` works iff the pairs `need(W) = maxlows(W) x minhighs(W)` of some frontier walk `W` are all separated by atoms on `X`. The test is a few bit operations per set; the count of working `k`-sets is vectorised (numpy). No cap: `distinct.py` closes the lattice up to 20000 members, `kh_core` needs no closure.
**Tested agreement:** on the saved designs `k4-a, k4-b, k4-c, cost4-a, cost4-b, cost5-a, rand-s1-t0` the least `k` and the counts agree with `distinct.py` and `list_sets.py` (4, 4, 4, 3, 3, 3, 3; 22 working 4-sets in `k4-b`, 7 working 3-sets in `cost5-a`), and over all of `Q` the representatives are only 10-14 groups (`t_check.py`). `t_cross.py 1 150`: 150 random block designs (n = 3..6, ties, strict pairs, up to 6 frontier walks): least `k` and capped counts agree with `sa3.dist_k` (lattice closure, independent) in 150 of 150; for each, the explicit down-set `cup_l cap_h g_{l,h}` of a working set is a connecting down-set (`Inst.connected_in_GD`) in 150 of 150.
In every saved design the frontier has **one** walk, `P` itself; then the question is a covering problem on the matrix `B_P x A_P`.

### Remark 1.4 (slots are bounded by the distinct count; proved)
On a set `X` of `k` elements there are at most `g = 7k + k(k - 1)` atoms (`g = 40` for `k = 4`). Every member of `L(X)` is a union of intersections of atoms (distributivity), and there are at most `2^g` distinct intersections, so every member has a formula with at most `g 2^g` slots. So a bound on the distinct count alone gives a fixed finite list of formula trees per tuple, and exponent `k + 2` (with a galactic constant), which answers the caveat of min-formula 3.6. Lemma 1.1 gives the practical form: `cup_{l} cap_{h} g_{l,h}` over the maximal lows and minimal highs of one walk.
Independent checks of the record design: `min-formula/distinct.py runs/best-desc21-cnt5.json 3 all` (lattice closure, every element of `Q`): no set of at most 3 elements works (644 down-sets tested, no cap reached); `sa3.dist_k` on the core elements: least 4, count at least 9 (capped), consistent with the 5 working sets over representatives, each of which has a twin with `E7` in place of `F1` (10 core sets).
- Tied copies (`tieins.py`, `runs/tieins1.txt`): of the 90 designs obtained by inserting a tied copy of one core element of the record design at any position (block and mixed words), 1 keeps `(k, cnt) = (4, 5)`, 2 have `(4, 14)`, the other 87 drop to `k = 3`. A tied copy adds positions and atoms but not hardness here.
- 11:06:19 PID 37376 (`sa17`, soft from `best-sa11-cnt6`: 18.9k iterations in 200 s, histogram of `k` 1:1648, 2:3395, 3:7493, 4:5472, best 6 working 4-sets, no `k = 5`) stopped by PID; PID 33300 started: `multistart.py 31 330 5 40 runs/ms31.txt` (steepest descent with plateau moves and tabu, 40 steps, from random `5 x 5` block designs; end about 11:12).

## 2. Searches

### Processes
- 10:48:50 PID 24144 `sa_k5.py 11 1200 6 12 runs/sa11.txt ../min-formula/runs/k4-c.json`; PID 8152 `sa_k5.py 12 1200 5 12 runs/sa12.txt ../min-formula/runs/k4-b.json` (end about 11:09). `sa_k5.py`: score `1000 k - cnt` (cnt = uncapped number of working `k`-sets over the representatives of all of `Q`), moves of `gen.mutate`, tie and untie moves, insertion and deletion of core elements (sizes `NMIN..NMAX` per side); `P` need not be shortest, since the measure is a property of the instance; a design with no working 4-set is saved at once.
- 10:53:46 PID 34384 `sa_k5.py 13 1000 6 14 runs/sa13.txt ../min-formula/runs/k4-c.json 0 frac` (score `1000 k - 1000 cnt / C(reps, k)`, which does not favour small designs; end about 11:10).
- Trial runs (foreground, 25 s): `runs/test1.txt` (from `k4-c`: count of working 4-sets 39 -> 11), `runs/test2.txt` (random `8 x 8` block matrix: least `k = 2`).

### 2.1 Why random block matrices are easy (tested, `why_k.py rand 5 8 0`)
A random `8 x 8` block matrix has 19 frontier walks; all but `P` use *crosses*: a non-strict cell `(f, e)` such that column `e` has A-contacts above and below row `f` and row `f` has B-contacts left and right of column `e`. Then the walk with the detours `f_i -> e (low) -> f_k` and `e_j -> f (high) -> e_l` is valid (the mirrored two-detour of min-formula 3.5), it is not dominated by `P` (it has `e` as a low), and its `need` is small (e.g. maximal lows `F0, F7, E10`, minimal highs `F4, F6`), so one element suffices. A one-sided detour is never valid in a block word (the detour element is used with both labels). So hard block designs must be essentially **cross-free**.
- 10:57:31 PIDs 8152 (`sa12`) and 24144 (`sa11`) stopped by PID: both stuck at 6 working 4-sets after about 450 s (sa11: 13.8k iterations, histogram of `k` 1:2268, 2:2100, 3:4478, 4:4291; sa12: 24k iterations, 1:1498, 2:4105, 3:10004, 4:7127; no design without a working 4-set). Best designs saved as `runs/best-sa12-cnt6.json`, `runs/best-sa11-cnt6.json`. Started PID 38988 `sa_k5.py 14 840 5 12 runs/sa14.txt runs/best-sa12-cnt6.json 0 soft` and PID 21724 `sa_k5.py 15 840 6 12 runs/sa15.txt runs/best-sa11-cnt6.json 0 soft` (score `1000 k - cnt - 0.05 n1 - 0.005 n2`, `n1`, `n2` = numbers of 4-sets leaving one or two pairs uncovered: a gradient when `cnt` is small; end about 11:11).

### 2.2 The hardest designs so far (tested; `list_k.py`)
`runs/best-sa12-cnt6.json`: word `F^5 E^5`, tie-free, `m = 62`, `P` of length 23 is valid and shortest (exact solver), `Inst.validate()` and P2 pass; frontier = `{P}`; least `k = 4` over all of `Q`; only **6** working 4-sets (of `C(11, 4) = 330` sets of representatives), and **every one contains `F1`**: `{F1,F2,F3,F4}`, `{F1,F2,F3,E6}`, `{F1,F2,F4,E8}`, `{F1,F2,E6,E8}`, `{F1,F3,E5,E6}`, `{F1,E5,E6,E8}`. Matrix (rows lows, columns highs; `A` meet above, `B` meet below, `s` strict):
```
        E5   E6   E7   E8   E9
   F0    B    B    A    B   AB
   F1    A    B  sAB    B    A
   F2    A    B    A    A    A
   F3    A    A    B    s    A
   F4    B    B    B    A    A
```
`runs/best-sa11-cnt6.json`: word `F^5 E^5 F E` (mixed), tie-free, `m = 89`, `P` valid and shortest, two frontier walks; least `k = 4`, again **6** working 4-sets, all containing `F1`.

### 2.3 Other families (tested)
- **Hostile designs of `open-cases/r7-lb/`** (`t_r7.py`, log `runs/r7-lb.txt`): the 100 switch-form instances of `r7-lb/inst/` and `r7-lb/runs/adv/` that `zzl.sw_to_zz` realises as ZZ instances (read-only imports; the genome files have another format and were skipped): all pass `Inst.validate()` and P2; least `k` over all of `Q` is **1** in 21 and **2** in 79. They are hostile to single-term descriptions, not to small lattices.
- **Random tied block designs** (`t_tied.py`, `c = 5` classes per side, each class at 2 positions, contacts A/B at random): least `k` 1 or 2 in 46 of 46. Ties do not block the crosses here: a detour from the first copy of one class to the last copy of another skips every copy in between (`why_k.py`: 7 frontier walks with 3 maximal lows each).
- **Random untied block matrices** (`n = 8`): least `k = 2` (Section 2.1).

### Processes (continued)
- 10:59:52 PID 38988 (`sa14`, soft score, plateau at 6 working 4-sets, 9.6k iterations in 75 s) stopped by PID; PID 33644 started: `descent.py 21 720 runs/best-sa12-cnt6.json runs/desc21.txt` (steepest descent with plateau moves and a tabu list over the whole one-move neighbourhood: every cell set to A, B, AB or strict, every tie; end about 11:12).
- One-move neighbourhood of `best-sa12-cnt6` (`nbhd.py`, 120 moves): best `(k, cnt) = (4, 5)` (cell `(F3, E8)` from `s` to `A`), 33 moves keep 6, no move gives `k = 5`.
- 11:00:44 PID 34384 (`sa13`) stopped by PID: it reported `k = 5` from 318 s on, but these were **false positives**: designs with an empty frontier (no valid walk at all, so a no-instance; `P` invalid because `untie` reused a stale class number that still had strict pairs, giving a high `<=` a low). Kept one as `runs/false-k5-invalid-P.json`; the other 3205 files were moved out of the project (scratchpad), and the 3206 log lines removed from `runs/sa13.txt`. Before that, `sa13` (fraction score) had best 12 working 4-sets at `5 x 7`.
- 11:02:05 fix: `sa_k5.evaluate` and `nbhd.ev` now reject a design whose `P` is not valid or whose frontier is empty (the test needs a yes-instance); `untie` takes a class number above every number in `cls` and `strict`. PID 21724 (`sa15`, soft, no improvement over 6, old code) stopped by PID; started PID 15016 `sa_k5.py 16 600 5 14 runs/sa16.txt ../min-formula/runs/k4-c.json 0 frac` and PID 37376 `sa_k5.py 17 600 5 12 runs/sa17.txt runs/best-sa11-cnt6.json 0 soft` (end about 11:12). PID 33644 (`descent`) uses only cell and tie moves, which do not create new class numbers.
- 11:02:27 PID 33644 (`descent`) had exited at once (import order; fixed); restarted as PID 23524 `descent.py 21 600 runs/best-sa12-cnt6.json runs/desc21.txt` (end about 11:12).

### 2.4 What the hardest designs share (tested; `analyze.py`)
In `best-sa12-cnt6` the elements `F1` and `E7` are **interchangeable** (same atom separations, same `sF`, `sE`; `F1 < E7` is a strict pair that also has both contacts, cell `sAB`), so the representative `F1` stands for both: **every working 4-set contains `F1` or `E7`**. Working 4-sets per element: `F1/E7` 6, `F2` 4, `E6` 4, `F3` 3, `E8` 3, `F4` 2, `E5` 2. Every failing 4-set leaves at least one pair of `B_P x A_P` unseparated; the closest ones (62 sets, one pair left) leave `(F1, E7)` (26 times), `(F3, E8)` (12), `(F4, E6)` (11), `(F2, E5)` (11): the pairs left are diagonal-like cells next to a strict cell or an `AB` cell. `best-sa11-cnt6` (mixed word): the same picture, `F1` in all 6 working sets, closest failing sets leave `(F1, E7)` (34 times), `(F4, E8)`, `(F2, E9)`, `(E6, F3)` (15, 15, 12).
For the prover: in these designs the 4-element formulas exist because one element (`F1` or `E7`) of a strict `sAB` pair separates most pairs; the adversary cannot remove it without opening a cheaper set elsewhere (one-move neighbourhood: 120 moves, none reaches 0 working sets).
- 11:04:58 PID 15016 (`sa16`, fraction score from `k4-c`; it grows designs to `5 x 8` but stays at 13-17 working 4-sets) stopped by PID; PID 10276 started: `tieins.py runs/best-desc21-cnt5.json 420 runs/tieins1.txt` (every tied copy of a core element inserted at every position, block and mixed words, then descent with cells and ties from the six best; end about 11:12).

### 2.5 The record design and its two-move neighbourhood (tested)
`runs/best-desc21-cnt5.json` (from `descent`, 20 s): word `F^5 E^5`, tie-free, `m = 63`, `Inst.validate()` and P2 pass, `P` (length 23) valid and **shortest** (exact solver), frontier `{P}`; least `k = 4` over all of `Q` with **5** working 4-sets, all containing `F1` (equivalent to `E7`): `{F1,F2,F3,F4}`, `{F1,F2,F3,E6}`, `{F1,F2,E6,E8}`, `{F1,F3,E5,E6}`, `{F1,E5,E6,E8}`. Matrix:
```
        E5   E6   E7   E8   E9
   F0    B    B    A    B   AB
   F1    A    B  sAB    B    A
   F2    A    B    A    A    A
   F3    A    A    B    A    A
   F4    B    B    B    A    A
```
`nbhd2.py`: all 4800 designs at two cell moves (each cell to A, B, AB or strict) have least `k = 4` with at least 5 working 4-sets (397 have exactly 5); none has `k = 5`. The descent (`runs/desc21.txt`, 127 steps of plateau moves with ties allowed) never went below 5.

- Final numbers (11:12): `descent` (`runs/desc21.txt`, 596 steps of plateau moves with ties allowed): best 5 working 4-sets, never below; `tieins` (`runs/tieins1.txt`): descents from the six best tied insertions, best 5 (the untied record), several fell to `k = 3`; `multistart` (`runs/ms31.txt`): 9 random `5 x 5` starts, each descent (40 steps) ended at exactly **7** working 4-sets. All runs ended by themselves or were stopped by PID; no process of this solver is left (checked by PID at 11:12:30).

## 3. Structure for the prover (observations, not proved)
**Approximate model of a block design.** Word `F^n E^n`, no ties, frontier `{P}`, `n` large so that the near effects (atoms that miss the walk neighbours `e +- 1` of `e`) are ignored. Reading the atoms off the construction of `gen.py`: a high `e` separates (through `EP(e)`, `FR(e, e)`, `S(e)`) every row `b` whose cell `(b, e)` is not A-only, against almost all columns, and `nup(e)` gives column `e`; dually a low `f` separates every column `a` whose cell `(f, a)` is not B-only (through `FR(f, f)`, `ER(f, f)`, `EP(f)`, `T(f)`), and `dn(f)` gives row `f`; the pair atoms add nothing beyond the near effects. So `X = E' cup F'` fails iff some row `b notin F'` is A-only on all of `E'` and some column `a notin E'` is B-only on all of `F'`.
*No cross* (Section 2.1) means: for a non-strict cell `(f, e)`, the A-contacts of column `e` do not lie on both sides of row `f`, or the B-contacts of row `f` do not lie on both sides of column `e`.
If every contact pattern is "blown up" (each row and column repeated), no-cross forces the B-cells of every row to be contiguous and the A-cells of every column to be contiguous. Then "every 2 rows share 3 B-only columns" (needed for `k >= 5`) gives pairwise intersecting intervals, hence by Helly a column that is B in every row, and that column alone separates every row: `k` is 1 up to near effects. **Heuristic conclusion:** in block designs, large `k` can only come from the two extreme contacts of each row and column (which no-cross does not constrain) and from near effects. This matches the data: all hard designs found are small (`n = 5, 6`), and growing `n` never helped (`sa13`, fraction score: best still 12 working 4-sets at `5 x 7`).

## 4. End of session 2026-11-06

**Proved** (Section 1, short proofs, not refereed): Lemma 1.1 (a set `X` works iff, for some valid walk `W`, every pair (maximal low, minimal high) of `W` is separated by an atom on `X`; the formula is then `cup_l cap_h g_{l,h}`), Lemma 1.2 (only the Pareto-minimal walks matter; exact frontier search), Lemma 1.3 (interchangeable elements), Remark 1.4 (a bound on the distinct count bounds the tree size by `g 2^g`, `g = k^2 + 6k`, so it alone gives exponent `k + 2`).

**Tested (no instance needing 5 elements found):**
- Exact test `kh_core` agrees with the lattice closure of min-formula on 7 saved designs and 150 random ones; it is about 100 times faster and has no cap.
- Annealing (`sa_k5.py`, runs `sa11`-`sa17`, about 70k valid designs evaluated with the full count of working 4-sets over all of `Q`), steepest descent with plateau moves (`desc21`, 596 steps; 9 random restarts in `ms31`, all ending at 7), the full one- and two-move neighbourhoods of the record (120 and 4800 designs), tied copies (90 insertions and descents), random tied designs (46), random block matrices, and the 100 hostile designs of `r7-lb`: least `k` never exceeded 4.
- Record: `runs/best-desc21-cnt5.json` (`5 x 5` block, tie-free, `P` shortest, frontier `{P}`): least `k = 4`, only **5** working 4-sets, all containing `F1` (equivalently `E7`, a strict pair `F1 < E7` with both contacts). Designs with 6 working sets: `best-sa12-cnt6.json` (`5 x 5`), `best-sa11-cnt6.json` (mixed word `F^5 E^5 F E`).
- Larger designs (`n` up to 8 per side, fraction score) stayed at 12 or more working 4-sets; ties made designs easier (87 of 90 tied copies drop to `k = 3`).

**Structure for the prover (Section 3, heuristic, not proved):** a hard design needs a frontier of hard walks only; in block words every *cross* (a non-strict cell with A-contacts of its column on both sides and B-contacts of its row on both sides) opens a cheap walk, and without crosses the contact intervals behave like intervals with two free extreme points per row and column, where a Helly argument leaves only near effects and the extremes. The data agree: the hardest designs are small (`n = 5, 6`) and owe their working 4-sets to one element of a strict `sAB` pair.

**What would change in the article:** nothing yet. If `k <= 4` were proved for the atoms `dn, nup, S, T, EP, FR, ER`, Remark 1.4 and Lemma 1.1 give an algorithm with exponent 6 (galactic constant), replacing the 28-element formula of `thm:pa-formulas`. No page count can be given before a proof exists.

**New exponent:** none.

**What failed and why:** (1) the annealing of min-formula's distinct measure capped the count at 9 and needed `P` shortest; here the full count and instance-level evaluation brought the record from 22 to 5 working 4-sets but not to 0. (2) A false `k = 5` (run `sa13`) came from an empty frontier (no valid walk, a bug of the `untie` move); the test now rejects no-instances. (3) Random, tied and large designs are easy: crosses and tied copies create cheap walks or strong atoms.
