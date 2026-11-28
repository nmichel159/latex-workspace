# Presentations (one collection)

All talks live in `projects/prezentacie/`, so that many talks do not mean many projects. This file is the only notes
file of the collection and its index; a talk has no notes file and no row in `CLAUDE.md` or the root `README.md`.
Rules for slides and the author's style: [knowledge/writing/presentations.md](../knowledge/writing/presentations.md).

## Layout

```
projects/prezentacie/
  ukazky/                                samples from the owner; reference only
  predmety/<course>/<talk>/              course talks, e.g. predmety/grafy/01-uvod/
  konferencie/<conference-year>/<talk>/  e.g. konferencie/csgt-2026/min-cut-path/
  seminare/<seminar>/<talk>/             research seminars
  ostatne/<group>/<talk>/                the rest, e.g. ostatne/phd/semester-3/
```

Except for `ostatne/phd/semester-3`, these example names are illustrations, not existing talks. Every talk sits at
exactly this depth, with lowercase ASCII names and hyphens; `package-project.ps1` accepts no other path. A talk folder
is flat and self-contained: `main.tex`, `references.bib`, figures. A figure used in two talks is copied, so that
changing one talk never changes another, and the look of the template can evolve without touching finished talks.

## Talks

| Talk (path below `projects/prezentacie/`) | What | Status |
|---|---|---|
| `ostatne/phd/semester-3` | PhD progress report after the reports of January and June 2026; about 20 minutes, 22 frames | fourth version of 2026-11-03, after the owner's notes and email; to be given on 11 November 2026, 13:00, room LIDA and online, a slot of about 25 minutes (email of Pavol Sokol); no red `TODO(verify)` left |
| `predmety/projekt-datovej-analyzy-2/investovanie` | Investing, lecture for the course Projekt dátovej analýzy 2 (Slovak, owner's request): basics with return statistics and fat tails; chart methods (LS, LP/L1, quadratic, Theil–Sen, bands, MA); portfolio LP/QP (Markowitz, max Sharpe, MAD, CVaR, backtest); statement methods (DCF, Gordon, multiples); market simulations last (Monte Carlo, what-if scenarios, agent populations, stability, MSM calibration, LLM agents); project assignment; 65 slides with speaker notes | version of 2026-11-26, Quarto + Reveal.js; not yet read by the owner |

Samples in `ukazky/` (unpacked; original zips in `archives/prezentacie-ukazky/`): `phd-1-semester`, `phd-2-semester`,
`csgt-26`. They build as copies in `tmp/`; never edited.

## ostatne/phd/semester-3

"Semester 3" is inferred from the dates of the two earlier reports; TODO(verify) with the owner, with the date.

Time plan, 20 minutes:

| Part | Frames | Minutes |
|---|---|---|
| Title, Contents | 2 | 1 |
| Study and Teaching Activities | 2 | 2 |
| Supervision and Consulting | 1 | 2 |
| Collaboration with the Hospital | 8 | 7 |
| Research: Min Cut-Path | 2 | 3 |
| Research: LLMs for Optimization | 3 | 3 |
| Conferences and Events | 1 | 1 |
| Future Plans, References, Thank You | 3 | 1 |

The owner supplies what is printed in red: the date.

Sources of the hospital frames, all in the repository `Documents/scheduling`: `backend/app/services/schedule_generation_model.md`
(model, measured improvements), `ILP_SCHEDULE_AUDIT_REPORT.md` (21 consecutive pairs, 23/13/13/13), `SCHEDULER_TEST_REPORT.md`
of 2026-10-02 (validation), `CLAUDE.md` and the commits of 2026-10-28/29 (deployment); frame "MiniZinc Challenge 2018":
`backend/benchmarks/HANDOFF_BENCHMARKS.md` and `mzn_oncall/README.md` of 2026-11-03 (product 8th of 27, adapted version 3rd at`n2018 hardware, factor 2.39); the official column is the challenge's pairwise score recomputed from `data/results2018.json`. The test report predates the later
changes of the model.

Sources of the LLM frames: the owner's email to the supervisor (pasted 2026-11-03); its six sources are the only citations
of the deck (owner's request). LLM-A* advising once is checked in Algorithm 1, line 2, of `Meng2024LLMAStar`.

Sources of the other frames: the owner's notes of 2026-11-02 and 2026-11-03 (all six courses passed, coursework finished in
the summer semester 2025/26; Python and Project in Data Analysis II; master's thesis of Bc. Kiara Koščová, defense
expected 2028), and (defense, new master's thesis, same course, two articles,
Claude, Researchers' Night). Course name and details from the sample `phd-1-semester`, the winter course. Budapest: program
"V4AI in HE - Budapest workshop", preliminary plan, and the owner's train tickets (out 20 October, back 21 October, 16:25).
Research: abstract of article 1, intent table in `projects/clanok-2-min-cut-path.md`. Figure `obrazok_cut-path.png` from the
sample `csgt-26`. The four figures of the first version are in
`archives/removed-from-projects/prezentacie-ostatne-phd-semester-3/`.

Frame "Where to Apply It" (2026-11-10): the wind-farm drawing is an `animateinline` animation (package `animate`, installed
2026-11-10; macro `\windfarmframe` in the preamble, 150 explicit frames at 12 fps). Three boats visit all 14 turbines
(5, 4, 5), dropped on the upper leg and collected on the lower leg; the page uses the same tours and timing. It plays only in Adobe Acrobat Reader or Foxit; browsers
show the first frame. The button "animation in the browser" opens
`wind-farm-animation.html` by a relative link: the page must lie in the same folder as the PDF (the owner carries both
on a USB stick). Source: `projects/prezentacie.submission/ostatne-phd-semester-3/wind-farm-animation.html`; a copy lies
next to the PDF in `outputs/`. Speaker script and its PDF: same submission folder.

## predmety/projekt-datovej-analyzy-2/investovanie

Quarto + Reveal.js at the owner's request (2026-11-26), not Beamer: `main.qmd`, theme `custom.scss` (author's blue and
red), title background `title-bg.svg` (synthetic candlestick chart, drawn by a script; ticker values are invented).
Quarto 1.11.9 installed by scoop on 2026-11-26 with the owner's consent. Build from the workspace root:

```powershell
.\scripts\render-quarto-talk.ps1 -Talk prezentacie/predmety/projekt-datovej-analyzy-2/investovanie
```

Heavy data of two interactive slides (calibration grid: 189 agent simulations; Postav si portfólio: 20 000 portfolios with CVaR) is computed at build time by `precompute.js` (Node, same code as the `core` part of `widgets.js`), cached in `outputs/<talk>/cache/widget-cache.json` with a SHA-256 of its inputs, reused while `precompute.js`, the core of `widgets.js` and `lib-d3.min.js` are unchanged (`-ForcePrecompute` recomputes), and injected into the HTML as `window.WIDGET_CACHE` (about 0.7 MB). In the browser the first view of these slides fell from 0.5 s and 1.7 s to about 0.13 s, and a calibration slider move from 0.35 s to 0.01 s (measured 2026-11-26). Without the cache the browser computes the data itself.

The script renders into `outputs/`, deletes the `.gitignore` Quarto writes into the talk folder and strips the
unused Source Sans Pro font that Quarto's revealjs base theme always embeds (2.6 MB). Offline single file (owner's
request, 2026-11-26): formulas are MathML (no KaTeX or MathJax), and the chart libraries are local copies embedded
in the HTML, downloaded with the owner's consent from cdn.jsdelivr.net: `lib-d3.min.js` (d3 7.8.5), `lib-htl.min.js`(htl 0.3.1), `lib-plot.umd.min.js` (@observablehq/plot 0.6.11), `lib-inputs.min.js` (@observablehq/inputs 0.10.6). The
interactive charts are plain JavaScript in `widgets.js` (embedded in the HTML), not Observable JS cells: Quarto's
OJS runtime refuses to run from `file://` (owner's report of 2026-11-26, the file did not work after a double-click).
Checked 2026-11-26 by opening the file from disk in headless Edge: all charts drawn, no console error.

Output: one self-contained `main.html` of 2.3 MB that opens offline from disk in any browser; all prices are synthetic. Owner's rule (2026-11-26): no code slides in the talk; each method slide carries a
collapsed drawer "Kód v Pythone" (HTML `<details class="code-drawer">`) with a copy button. The 29 drawers hold Python
(numpy, pandas, scipy) that was run end to end on 2026-11-26; the backtest and what-if tables on the slides are the
outputs of that code. The agent-population model is a fundamentalist/chartist switching model with herding and
misalignment terms; parameters were tuned here for fat tails and volatility clustering, not taken from a source, and
the deck names no author for it. No citations: definitions and textbook formulas only.
`build-project.ps1` and `package-project.ps1` do not apply. Preview: `.claude/launch.json` entry `outputs-static`
serves `outputs/` at http://localhost:8765.

Review of the whole deck and of the ADUIb study plan (which courses feed portfolio building), with 17 proposed
improvements, all applied on 2026-11-26 (65 slides, 29 code drawers, speaker notes on every slide); course tags on 39 slides, verified against the AIS course outlines (section 3 of the review): `projects/prezentacie.submission/predmety-projekt-datovej-analyzy-2-investovanie/review-2026-11-26.md`.

Real data and neural networks (owner's request, 2026-11-26): `prebuild.py` downloads daily prices of 18 US stocks
(2006-01-01 to 2026-10-31, Yahoo Finance chart API, unofficial; split- and dividend-adjusted; User-Agent
"investovanie-prezentacia/1.0") into `outputs/<talk>/cache/data/` once, and trains two small CNNs (PyTorch 2.10, CPU)
on 20-day candlestick images (2 x 32 x 60): pattern recognition (rule labels: doji, kladivo, býčie/medvedie pohltenie)
and 5-day direction; split by time (train to 2017, validation 2018, test 2019 to 2026-10). Training (about 7 min)
runs only when `prebuild.py` or the data change (`-Retrain` forces it); models and results lie in
`outputs/<talk>/cache/ml/`. Results of 2026-11-26: patterns 78.6 % on test (engulfing 95-97 %, doji 84 %, kladivo
75 %); direction 51.3 %, AUC 0.503, against 54.8 % for "always up"; training accuracy 64 % vs validation 51 %.
These numbers are also written in the slide texts "Úloha 1", "Úloha 2" and "Čo z toho plynie": after a retraining,
update them. Apple (AAPL) is the shown stock: slide "Skutočné dáta" and the data switch on the chart-method slides.
Trading rules on real stocks (owner's request, 2026-11-26: show methods where they work): eight rules (SMA 50/200,
moving median 50/200, price above SMA 200, breakout 55/20, momentum 12-1, Bollinger and RSI mean reversion,
volatility targeting 15 %) in the shared core of `widgets.js`; the build (`precompute.js`, Node) scans all 18
stocks over 2007-2026, 2007-2012, 2013-2019 and 2020-2026 against buy and hold (cost 0.1 % per position change, cash
earns nothing). The Python code in the drawers gives the same numbers (checked: INTC SMA 50/200 2020-2026 +10.1 %
vs +3.0 % p.a.; JPM RSI 2007-2012 +23.7 % vs +0.7 %; CAT price above SMA 200 2007-2012 +14.4 %). Findings, written
in the slide "Kedy a prečo pravidlá fungujú": over 2007-2026 the return beats buy and hold in at most 2 of 18 stocks
per rule, the max drawdown is smaller in 13-18 of 18, volatility targeting improves the Sharpe ratio in 13 of 18;
wins come in long declines (trend rules) and sideways markets (mean reversion). The examples are chosen after the
fact (stated on the slide), and the 18 stocks are today's large firms (survivorship bias, stated). Cross-sectional
momentum (top 5 of 18, monthly) loses to 1/N from 2007: 13.6 % vs 15.5 % p.a.
Methods useful for the rent-or-mortgage assignment, without naming it (owner's decision of 2026-11-26: help a
little, do not solve the project; a project-specific section 07 with a rent calculator was built and removed the
same day). Two general slides (a third one, on loan annuity, was removed on 2026-11-26: the owner wants investing only, no mortgages or bank interest): "Dlhé historické rady: príprava dát" (real vs nominal, interpolation, chaining two
sources, yearly to monthly rate) after the Apple slide; "Rozhodnutie s horizontom H: vyhodnotenie v čase" (walk-forward with
outcomes known after H years, overlapping windows, trivial baseline) after the backtest. The earlier invented slide
"Zadanie projektu" (a portfolio assignment) is gone. Copies of the removed version: none kept in the project folder.

Portfolio methods on real stocks (owner's request, 2026-11-26: basic methods, visual methods, methods tied to the
courses): six slides in section 04. "Robustné portfóliá: bez odhadu μ" (1/N, inverse volatility, risk parity, minimum
variance with shrinkage, HRP; risk parity as the convex problem min 1/2 y'Σy - Σ ln y_i), "HRP" (dendrogram and
correlation heatmap ordered by the tree), "PCA" (scree plot and stocks in the plane of two components; JS Jacobi
eigenvalues equal numpy's), "Prevzorkovanie" (60 bootstrap max-Sharpe weights), "Porovnanie metód na 18 akciách"
(walk-forward, monthly, window 1 or 3 years, cost 0.1 % of turnover, 2008 to 2026-10) and "Čo je robustné". All
computed by `precompute.js` from the shared core of `widgets.js`; the Python drawers give the same numbers to three
decimals (checked 2026-11-26). Results with the 3-year window, written on the slide: Sharpe 1/N 1.07, risk parity
1.06, inverse volatility 1.05, HRP 1.02, minimum variance with shrinkage 0.99, max Sharpe 0.90 (turnover 3.8x a
year), minimum variance 0.89 (lowest volatility 13.3 %). A rebuild after new data changes these numbers.
Time plan from the owner (2026-11-26), about 2 h 10 min: intro 10, statistics 20, agent model 20, calibration MSM 15,
break 10, LP (CVaR, MAD) 15, QP (Markowitz, frontier, max Sharpe) 20, backtest and what-if 10, questions 10. The deck
keeps simulations and agent populations last, as the owner asked; the plan's order puts the agent model earlier.
## Known problems

- `predmety/projekt-datovej-analyzy-2/investovanie`: the Code tab's file pane may still refuse the 2.3 MB file as too large; open it in a browser.
- The button on "Where to Apply It" was not clicked in Edge or Chrome: the browser PDF viewer could not be driven here. If
  the viewer blocks the relative link, open `wind-farm-animation.html` directly.

- Article 2 was written by an AI assistant and the owner has not read it (notes of that project); the frame on the articles
  states its results.
- The frame "Related Ideas in the Literature" of the hospital part was removed on 2026-11-03, because only the sources of
  the owner's email are cited; its three rostering sources stay in the canonical `.bib`.
- The defense date on the frame, June 2026, comes from the date planned in the sample `phd-2-semester` (18.6.2026).
- `package-project.ps1` also reports `FAIL (trace)` for the word "Claude" on the frame "Two Articles". It is requested text;
  the check does not apply unless the deck is sent as a package.
- Sample `phd-2-semester`, references: FunSearch is cited as no. 7996, pp. 768-775; the canonical entry, checked in the
  Crossref DOI record, has no. 7995, pp. 468-475. The new deck uses the canonical entry.
- Same sample: DASH (`arXiv:2601.20868`) and G-LNS (`arXiv:2602.08253`) are not in the canonical `.bib`, so the new deck
  does not cite them until they are verified.
- Same sample: "All current methods focus on global rules" is a claim about the whole literature with no reading note
  and no logged search; `knowledge/research/llm-optimization.md` lists `Ke2026ASRO`, which targets overfitting to fixed
  instances. The new deck does not repeat the claim.
- `package-project.ps1` reports `FAIL (trace)` on the deck while it holds `TODO`; this ends when the date is filled.
- Frame "MiniZinc Challenge 2018": today's CBC 2.10.3 (PuLP) on the plain exact MILP of the challenge model
  (`mzn_oncall/check.py solve`, 2026-11-03) proves all 5 optima in 2.2-71.4 s and would rank 4th at the factor 2.39 (3rd at
  1.0), next to the adapted solver's 3rd. Most of the gain over CBC of 2018 (e.g. 20s-100d-B: 190.5 s then, 3.0 s now)
  comes from the newer CBC, the hand-written formulation or the hardware, not from the product; the three are not
  separated. The frame does not say this.
- Frame "CBC of 2018 Today" was removed on 2026-11-03 (owner's request); its data came from the report of another session in `Documents/scheduling/backend/benchmarks`:
  `hw_same_version.jsonl` (MiniZinc 2.1.7 mzn-cbc with CBC 2.9.8, run alone: 0.46, 0.98, 12.46, 248.46 s) and
  `mzn_oncall/results_cbc2015_comp_1140.jsonl` (adapted solver on CBC 2.9.0 of 2015, process time). 30s-400d-A of the old
  CBC (30, unproved after 1200 s) is this session's run of five instances at once in WSL; the report has no such row.
- Frame "MiniZinc Challenge 2018", adapted column: run on CBC 2.9.0 of 2015 with budget 477 s, times x 2.39
  (`results_cbc2015_comp_477.jsonl`, `compare.py ... 2.39`): 4th, 113.3. With today's CBC 2.10.3 it is 3rd, 114.5
  (`results_hw_comp.jsonl`). Column "By": the entrants' descriptions linked from
  minizinc.org/challenge/2018/results/ (CPLEX: IBM; OR-Tools: Google; sunny-cp: R. Amadini, J. Mauro; PicatSAT: N.-F. Zhou,
  H. Kjellerstrand; iZplus: NTT DATA SEKISUI SYSTEMS); CBC: the COIN-OR repository coin-or/Cbc.
- Frame "Three Challenges": `Documents/scheduling/backend/benchmarks/HANDOFF_BENCHMARKS.md` of 2026-11-03, table
  "Poradie pred prispôsobením a po ňom" (second numbers, hardware of the challenge); 2018 adapted on CBC 2.9.0 (4th);
  2022 and 2023 adapted on CBC 2.10.8 and 2.10.10 (`mzn_roster/results_cbc202?_comp_477.jsonl`, all 10 proved);
  2022/2023 developed only on generated instances (`mzn_roster/dev/gen.py`). CBC optimal counts: status `C` of the free
  CBC entry in the official results files (2018 mzn-cbc-free 4/5, 2022 cbc-free 1/5, 2023 cbc-free 3/5).
- Frame "MiniZinc Challenge": 20 problems and 100 instances from `mzn_oncall/data/results2018.json`; 20 minutes and
  the classes from minizinc.org/challenge/2018/rules/; the description of On-call Rostering from the header of
  `mzn_oncall/data/model.mzn` (Opturion).
- Frame "Next: Nurse Rostering Benchmark": schedulingbenchmarks.org/nrp (24 instances, 8-150 employees, 2-52 weeks,
  1-32 shift types; Burke and Curtois, EJOR 237(1) 2014, 71-81, as cited on the page, not in the `.bib`); first try
  in `Documents/scheduling/backend/benchmarks/curtois/results.jsonl` (hard violations 989 classic, 540 cyclic).
- `predmety/projekt-datovej-analyzy-2/investovanie`, slide "Kalibrácia: nájde model skryté parametre?": for some hidden values (e.g. α_n = 1.5, χ = 2.25, seed 9) the estimate misses (α_n = 2.5, χ = 1.5), because J is not monotone in α_n; the slide's text states only that χ is not identifiable.
- `predmety/projekt-datovej-analyzy-2/investovanie`: prices come from Yahoo Finance's unofficial chart API; fine for teaching, but the HTML embeds the AAPL series, so it should not be redistributed as a data product.
