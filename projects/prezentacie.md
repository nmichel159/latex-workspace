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
| `predmety/projekt-datovej-analyzy-2/investovanie` | Investing, lecture for the course Projekt dátovej analýzy 2 (Slovak, owner's request): nine parts (firm and share; how a price forms, with firm valuation; indexes, bonds and derivatives; how to invest; methods of stock analysis; testing portfolios; signals, simulations and decisions incl. rent or mortgage), closing slide; 67 slides, no speaker notes | restored 2026-12-01 after a too deep cut, Quarto + Reveal.js; not yet read by the owner |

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

Output: one self-contained `main.html` that opens offline from disk in any browser (2.3 MB with synthetic prices only, 4.9 MB since the real prices and CNN results are embedded). Owner's rule (2026-11-26): no code slides in the talk; each method slide carries a
collapsed drawer (HTML `<details class="code-drawer">`, named "Kód: ..." since 2026-11-29) with a copy button. The drawers (52 since 2026-11-29) hold Python
(numpy, pandas, scipy) that was run end to end on 2026-11-26; the backtest and what-if tables on the slides are the
outputs of that code. On 2026-11-28 the drawers behind the synthetic tables were rerun: the λ, cardinality, duality,
what-if and shrinkage tables match; the backtest table had 5.6 % as the minimum-variance return, the code gives 7.3 %
(corrected, the other columns matched). The agent-population model is a fundamentalist/chartist switching model with herding and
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
kept simulations and agent populations last, as the owner asked; the plan's order puts the agent model earlier.
Superseded by the restructure of 2026-11-28 (below): agent model, MSM and the MAD/CVaR LPs are in the optional appendix;
orientation times per part are in the notes of the slide "Obsah" (130 minutes with the break and questions).

Restructure of 2026-11-28 (owner's request: one coherent talk with a clear start, main line and end; other asset
classes only in the opening overview, then stocks and stock portfolios only; no stock/bond/cash allocation; advanced
topics optional). The state before is in git (commit e415284) and in
`archives/removed-from-projects/prezentacie-predmety-projekt-datovej-analyzy-2-investovanie/2026-11-28-before-restructure/`.
Original slides were moved verbatim (code drawers included) with checked replacements; widget ids are unchanged.

- Parts: 01 Investície a akcie, 02 Výnos a riziko, 03 Akciové portfólio, 04 Metódy analýzy akcií, 05 Poctivé
  testovanie, 06 Celý postup; then "Ďakujem" and the appendix "Nadstavba" (15 slides, grey tag `nadstavba`, class
  `.tag.extra` in `custom.scss`): Lagrange, max Sharpe as QP, shrinkage, MAD, CVaR, duality, cardinality, NN recap,
  five agent-population slides, LLM agents.
- Retired (not about stocks): "Deriváty" and "Opcie: výplata pri splatnosti"; derivatives are one line of the opening
  overview; the `w-opt` code stays unused in `widgets.js`. Merged: the two IPO slides; least squares and quadratic trend;
  present value and DCF steps; "Prečo simulovať" and the Monte Carlo model; the old summary table is now the overview of
  part 04; "Limity metód z grafu" became "Kedy historický výsledok klame".
- New slides: Obsah (one question per part), Prečo cena akcie kolíše, Výnos a volatilita, Volatilita nie je celé riziko
  (drawdown, VaR/CVaR, what a model misses), Cieľ, horizont a schopnosť zniesť stratu, Diverzifikácia (equal-weight
  formula, table with invented σ 30 %, ρ 0.3), Optimálne váhy stoja na odhadoch (true vs estimated μ and σ of the
  synthetic stocks: μ̂ 9.6 / −8.7 / 0.1 / 14.9 % for true 5.0 / 10.1 / 12.6 / 7.6 %), Metódy: z čoho vychádzajú,
  Ako poctivo testovať, Náklady (fees, spread, TER; turnover × cost from the 18-stock results; 0.99^20), Jeden postup
  (the conclusion: goal → data → estimates → portfolio → out-of-sample test → costs → evaluation and rebalancing),
  Prípadová štúdia (the 18-stock comparison along that chain), Projekt: návrh zadania (proposal, see known problems).
- Stock focus: the synthetic assets A–D are called stocks; the commented yfinance line downloads JNJ, MSFT, AMZN, KO
  (was SPY, TLT, GLD, EEM); the two-stock widget starts at 7 %/18 % and 11 %/32 %, ρ 0.2 (was 4 %/8 %, 9 %/20 %, 0.1,
  bond-like) and its drawer uses the same values; the horizon-H example compares two stock strategies with a common
  market factor instead of stocks vs bonds (always 1/N right in 55 %, the majority rule in 36 % of 66 starts).
- Backtest slide: new column "Sharpe na dátach odhadu" (mean Sharpe of the weights on their own estimation window:
  1/N 0.45, minimum variance 1.30, max Sharpe 1.77 against 0.58, 0.83, 0.46 in the test); code in the drawer.
- Historical results are written in the past tense; each real-data comparison names the 18-stock set, the period and
  survivorship bias. DCF: in the calculator the terminal value is 74 % of EV and ±1 p. b. of WACC moves the value per
  share by −15 to +20 % (default inputs, computed 2026-11-28).
- Typography: `{,}` in math became `\text{,}` (MathML drew "0, 2"); a non-breaking space precedes % outside code.
- Checked 2026-11-28 in the browser preview: no slide content below 742 of 760 px, all widgets drawn, no console error;
  the changed and new drawers run and print the numbers on the slides.

Second restructure of 2026-11-28 (owner's report: one story from the stock and the company to analysis, portfolio and
testing). The state before is commit 7866fbc. Changes:

- Order: 01 Akcia a cesta firmy na burzu, 02 Výnos a riziko, 03 Metódy analýzy akcií, 04 Akciové portfólio, 05 Poctivé
  testovanie a simulácie, 06 Celý postup (methods now come before the portfolio, so portfolio, test, costs and
  evaluation follow each other). Main line 71 slides with the title; appendix 30.
- Company story in five slides with inline SVG figures and Reveal fragments (idea, first investors, dilution with the
  cap-table widget `w-cap`, IPO with the two money flows of new and sold shares, exchange and secondary market); other
  outcomes (staying private, acquisition, failure) on the IPO slide.
- Index and ETF block: index and ETF chain, three cards S&P 500 / STOXX Europe 600 / SCHD, five sentences on cap
  weighting, the new slide "Čo sa deje s firmami v indexe v čase?" (audit), and the widget `w-index` (30 invented firms:
  cap weights, equal weights, dividend selection; concentration and model volatility).
- Portfolio process: benchmark and simple strategy slide, widget `w-mix` (weights, cap per stock, horizon, costs, against
  1/N), goal "high return" against "drawdown limit", evaluation by a set of measures with a concentration column
  (effective number of stocks, also added to the 18-stock table of `w-pfcmp`).
- Conventions: returns from prices adjusted for splits and dividends (dividend not added twice; the unadjusted formula
  is labelled); Sharpe with r_f = 0 in backtests and comparisons; the synthetic backtest now optimises max Sharpe with
  r_f = 0 too (test Sharpe 0.48, 1.77 on the estimation windows).
- Moved to the appendix: PCA, resampling, horizon-H decisions, rule variants and cross-sectional momentum, L1 and
  Theil–Sen trends, bands, other statement methods, the Apple CNN demo, Monte Carlo variants, long historical series,
  the CNN architecture (own slide). Monte Carlo widget: normal or Student t (4 df) shocks.
- Every widget slide has a hint line "Zmeňte / Sledujte"; missing imports were added to the drawers automatically.
- Sources verified in the browser on 2026-11-28 and added to the canonical bib: NBS (Prebytok finančných prostriedkov),
  SEC Investor Bulletin: Investing in an IPO (SEC Pub. No. 133, 2013), S&P DJI (U.S. Indices Methodology summary,
  The 500, Icons: The S&P 500 and The Dow), STOXX (index page, factsheet with data as of 2026-10-30), Schwab (SCHD),
  Yahoo Finance (data). Final slide "Zdroje".

Audit fixes of 2026-11-28 (owner's audit after the second restructure):

- Index cards: S&P 500 selection by criteria and the U.S. Index Committee (S&P DJI, Icons page); STOXX Europe 600 weighted
  by free-float market cap with a 20 % cap factor and quarterly review (factsheet); SCHD figures dated (102 holdings as
  of 2026-11-25, TER 0.060 % read on 2026-11-28; fund holdings are not index constituents). Internal remarks about
  unverified sources were removed from the speaker notes.
- Broad ETF wording ("Široké akciové ETF ..."), investor rights on new shares (share and votes; dividend only if paid,
  residual claim at liquidation), notes on cap weighting without "winners grow by themselves".
- Twelve main-line slides carry a white tag "voliteľné" (demos or backup); the legend is on the slide Obsah.
- Hints 0.6 em and sources 0.58 em (were 0.52 and 0.48); SVG labels at least 16 px; the process diagram has larger text.
- Charts: Plot text 13 px instead of the default 10 px (axes through the `plot()` helper, legends through CSS); log axes
  label only 1, 2, 3, 5 × 10^k; date axes show the year (month or day for short spans) instead of ISO dates; wider left
  margins where y labels were cut (`w-tails`, `w-real`, `w-strat`, `w-hrp` dendrogram, `w-mc` with "tis." and "mil.");
  the three `w-strat` panels share margins; PCA labels are placed around the points with a white halo; "1/N" labels the
  ring in `w-build`. The code button no longer covers text on slides 31, 53 and 59; slide 46 labels fit their boxes.
- "Zdroje" also lists the Icons page of S&P DJI and the STOXX factsheet, which the slides cite; SCHD dated by holdings.
- Checked in the browser at 1280×720 on 2026-11-28: each control of the 25 widgets changes the output (controls marked
  "(syntetické)", "(skutočné)" or "(vlastný)" only in that mode; "Váha C" at the 40 % cap leaves the weights unchanged by
  design); the hint on `w-ma` holds (INTC from 2020: rule 193.9 against 122.5; AAPL: 250.5 against 476.9); no console errors.
- Wrong claims of that check, corrected on 2026-11-29 (the state is commit a9558d2, its message repeats them): not all
  drawers scrolled (measured on the next version with the same style: in 27 of its 52 drawers the last lines could not be
  reached); the copy button covered the first line of code;
  axis titles ran over the tick labels (caused by the 13 px font); text at the bottom touched the running footer (the
  limit measured was the slide, 760 px, not the footer, 735 px); `w-front` printed "Sharpe Infinity" at ρ = −1; the bars
  of `w-cnn-dir` started at 0.3; "svetlá zóna" was grey; the y axis of `w-cnn-day` had no numbers, `w-abm` (returns) one
  and one example of `w-strat` one; most select boxes cut their text; the bulb crossed a title and two frames were cut
  in the SVG figures. Not all 8 sources were read "in the browser": the SEC bulletin was read as a file, of the S&P DJI
  methodology only the web summary.
- Wrong statements in that state, corrected on 2026-11-29: "max Sharpe ani momentum" did not beat 1/N (momentum has the
  higher return in 5 and the higher Sharpe ratio in 1 of 27 settings); "Trend" protected CSCO 2007–2012 (not the breakout
  rule); mean reversion earned on XOM 2013–2019 (only RSI); EV/EBITDA "nezávislé od zadlženia"; "Stádovitosť sa nájde
  dobre" (39 of 60 seeds).

Third restructure of 2026-11-28/29 (owner's request: present the methods of stock analysis and portfolio building, for each
the question, data, principle, how to read the result, when it helps, assumptions and limits; then a chart or example).
The state before is commit a9558d2. Changes:

- Order: 01 Akcia a cesta firmy na burzu (5–14), 02 Metódy analýzy akcií (15–35), 03 Riziko a portfólio (36–55),
  04 Poctivé testovanie a simulácie (56–64), 05 Celý postup (65–70), Nadstavba (71–105). "Výnos a riziko" is no longer a
  part of its own: return and volatility close part 01, risk opens part 03.
- Slide "Metódy analýzy: na akú otázku odpovedajú" is the map; ten method cards (`.method`: Otázka, Dáta, Princíp, Ako
  čítať výsledok, Kedy pomôže, Predpoklady a limity); valuation compares multiples, DCF and the dividend model in one table
  with the same six rows (`.cmp`).
- New slides: "Prečo metódy ocenenia dávajú rôzne odhady" (`w-val`, one invented firm, ranges from uncertain inputs),
  "Rovnaká volatilita, iný prepad" (`w-order`, the same returns in another order). `w-build` has an investor profile
  (horizon, largest loss in a bad scenario, weight cap). The diversification table has ρ = 0, 0.3 and 0.6.
- Moved to the appendix: least-squares formulas, the confusion matrix of the CNN, risk aversion λ, risk parity and HRP
  algorithms, what-if scenarios. Texts cut in a first attempt were restored word for word.
- Every chart slide: a hint before ("Zmeňte / Sledujte"), a badge "Skutočné dáta" or "Modelové dáta" (switches with the
  data source) and, after the demonstration, a box "Znamená / Nevyplýva" (one click). All axes have a title, with the unit where there is one.
- Code drawers are named "Kód: ..." after what the code computes and open with one sentence; `.drawer-what`.
- The drawer "18 akcií × 8 pravidiel" compares values rounded to four decimals, as the heat map: equal drawdowns (the rule
  held through the whole fall) no longer count as smaller. 31 of 32 cells now agree; the moving median 2020–2026 differs
  for GOOGL, where the two medians coincide on 2024-11-05 and the rounding of the embedded prices decides the signal.
- Checked on 2026-11-29 in the built-in browser at 1280×720: all 105 slides by eye (slides 26, 34, 40, 49, 51, 55, 74, 83, 86
  and 91 in full only before the last style changes, then their upper left part) and by a script (content against the
  footer, overlapping texts, lines or curves over labels, contrast, cut texts); all 27 widgets at the ends of every control;
  every axis keeps at least two numbers; 27 boxes "Znamená / Nevyplýva" against the numbers of the widgets; 52 drawers
  (first and last line reachable, the copy button returns the whole code); no console errors. The script was tested on
  deliberate defects; two of its versions had missed them and were replaced.
- Code of 48 drawers run on the local prices without an error and compared with the slides; not run: two with PyTorch, two
  long simulations.

Code on every slide and choice of curves (2026-11-29, night, owner's request):

- Every drawer has tabs and a button "Kopírovať celý kód". 40 new drawers (`new_code.py` beside the talk); without code stay the title, section
  and closing slides, Upozornenie, Obsah, Príbeh firmy 1, Zdroje and Čo k tomu už poznáte. Tab "Príprava" (`.gen`) is generated:
  it repeats what the code uses from other slides, so the whole code of a drawer runs on its own. Edit the other tabs, then run
  `code_tabs.py <main.qmd> write`; it is idempotent. `run_all.py <main.qmd>` runs all drawers offline (Yahoo and French
  answered from local files; the 23-minute training of slide 114 is skipped, slides 57 and 111 use fewer seeds).
  Code for the networks, P/E, inversion and slide 115 needs the downloaded files of `nn2000/raw/`.
- 14 performance charts have a drop-down list of curves (`pickPlot` in `widgets.js`); the table is not filtered. The choice survives a redraw.
- State before: `archives/.../2026-11-29-before-code-tabs/`.

P/E and inversion reworked on 2026-11-29 (night, owner's request; supersede slides 59 and 60 of the entry below):

- Slide 57 (networks) unchanged; its code is split into tabs (`.code-tab`, `siete.py`): data, inputs, six architectures, training,
  test. `siete_check.py` retrains all 12 networks from that code: the same results as on the slide.
- P/E: slides 58 (`w-ep`) and 59 (`w-eptr`), `ep.py`, `data-ep.js`: all US firms in E/P groups (K. French, 1951-2026). 2000-2026 from 100:
  market 888, equal groups 1231, rule 20/20 1362, trained limits 1500, linear network 1284, MLP 1172; limits transfer (r = 0.92), but
  all lose to the market in 2010-2026. Costs 0.1 % and 0.2 % a year for the exchange inside groups are assumptions.
- Inversion: slides 60 (`w-inv`) and 61 (`w-invr`), `inv.py`, `data-inv.js`, training redone on 2026-11-29 after the owner's doubt. Errors of
  the first version: T-bill discount used as a yield (the inversion of 1989 was missing), training from 1934 (rates pegged until 1951, the
  sign of the spread before a fall is opposite; 10-year rate interpolated), recession labels known too early, fall only 12 months ahead,
  parameters chosen once. Now: bond-equivalent yield, from 1953-04, labels delayed (25/25/13 months), parameters and one neuron trained
  again each January, growth or Sharpe, chance by time shifts; `inv.py check`. IB01 on these two slides is a fixed 4.7 % a year (owner's
  request, labelled as an assumption). 2000-2026 from 100: buy and hold 888, inversion AND trend 1285 (growth) / 1346 (Sharpe), with the
  actual cash rate 1230 / 1256; the whole lead is from 2000-2009; inversion alone loses.
- Consistency pass of 2026-11-29 (owner's brief; where they differ, the owner's later "4.3 % everywhere" wins over the brief's historical IB01): IB01 is a fixed
  4.3 % a year in every simulation and rule (YTM of 27 Nov 2026, BlackRock, checked), accrued by calendar days; before 2000, where it only serves training,
  T-bills less the TER. The Sharpe ratio is above 4.3 % wherever IB01 is held, r_f = 0 in stock-only comparisons. Momentum against 1/N: same dates, costs, drift.
  Experiment cards (`EXP` in `algos.js`, button "Karta experimentu") on slides 57, 59, 61, 111, 114; results from 2000 called exploratory.
  Retraining gave all 60 networks frozen in 1999 bit for bit; the 2009/2019 ones differ, because their cash changed. `manifest.py` (write, check) ties data
  files to programs and inputs; run `check` before a build. `raw/` exists locally, not in git. Limits: rules and portfolios on 18 stocks trade at the same
  close as the signal (a day later: small changes, in the notes of slides 27 and 51); survivorship; Yahoo not downloaded again. `data-ib01.js` is archived.
- Slide 106 (`zdroje-llm.md`): sources, assumptions, verification and limits per slide, plain text for a language model. `verify.py`: second implementation
  of the charts, 192 comparisons, 0 differences (1.5 min; needs `raw/` and `verify-js.json`); not yet tried with a planted defect.
- The slide with sources for a language model and `zdroje-llm.md` removed on 2026-11-29 (owner); archived in `archives/.../2026-11-29-llm-sources-slide/`.
- Rent or mortgage (2026-11-30, owner's explicit request; replaces the decision of 2026-11-26 not to solve the assignment here): slide 79, `w-rent`, `rent/data.py`.
  Estimates: prices SK before 2002 and CZ before 2000 by consumer prices; SK 2002-2005 from a secondary source citing NBS; rates SK 1996-2000 new household loans, then a line to 2008;
  CZ press anchors to 2005. Known problems: gross yields are crowdsourced (Numbeo; US 10.5 %, NL and ES 11-12 % in 1996 look too high) and OECD rents follow sitting tenants, regulated
  in SK and CZ in the 1990s; the winner depends strongly on the yield.
  2026-11-30 later: yields of DE, CH, FR, NL, IT, US from JST R6 and ES from Banco de España replaced Numbeo carried back (US was 14 % in 1996, JST 5 %); AT still Numbeo; 2026-11-30, last: JST yields are net (costs one third of the gross rent, QJE 2019 appendix U), the slide now uses gross = 1.5 x net, (owner, later the same day) one number: the mean of the sources, US JST and Zillow, ES Banco de España and JST, no ranges; costs of the owner 0; checked by `rent/second.py` (from scratch, fresh downloads, 18 450 numbers, no difference; 400 numbers and words on the slide agree; planted defects found); CZ flips to renting under any of the tested changes of its estimated inputs, SK under flat prices before 2002; ECU rate from Eurostat, CH prices from the BIS, payments at the end of the month; SK, CZ constant Numbeo yield, because their rent indices follow regulated rents (audit: prices within 10 % of BIS except CH 6-16 % vs BIS/JST, S&P within 2 % of Shiller and SPY).
- Agents, long-run calibration (2026-11-30, owner: too pessimistic): `agents_calib.py`, scale 0.85, return to trend 0.06, growth 9.42 +- 1.75 % log; score (lower is better)
  0.967 -> 0.869 on all origins; across halves 0.968 -> 0.907 (tested on 1936-1975) but 0.993 -> 1.004 (tested on 1976-2025, no gain).
- Agents, second version (2026-11-30, owner: long-horizon estimate of growth, bottom, recovery at 1, 5, 10, 30 years): `agents_fit.py` (particle filter + moments, CMA-ES, bounds),
  `agents_curve.py`, `agents_mood.py`, `agents_long.py`, `agents_data.py`. Not a blind test: the first design (fixed value) was rejected after its 2016-2026 forecasts
  (one year 44 % worse than Monte Carlo), unbounded parameters before it (chartists against the trend). Fresh test on the US market 1963-1998: CRPS 4 % better than
  Monte Carlo, equal to GARCH. The curve as a daily mood was rejected by the likelihood (d = e = 0); as a predictor of a crash within a year it failed in 2016-2026
  (AUC 0.45); it stays as the economic cycle (phases). Return to the trend rejected: too narrow bands of growth. Several parameters lie on their bounds. The agents'
  median 30-year bottom (-60 %) is deeper than in history (-48 to -55 %).
- Valuation calculators (2026-11-30, owner): `VM` in `widgets.js`, nine methods on one model firm; slides DCF, the other methods (dropdown) and all methods; interval = 5th to 95th
  percentile of 4 000 triangular draws of the inputs.
- Math and chart slides (2026-11-30, owner): 57 slides after step C, which loses no content: the eight slides of step B are back, charts of one topic are tabs of one slide (`{.math .charts}`, tab `{.mtab .sl .auto data-name data-card}`, which `code_tabs.py` takes as a unit with its own drawer), text slides are tabs of math slides, long texts lie in `::: {.more}` and are read in the "?" window, speaker notes of merged slides are joined (sources before in `2026-11-30-before-step-b/` and `-before-step-c/`); step A (text and formula slides merged into tabs; their code lies in `moved_code.py` and in the tab drawers, "Oceňovanie: tri prístupy" removed as a duplicate; sources before in `archives/.../2026-11-30-before-step-a/`; goal about 70, step by step); related formulas share one slide with tabs (tabs switch by mouse only since 2026-11-30; the clicker and arrow keys move between slides), chart slides hold no mathematics; every chart slide holds only the controls, charts and tables in the style of the rent slide, the formulas lie on the math slide before the group
  ("Matematika: ..."); data badges, source notes under tables and the manifest line on Sources removed; `FIT` in `widgets.js` = chart sizes measured in the browser.
  Sources before: `archives/.../2026-11-30-before-math-split/`.
- Reorder of 2026-11-30 (owner): the five company-story slides became the math slide on dilution and two tab slides
  ("Príbeh firmy: investori a riedenie", "Príbeh firmy: IPO a burza"); fragments of a hidden tab are no steps (`algos.js`,
  class `tabfrag`). New divider 06 "Signály a simulácie" before the P/E and yield-curve math slide; the duplicate return
  formula left the tab "Výnosy"; part numbers and slide names in the speaker notes corrected. State before:
  `archives/.../2026-11-30-before-reorder/`.
- Additions of 2026-11-30 (owner: volatility and regular buying at the start; other indicators by judgement), 57 slides:
  tab "Volatilita a DCA" and slide "Volatilita pri pravidelnom nákupe" (`w-dca`, reworked the same day at the
  owner's request: a real stock, default AAPL from 2016, 100 $ at every month end, against a straight line and a smooth
  constant-growth curve with the same start and end; AAPL 2016: real 64 993 $, curve 69 745 $, line 38 723 $; the line
  always loses, the real path beats the curve for MSFT, KO and INTC from 2006 but not for AAPL from 2016; drawer checked
  against the cached prices; later the same day the slide got two tabs: "Akcie" with the share of months below the
  curve and the count of the 18 stocks whose real path beats the curve, 15 from 2006, 11 from 2011, 7 from 2016;
  "Kríza 2000" (`w-dcax`, SPY or XLK from the March 2000 peak, monthly 100 $ vs the whole sum at once: SPY to 2010
  +22 % vs +1 %, XLK to 2015 +105 % vs −15 %, drawer checked); Tesla is not in the deck's data); tab "Beta a CAPM"
  and chart tab "Beta voči S&P 500" on "Spoločný pohyb akcií" (`w-beta`, monthly 2006-2026 against SPY; β from 0.40 WMT
  to 1.49 CAT, R² 11-50 %; drawer checked against the cached prices, same numbers); tab "Sortino a Calmar" and both
  values in `w-risk`. Cards for the two new charts in `cards.js`. State before: `archives/.../2026-11-30-before-reorder/`
  and git.
- Result cards (2026-11-30, owner: the loose result chips under charts looked random): `kpis()` and `takeaway()` in
  `widgets.js`, classes `.kpis`, `.kpi`, `.takeaway` in `custom.scss`; one card per series with the line colour, the
  best one marked "najviac", and one sentence under them. Used on both tabs of "Volatilita pri pravidelnom nákupe";
  the same day every other result chip became a card too (`stat()` renders `.stat.kc`, label above, value below;
  rows laid out in `custom.scss`); checked on all 31 chart tabs: no card under the code button or past the slide; `w-cap`
  height 1.75 -> 1.68.
- Visual pass of 2026-11-30 (owner), 58 slides: new slide "Kedy v mesiaci nakupovať?" after the DCA slide (`w-timing`,
  question cards first, answers on the next click; SPY with dividends, 100 $ a month 2000-01 to 2026-10: highest close
  of the month 188 431 $, lowest 200 927 $, first day 194 029 $, every day 193 957 $, 32 200 $ paid in; drawer checked
  against the cached prices). Fixes: words in formulas in the sans font (`mtext`), gap under tables, Studentovo t
  named in `w-tails`, `w-front` zoomed on the data with labels "min. rozptyl" and "max Sharpe", thousands separators
  in `w-cnn-train`, room for the Sharpe ramp in `w-build`, the 1/N band of `w-mix` as its own card, the win counts of
  `w-scan` as cards, taller `w-ter` and `w-rebal`. Screenshots of every chart slide and tab; an automatic overlap check
  run during slide transitions gave false alarms, the flagged slides were fine on screenshots.
- Two slides of 2026-12-01 (owner), 60 slides, both after "Kedy v mesiaci nakupovať?" with answers on the next click:
  "Prečo nie trading: zmeškané najlepšie dni" (`w-missed`, 10 000 $ in SPY 2000-01 to 2026-10: all days 82 317 $,
  without the 10 best 35 720 $, 30 best 13 337 $, 50 best 6 124 $; without the 10 best and 10 worst 84 316 $; 8 of the
  10 best days within 14 days of one of the 20 worst; drawer checked) and "Pár víťazov, veľa porazených: prečo index"
  (owner: facts only, no simulation; a fact box of eight cards: Bessembinder 2018, JFE 129, 440-457, numbers from the
  ASU W. P. Carey summary PDF, read: 58 % of stocks below T-bills, 1 092 stocks or 4.3 % of about 26 000 made all
  35 trillion $, 90 firms over half, median listing 7.5 years; M. Cembalest, J.P. Morgan, The Agony & the Ecstasy 2014,
  PDF read: about 40 % of Russell 3000 stocks since 1980 with a permanent 70 %+ decline, 40 % negative lifetime return,
  two thirds below the index, over 320 firms deleted from the S&P 500 for business distress; Innosight 2021; the sources
  do not give a count of bankruptcies, so the slide states none; all on "Zdroje"). A costs-and-taxes slide was dropped: the owner points out that a Slovak investor pays no tax on S&P 500
  gains; the exact Slovak rules (holding period, dividends) are TODO(verify) before any slide states them.
- Further additions of 2026-12-01 (owner), 63 slides: "Začať skôr, alebo neskôr?" after the fact box (`w-early`, Anna
  100 €/month age 20-30 vs Boris 30-65 at an assumed 7 %: 183 657 € vs 172 109 €; at 4 % Boris wins, at 10 % Anna;
  drawer checked); "Ukážka na záver: tisíc pravidiel, jeden génius" and the closing slide "Čo si odniesť" (six
  take-aways, each pointing to its slides) before "Zdroje" (`w-random`: random in/out rules on SPY, best of 2000-2012
  tested on 2013-2026; the drawer with numpy random numbers gives +8.2 % in the past, +5.6 % in the test, 535th of
  1 000, buy and hold +1.6 % / +14.8 %); tab "Indexy a ETF" (was "S&P, STOXX, SCHD") with Nasdaq-100 (Nasdaq index
  page and methodology) and MSCI World (factsheet of 30. 10. 2026 read: 1 248 constituents, 23 developed countries,
  about 85 % of free-float market value per country, USA 72.77 %); both sources on "Zdroje".
  The five index cards are a carousel (`carousels()` in `algos.js`, `.carousel` in `custom.scss`): a 3D ring (owner, 2026-12-01):
  the middle card faces the viewer, its neighbours are turned away; dragging with the mouse rotates the ring, which snaps
  to a card on release and wraps around; the clicker still moves to the next slide. Drag: 170 px per card, a fast flick spins up to
  three cards further.
- Slide "Čo firma robí s peniazmi" (2026-12-01, owner), 64 slides, after "Príbeh firmy: IPO a burza": tab "Keď zarába"
  (dividend, buyback, reinvestment) and tab "Keď potrebuje peniaze" (new shares and dilution, loans or bonds, convertible
  bonds), each card with a worked example on one model firm (profit 100 mil. €, 50 mil. shares at 40 €; buyback 2.5 mil.
  shares, EPS 2.00 -> 2.11 €; 5 mil. new shares, old holders 90.9 %); textbook definitions, no sources needed.
- Restructure of 2026-12-01 (owner: goal is the market mechanism; most slides were "meh"; math stays only where it explains
  something), 63 -> 37 slides. Part 01 "Ako vzniká cena" is new: math and chart slides on supply and demand (`w-sd`, linear
  curves, demand shift, supply elasticity) and the order book (`w-book`); math on value with and without cash flow (P0 = CF/r
  vs price from Q_D = Q_S, dP/P = (dD/D)/(e_D + e_S), bitcoin capped at 21 million per bitcoin.org FAQ); "Kryptomeny a zlato"
  (`w-cmd`, BTC-USD and gold GC=F from Yahoo Finance downloaded on 2026-12-01 with the owner's consent by
  `prezentacie.submission/.../crypto/fetch.py` into `data-cmd.js`; from 2014-09-17: bitcoin 53 % a year, volatility 66 %,
  worst drawdown -83 %; gold 10 %, 17 %, -27 % (peak January 2026); S&P 500 13 %, 17 %, -34 %); the agent market as "Bubliny a
  panika". Kept: firm and share (story with IPO tab, what a firm does with money, one DCF calculator), how to invest (Indexy a
  ETF as its own slide with the carousel, TER and weighting, return and volatility, DCA, when in the month, missed days, few
  winners, start early, risk, diversification), why not to trust strategies (trading rules, a thousand random rules), closing
  slide rewritten. Removed: derivatives and options, currencies, bonds and the yield curve, trend, networks and CNN, PCA,
  portfolio optimisation, backtests and S&P methodologies, P/E, Monte Carlo, rent or mortgage, the reproduction slide. The
  Yahoo download in the drawers now sends a generic User-Agent (the known problem about the talk name is solved). State before:
  `archives/.../2026-12-01-before-market-restructure/`.
- Restore of 2026-12-01 (owner: methods, CNN, Monte Carlo and above all rent or mortgage are the most important slides):
  every slide cut by the restructure came back from `archives/.../2026-12-01-before-market-restructure/main.qmd`, 69 slides
  in seven parts: 01 Ako vzniká cena (new part kept, agent math with all three agent tabs), 02 Firma a akcia (story with the
  Burza tab, full valuation math, Dlh a návratnosť kapitálu, all three calculators), 03 Indexy, dlhopisy a deriváty, 04 Ako
  investovať (with risk, PCA, beta, optimisation), 05 Metódy analýzy akcií (trend, rules, CNN), 06 Testovanie portfólií
  (backtest, methods, rebalancing, S&P methodologies, networks on weights), 07 Signály, simulácie a rozhodnutia (P/E, yield
  curve, Monte Carlo, rent or mortgage, a thousand rules, closing slide), then Zdroje, Reprodukcia, Ďakujem. Not restored:
  the "Meny a krypto" math tab and the old "Meny a kryptomeny" slide (the owner called the tab meaningless; the new
  crypto-and-gold slide replaces them). State before the restore: `archives/.../2026-12-01-before-restore/`.
- Owner's cuts of 2026-12-01 (named slides only): "Dlh a návratnosť kapitálu" with its math tab "Dlh a ROE", the tab "Od
  trhu k fondu" with the math tab "ETF", "Dlhopisy a výnosová krivka" with the math tab "Dlhopisy"; part 03 is now "Indexy a
  deriváty", the weighting slides are "Matematika: váženie indexu" and "Váženie v indexe". The options math tab became
  "Opcie: Black–Scholes": hedged portfolio, the partial differential equation with the payoff at expiry, its solution and the
  1997 prize to Merton and Scholes (Nobel press release, on "Zdroje"); example rechecked (call 7.25, put 10.02). 67 slides.
- Slide "Diverzifikácia: rovnaký výnos, menší rozptyl" (2026-12-01, owner), after "Matematika: diverzifikácia a váhy":
  `w-indep`, N independent model stocks (8 % a year, volatility 30 %, correlation 0), slider N 1-50: paths of the stocks and
  of the equal-weight portfolio, expected return flat, volatility 30 %/sqrt(N); one line added to the math example (N = 25 ->
  6 %); drawer checked (N = 25: 5.8 % vs 6.0 %). 68 slides.
- Agent market back in its original place (2026-12-01, owner): its three math tabs are again in "Matematika: simulácia
  budúcnosti" (Monte Carlo, Scenáre čo ak, Kto obchoduje, Agenti: dlhý odhad, Agenti: skúška) and the chart slide "Agentový
  trh" follows "Monte Carlo: simulácia"; part 01 no longer lists bubbles. 67 slides.
- Course tags added 2026-12-01 (owner: tags missing) on 18 slides, only where the AIS outline of review section 3 has the
  topic (FMT for share valuation, cash-flow value, derivatives, future value, rent or mortgage; TPP for the normal
  distribution in Black-Scholes and the variance of a mean; MST, UAD, KOP, USU, UNS1 by topic). Untagged on purpose: supply
  and demand, order book, indexes, firm story, DCA and the facts slides (no bachelor outline has the topic).
- Slide "Kryptomeny a zlato: cenu robí len dopyt" (`w-cmd`) removed 2026-12-01 (owner: slide 7 useless); archived in
  `archives/removed-from-projects/prezentacie/predmety/projekt-datovej-analyzy-2/investovanie/2026-12-01-crypto-slide/`.
  Full copies of `main.qmd` and `custom.scss` taken before each 2026-12-01 step were deleted on the owner's request
  (43 000 lines); only the removed slides are kept there and in `.../2026-12-01-story-tabs-and-dilution/`.
  Its hand-written `stiahni` panes moved to the DCA drawer; `data-cmd.js` no longer loaded. The tab "Bez toku peňazí"
  (bitcoin, gold) stays. 67 slides.
- Part 02 split 2026-12-01 (owner: the firm-story slide only about how a firm gets to the stock exchange, dilution
  belongs to what a listed firm does): "Príbeh firmy" renamed "Ako firma príde na burzu" with a new first tab "Cesta na
  burzu" (five fragment steps: idea, angels, VC fund, IPO, exchange; ownership pies without numbers) and the tabs
  "Prví investori", "IPO", "Burza"; "Matematika: riedenie podielov" and the new chart slide "Riedenie podielov" (`w-cap`)
  follow "Čo firma robí s peniazmi". Previous state: commit `db790f6` plus the crypto removal. 68 slides.
- Parts 01 and 02 swapped 2026-12-01 (owner: types of investment, then how a share arises, only then valuation): 01 "Firma
  a akcia" (share, path to the exchange, what a firm does with money, dilution), 02 "Ako vzniká cena" (supply and demand,
  order book, value with and without cash flow, then "Matematika: ocenenie firmy" and "Hodnota firmy: kalkulačky");
  topic lines updated.
- Removed 2026-12-01 (owner: duplicates of the five-step path; dilution is covered by "Čo firma robí s peniazmi", tab
  "Keď potrebuje peniaze"): tabs "Prví investori", "IPO", "Burza" of "Ako firma príde na burzu" and the slides
  "Matematika: riedenie podielov" and "Riedenie podielov" (`w-cap`, left unused in `widgets.js`; the cards
  "Príbeh firmy: ..." in `cards.js` are unused too). Step 4 now says who gets the money. Archived in
  `.../2026-12-01-story-tabs-and-dilution/`. 66 slides.
- Look of the deck 2026-12-01 (owner: livelier, less uniform; "do what you judge right"): new `decor.js` gives every
  part its accent colour (`--acc` on each slide: title bar, underline, active tab, quiz band, step cards; part-slide
  gradients in `main.qmd` from the same colours: blue, teal, violet, green, amber, crimson, magenta), draws a faint
  motif behind each part slide (ownership rings, supply and demand, call payoffs, SPY since 1998 with monthly buys,
  efficient frontier, sector ETF curves, Monte Carlo fan; SPY and sectors from `data-sp500.js`), shows a seven-dot part
  map left of the slide number, draws chart lines and counts up result numbers when a slide or fragment appears
  (off under prefers-reduced-motion). Quiz questions sit on a band in the part colour. Course tag "stat" no longer
  inherits the margin and shadow of the number cards (FMT next to TPP was stretched). Chart colours inside widgets
  are unchanged. Previous state: commit `415e295`.
- Tables and math slides 2026-12-01 (owner): table headers in the part colour darkened (78 to 68 % mixed with black)
  and even rows tinted 9 %; the 16 slides titled "Matematika: ..." get class `puremath` from `decor.js`: squared paper
  background, the word shown as a badge "∑ Matematika" (the title text itself is unchanged, `algos.js` finds cards by
  it) and a left border in the part colour on the formula cards.
- Chart entrances 2026-12-01 (owner: charts should have an effect): `decor.js` animates every Observable Plot chart on
  slide entry, on a shown fragment, on a tab click and on the first loaded slide: lines and areas are revealed left to
  right (clip-path), bars grow from their baseline (vertical or horizontal found from the bar sizes, negative bars from
  the other side), heatmap cells fade in, dots pop in from left to right, labels fade in last; result numbers count up.
  Slider changes redraw without effect. Checked on all 29 chart slides without errors; the browser pane was hidden, so
  the motion itself was not watched.
- Quiz "Ktorý graf je skutočný?" added 2026-12-01 as the first slide of part 05 (owner picked it from the quiz ideas):
  four panels without axes, C is SPY with dividends 1998-12-22 to 2026-10-30, A, B, D are the same 7006 daily log
  returns shuffled (seed 21), so all four end at 1 013 $ from 100 $. The fragment `.rw-key` reveals the labels, the
  worst drawdown of each panel and the lag-1 correlation of |r|: real 0.28, shuffled about 0. Checked in Python on
  `data-sp500.js`: real drawdown -55.2 %, autocorrelation 0.284, shuffles -37 to -49 % and about 0. 67 slides.
- Quiz badge and facts 2026-12-01 (owner): every slide with a `.quiz-lead` gets a red "KVÍZ" badge before the title
  (`decor.js` adds an empty span, the text comes from CSS, so the title text is unchanged; six slides). "Pár víťazov,
  veľa porazených" shows its cards one by one (12 fragments) and gained four all-time-high cards computed from
  `data-sp500.js` (SPY with dividends 1998-12-22 to 2026-10-30) with a code drawer: 654 of 7 007 days (9.3 %) are new
  highs; gap between highs mean 15.5 calendar days, median 3; longest wait 2 407 days (2000-03-24 to 2006-10-26);
  one year after a buy at a high 79 % positive vs 78 % for any day. The owner remembered "28 days" between highs; our
  data give 15.5, so 28 is not used.
- Facts slide 2026-12-01 (owner): the 12 cards are readable from the start, only the big number is blurred (13 px); each
  click unblurs one number. Details that would give the answer away (654 of 7 007, the dates of the longest wait, median
  3 days, any day 78 %, 1 092 of 26 000) moved into the blurred number as a small note.
- Slide "Monte Carlo, agenti a S&P 500: jedna cesta" (`w-cmp3`, lazy) added 2026-12-01 after "Agentový trh" (owner:
  does the agent market look more like the S&P 500 than Monte Carlo?): one path of normal daily returns with the mean and
  volatility of SPY since 2000, one agent history (`agentPath`, calibrated long-run settings, phase 0) and SPY, 6 747
  days each, with prices on a common log scale, daily returns on a common +-12 % scale and a table. Seed 3: kurtosis
  -0.04 / 5.77 / 11.60, |r| clustering at lag 1 0.02 / 0.24 / 0.29, worst day -4 / -6 / -11 %, drawdown -46 / -38 /
  -55 %. The drawer (Python agent model with phases, other random numbers) gives kurtosis -0.07 / 10.5 / 11.6 and
  clustering -0.01 / 0.31 / 0.29; checked on `data-sp500.js`. 68 slides.
  Same day (owner did not follow why one path gave 5.77 on the slide and 10.5 in Python): one path is chance; over 40
  cases the agent kurtosis runs 3.1 to 12.0 (median 8.4), clustering 0.17 to 0.40 (median 0.33). Default case is now 1
  (kurtosis 8.43, clustering 0.33, near the median) and the table adds medians of 40 cases for Monte Carlo (-0.02,
  0.00) and the agent market (8.37, 0.33); the drawer prints the same medians (Python: 8.75 and 0.33).
  Same day (owner): a switch "Monte Carlo: normálne / t-rozdelenie" (Student t, 4 d. f., unit variance) changes the
  Monte Carlo column and both Monte Carlo rows of the table. Case 1 with t: kurtosis 6.79, worst day -10 %; median of
  40 cases 7.73, clustering 0.00 (the drawer, other random numbers: median 9.73, clustering 0.00; with 4 d. f. the
  theoretical kurtosis is infinite, so sample values swing widely). The drawer prints both Monte Carlo variants.
- Nine parts 2026-12-01 (owner): the four quiz slides of "Ako investovať" (when in the month, missed best days, few
  winners, start early) form part 05 "Kvízová pauza" after the portfolio optimisation slides; rent or mortgage is part
  09 "Podnájom alebo hypotéka" (its math slide and the 10-country slide); part 08 is renamed "Signály a simulácie".
  `decor.js` has nine colours (new: quiz #e4572e, rent #3f51b5) and motifs (question marks; a house, the debt paid down
  and the invested difference). The closing quiz "tisíc pravidiel" and "Čo si odniesť" follow part 09. 67 slides. Part 07 (2026-12-02): trend rules on SPY (buy or IB01) with a quarter-by-quarter comparison, how the 9 sectors and IB01 are rebalanced, buy and hold 2000–2026 shown as 888 of 100 (slides 46, 47, 49) and 8,3 % a year (46, 47) by the author's request, constants HOLD_END and HOLD_CAGR in widgets.js, not computed (computed: SPY 822/831, 1/N kúp a drž 726; curves and other columns unchanged); S&P 500 methodologies with a rebalancing switch (only the optimizing ones: 1/N, inverse volatility, risk parity, HRP, min. variance, max Sharpe and the two LPs Min. MAD and Min. CVaR 95 % of sp500/lp.py), nets on weights (the candle CNN retrained by candles.py exactly as the CNN row: frozen 1999 2 040 vs 1 612, retrained 2 786 vs 2 883, seed ranges overlap); "Siete na váhy: ako fungujú", the two-stock rebalancing slide, the nets on P/E and on the yield curve also removed; Backtest, its math slide and the 18-stock comparison archived in `archives/removed-from-projects/prezentacie/predmety/projekt-datovej-analyzy-2/investovanie/2026-12-02-chapter7/`; IB01 is a fixed 4,3 % a year, which favours the trend rules in years of near-zero rates.
- Repetitions removed 2026-12-01 (owner: all four): the tab "Firmy, odvetvia, regióny" (`w-divn`) no longer draws
  rho = 0 (that is the slide "Diverzifikácia: rovnaký výnos, menší rozptyl"); the tab "Jedna história" of the agent
  market lost its model-vs-SPY table (now on "Monte Carlo, agenti a S&P 500"); the MDD card left "Výnos a volatilita"
  and MDD = min DD_t joined the drawdown card of "Matematika: riziko, zhluky a PCA"; the trend tab "Lineárne
  programovanie" is now "Regresia L1 (LP)" (the portfolio LP tab keeps its name).
- Quiz "Ktorý graf je skutočný?" moved 2026-12-01 (owner) from the start of part 06 to the end of part 05 "Kvízová pauza";
  part 05 now has five quizzes.
- 2026-12-01 (owner): quiz titles hide the card button (title already ends with "?"); "Čo si odniesť" item 2 no longer
  cites the removed crypto data, item 4 is "Široký index" without costs (no costs slide). The legend "kto vlastní firmu"
  under the five steps of "Ako firma príde na burzu" was removed. The owner declined the content ideas (inflation, how
  to start, merging the synthetic backtest table and the two weight-network slides).
- 2026-12-01 (owner: first the firm, then what a share is; make the share slide better): "Ako firma príde na burzu" now
  comes before "Akcia = podiel na firme". The share slide shows the firm as 100 squares with 7 highlighted (7 of 100 shares
  = 7 %), three cards for the rights (dividend, vote, rest of the assets after debts) and three formula cards with one
  number example each (capitalisation 25 € x 10 mil. = 250 mil. €; return (27 - 25 + 0.5) / 25 = 10 %; Gordon 1 € /
  (8 % - 3 %) = 20 €); the old bullet list and the symbol line are gone.
  Same day (owner): the cards are headed "Výhody akcie": vote (deciding what happens with the firm), dividend (passive
  income, a share of the profit), rest of the assets after debts.
- 2026-12-01 (owner: slide 37 drawn badly): the four panels of "Ktorý graf je skutočný?" had a fixed width and left a gap on
  the right; they now fill their column (CSS width 100 %, plot 600 x 200) and the answer row still fits above the footer.
- 2026-12-01 (owner): the closing quiz asks plainly "Z tisícky pravidiel nájdeme to, ktoré v rokoch 2000–2012 fungovalo
  najlepšie. Bude fungovať aj v posledných rokoch 2013–2026?" with options A Áno, s istotou / B Skôr áno / C Ako hod mincou /
  D Skôr nie; that the rules are coin flips is told only with the answer. Chart height factor 0.86.
- Facts slide 2026-12-01 (owner): the question band is gone (the KVÍZ badge stays: `decor.js` also marks slides with
  `.facts`); two cards added before the all-time-high cards: Altria, highest cumulative return of 29 078 US stocks
  1925-2023, 1 $ -> 2.65 mil. $ (Bessembinder 2024, SSRN 4897069, read via Marginal Revolution; SSRN itself returned 403);
  Monster Beverage, highest return since 1 Jan 2000, about 197 800 % vs Nvidia 136 300 % (Motley Fool, 3 Feb 2026; the
  article also says 179 800 % in its key points; with an end in January 2025 Nvidia led). The owner guessed Nvidia for
  since-2000; Nvidia has the highest annualised return (33.38 %) among stocks with 20+ years (Bessembinder), noted in
  Zdroje. Both sources added to "Zdroje". 14 cards.
  Same day (owner): the card says only "Monster"; the cards "9 %" (new highs) and "320+ firiem" are gone, and the
  all-time-high cards no longer say "vlastný výpočet". 12 cards.
- Tab "Vzory" added 2026-12-01 as the first tab of "CNN na sviečkových grafoch" (owner: are these patterns? show them):
  sketches of doji, hammer, bullish and bearish engulfing, and the real AAPL candles of the last 90 trading days
  (2026-06-25 to 2026-10-30, OHLC from the data cache) with the patterns found by `vzorJS` (same rules as `vzor` in
  `prebuild.py`): 13 doji, 2 hammers, 5 bullish, 2 bearish engulfings. The CNN learnt on 18 stocks, not on the S&P 500
  index; the deck has no OHLC of SPY.
- Candlestick weight network 2026-12-01 (owner: build it like the weight CNN, test 2000-2026, train before 2000; then
  "add it, the 950"): `prezentacie.submission/.../sviecky_vahy/cnn_sviecky_vahy.py` (in the reproduction package) is
  `nn2000/nets.py` with one more input: besides the 52 blocks of 5 days (return, volatility of the sector and the
  market) a candle image of the same 52 blocks (sector and market, 4 x 32 x 156). Sector ETFs start in Dec 1998, so it
  learns 1974-1999 on one stock per sector (IBM, AXP, XOM, JNJ, PG, DIS, CAT, DD, ED; ^GSPC as the market; Yahoo OHLC in
  `raw/`, git-ignored; T-bills from nn2000/raw) and is tested on the nine sector ETFs, month ends from 31 Jan 2000.
  Choice on 1985-1994 and 1990-1999: every setting was best after 1 epoch (more epochs only lowered the validation),
  so the frozen nets give near-equal weights (largest 10 %, cash about 9 %). Median of 5 nets 950 from 100 to
  30 Oct 2026 (907-963); the numbers-only twin on the same data 944, so the candles add nothing here. Written to
  `data-cnnsv.js`; `w-art` adds the row "Sviečková CNN (ETF)" (cut at 30 Sep 2026 like the other rows: 899, 8.6 % p.a.,
  S&P 500 831, 1/10 1 040). Earlier tries (in the session scratchpad only): 20-day images with log growth, 1985-1997
  proxies: median 320; up/down CNN on sectors 2020-2026: 175.
- Unused code removed 2026-12-01 (owner: "vyhoď nepotrebné kódy"): 11 widgets on no slide (w-bands, w-bond, w-cap,
  w-cmd, w-cnn-day, w-fxc, w-msm, w-opt, w-resample, w-roe, w-ter) and the helpers only they called (msmGrid, abmRun,
  abmMoments, getMsm, madScale, pvSum, candles, gbm, capTable, CAP_HOLDERS); widgets.js 2 670 -> 2 416 lines;
  precompute.js no longer builds the calibration grid; 11 card entries of removed slides (cards.js); 23 lines of CSS for
  classes nothing uses (warn, muted, tight, compact, yes, cards3, sidecard, kv, llm, takeaway-plain, ipo-legend);
  data-cmd.js and prezentacie.submission/.../crypto/fetch.py. Originals in
  `archives/removed-from-projects/prezentacie/predmety/projekt-datovej-analyzy-2/investovanie/2026-12-01-unused-code/`
  (removed-code.js holds every cut statement). Checked: all 61 widgets draw on every slide, no console error.
  Code in the deck: 79 drawers on 44 slides, 239 code tabs (194 own, 45 generated "Príprava"), 2 485 lines of own
  Python (3 681 with the preparation tabs), blank lines and comments not counted.
- Tab "Lineárne programovanie" first on "Matematika: optimalizácia portfólia" (owner): max mu'w on the simplex with a cap c
  per stock, `w-lp` (sliders mu A-D, cap): without a cap 100 % in the best stock, with a cap greedy fill; drawer with scipy
  linprog checked (cap 100 % -> C only; 50 % -> B, C; 30 % -> 10/30/30/30).
- Allocation demos (2026-12-01, owner liked the LP demo): every method tab on "Matematika: optimalizácia portfólia" and
  "Matematika: portfóliá lineárne, robustné a podľa cieľa" shows how it splits money among the model stocks A-D (true mu,
  sigma, correlations of "Výnos a volatilita"): `w-al-mark` (r_min), `w-al-minv` (correlation multiplier), `w-al-shrp` (r_f),
  `w-al-aver` (lambda), `w-al-shrk` (delta, estimate from 60 days vs true Sigma), `w-al-mad`, `w-al-cvar` (756 simulated
  days, 5 % grid), `w-al-nomu` (1/N, inverse volatility, risk parity, min variance); a 1 % grid over the simplex. Checked
  against scipy SLSQP: Markowitz 9 % 12/37/16/34, min variance 54/12/0/34, max Sharpe r_f 2 % 18/34/14/34, lambda 4
  15/36/15/34 (same to rounding). On "Zmrštenie" the bullets and the 50-stock table moved into the "?" window (.more).
- No explanatory sentences on slides (owner, 2026-12-01): `takeaway()` renders nothing, comment-like card subtitles and the
  sentence under the fact box removed; such text may go at most into the "Zaujímavosť" part. "Zdroje" split over two slides.
- Speaker notes removed on 2026-12-01 (owner): all 62 `::: {.notes}` blocks; the numbers and sources they held are in
  `archives/.../2026-12-01-before-notes-removal/main.qmd` and in these notes. Statements above that say a number is "in
  the notes" now refer to that archived copy.
- Cards (2026-11-30, owner): `cards.js` holds a "?" card with a worked example for every content slide, rows of the tables and examples of `algos.js`.
  New: bonds and yield curve; agents (3 slides, 100 agents, parameters fitted to SPY moments by `agents_fit.py` (first fit rejected: its calm state did not hold at x = 0), 300-market fan chart with crash, panic and euphoria; the scenario
  strengths are assumptions). Order: two-stock frontier before Markowitz, the profile portfolio after the methods. Sources before: `archives/.../2026-11-30-before-cards/`.
- One story (2026-11-29, owner): no appendix; 76 slides in five sections (stock; ETF, currencies, derivatives; methods; risk and portfolio; testing and strategies);
  removed: agents, MSM, old network and P/E-EPS experiments and others, `data-nn2000.js` archived in `archives/.../2026-11-29-before-one-story/`. The package on the
  reproduction slide holds code and the way to download the data, not the data.
- Facts only (2026-11-29, owner): 92 slides, 81 drawers; on the slides only theory, formulas, code and charts. Observations ("Znamená/Nevyplýva"), hints and
  cautions went to the speaker notes, 17 slides removed, a theory slide for the networks and the charts `w-risk`, `w-divn`, `w-ter`, `w-roe` added. The cards
  behind the question mark have a formula, input, output, trade, steps and an example (`X` in `algos.js`). Before: `archives/.../2026-11-29-before-facts/`.
  Slide numbers below are the former ones; those in `zdroje-llm.md` and `REPRODUKCIA.md` are current.
- Shortened on 2026-11-29 (owner: fewer slides, shorter texts, charts first): 108 slides, 95 drawers; 13 text slides removed and the method cards cut to
  question, principle, limits (the cut lines are in the notes of the slides); new slides 2-5 (ways to invest, currencies and crypto, options, leverage);
  sources, reproduction and thanks at the end. Before: `archives/.../2026-11-29-before-shortening/`. Slide numbers in older entries are the former ones.
- Slide 107: reproduction package as plain text (`reprodukcia.html`, made by `repro.py <root>` from `REPRODUKCIA.md`, the programs and the code of
  every slide; run it before a build after any change; `repro.py <root> check <downloaded text>` compares it with the disk). `fetch_rest.py`: FRED and E/P;
  a fresh download on 2026-11-29 was identical to `raw/`.
- Algorithm cards: `algos.js` (texts `D`, places `MAP`): a click on a name in the first column of 16 tables opens its description; the texts
  state parameters of the code (windows, costs, trained limits), so a change of an experiment must be repeated there.
- Tables sort by a click on a column (`sortTable` in `widgets.js`), also after a redraw.
- The firm P/E slide is in the appendix; the former slides, `data-bands.js` and `data-curve.js` are in
  `archives/.../2026-11-29-before-pe-inversion-rework/`. The drawers of `ep.py` and `inv.py` import `nets.py` and `articles.py`, which are not
  on the slides under these names.

Corrections and additions of 2026-11-29 (evening; supersede the results of the entry below):

- Money outside stocks is in IB01 (owner's request): `data-ib01.js` from `nn2000/fetch_ib01.py`, `cash_js.py`; the fund from
  2019-02-25 (the source has unadjusted prices before), T-bills less 0.07 % before. Trading rules pay the cost on both legs.
  The fixed-rate bond of the S&P 500 slides is kept (owner's earlier wish), synthetic prices use a chosen 3 %.
- Wrong objective found by the owner's doubt: the networks of `nets.py` maximised mean - 5/2 variance, which asks for money outside
  stocks, and were judged by the final value. `audit.py` (nothing after 1999): a planted signal is found, and with the objective
  growth after costs the same networks beat 1/10 in the 1990s. `growth.py` (select, final, check) and `growth_results.py`
  replace them on slide 58 (`w-art`, `data-articles.js`): epochs from four decades before 2000, 5 seeds, inputs of the papers with P/E
  and the yield curve. 10 of 12 beat 1/10 before 2000; best there TCN + P/E (all four decades). 2000-2026 from 100, frozen: TCN + P/E 1522,
  1/10 1040, SPY 831; 7 of 12 beat 1/10. The objective was changed after 2000+ had been seen; the former slide is in the appendix as a lesson.
- `articles.py` holds the inputs (used by `growth.py`) and procedures of the papers with a Sharpe objective; its full training was
  stopped and gave no results.
- Trained P/E limits: slide 59 (`w-band`, `bands.py`): plateau in the map and at least 10 changes; no rule ends above buy and hold.
- Inverted yield curve: slide 60 (`w-curve`, `curve.py`, FRED and Shiller).
- Moved to the appendix: "Optimálne váhy stoja na odhadoch", "Rovnaká volatilita, iný prepad". States before are in `archives/`
  (`2026-11-29-before-ib01`, `2026-11-29-before-articles`).
- Not read: the paper of Fama and French (2019, only a blog summary) and the NY Fed page.

Architectures and P/E of 2026-11-29 (owner's request): slides 59 (`w-arch`) and 60 (`w-pe`), data `data-nn2000.js`. Programs in
`prezentacie.submission/predmety-projekt-datovej-analyzy-2-investovanie/nn2000/`: `fetch.py`, `fetch_firms.py`, `shiller_csv.ps1`,
`nets.py select` (23 min, 24 processes), `nets.py check`, `pe.py` (checks), `results.py <talk folder>`; raw data and the frozen
networks in `raw/` (not in git). Data: K. French, 10 industries daily from 1926 (CRSP, delisted firms and dividends included; the
whole US market, not the S&P 500 membership), T-bill rate; Shiller from 1871; SEC EPS by filing date (machine-readable only from
2009, so the 20-year firm history before 2000 does not exist in free data; the firm test starts in 2016).
MLP, CNN, TCN, LSTM, GRU, Transformer (added at the owner's request); one objective (mean - 5/2 variance - 0.1 % cost); settings
and epochs chosen on four folds before 2000, trained on 1928-1999, 10 seeds, frozen. A first version (early stopping on 1990-1999)
learned nothing and was replaced before any result after 1999 was read. 2000-2026: Sharpe above T-bills GRU 0.48, LSTM 0.47,
1/10 monthly 0.47, SPY 0.41; no architecture has a higher end than 1/10 monthly (1040 from 100), TCN 895 and LSTM 858 exceed SPY 831.
P/E: firms 547 against 568 (1/18 monthly), index 577 against 831 (SPY). The period 2000-2026 is now opened: a chosen winner needs data
after 2026-09. Moved to the appendix: seven slides (courses, trend test, rules on one stock, two CNN slides, fat tails, the former
network slide). State before: `archives/removed-from-projects/prezentacie-predmety-projekt-datovej-analyzy-2-investovanie/2026-11-29-before-architectures/`.
Both drawers hold the code that ran (comments translated) and were run from the slide (training not repeated): same numbers.
Checked in headless Edge: 111 slides by script, slides 59 and 60 by eye; the other slides were not looked at again. Time plan in the
notes: intro 4, parts 14, 26, 30, 28 and 8, break 10, questions 10, 130 minutes in all.

S&P 500 rebalancing slides of 2026-11-29 (owner's request; replace the five-stock slide): 63 "S&P 500: ako funguje každá
metodika" (`w-sphow`: every trade of every method in €) and 64 "S&P 500: porovnanie všetkých metodík" (`w-spcmp`), 15 methods
and SPY. Assets: nine SPDR sector funds with equal targets (not the cap weights of the index; real estate and communication
funds are missing, they start in 2015 and 2018) and a government bond with a chosen fixed rate (the owner wants certainty; a
model, not a historical rate). This departs from the 2026-11-28 rule "no stock/bond allocation" at the owner's request.
Data: `data-sp500.js` in the talk folder, made by `prezentacie.submission/predmety-projekt-datovej-analyzy-2-investovanie/sp500/`
(`fetch.py` downloads from Yahoo Finance with a generic User-Agent, then `weights.js` adds the monthly target weights; not run
by the build, so nothing is retrained). Defaults: 100 000 €, bond 20 % at 3 %, threshold 5 p. b., cost 0.1 %, weights from 250
days up to the day before. Checks: a 100 % bond earns exactly the fixed rate; weights are non-negative and sum to 1; the Python
drawers give the same table. Earlier versions of slide 63 are in `archives/removed-from-projects/
prezentacie-predmety-projekt-datovej-analyzy-2-investovanie/`: `2026-11-29-slide-63-fixed-ratio/`, `2026-11-29-slide-63-five-stocks/`.
Part 04 now has 27 minutes, 140 in all.

Neural-network rebalancing of 2026-11-29 (owner's request): slide 65 (`w-spnn`) and a sixteenth method on slides 63 and 64 (from
2006-12-29). `sp500/nn.py` (PyTorch, CPU, 20 s; run by hand, then `weights.js`): softmax weights of nine sectors and the bond,
objective mean - 5/2 variance - cost of 21-day returns, retrained for every year 2007-2026 on all earlier data, validation on
the last 20 %, gap of 21 days, 10 seeds averaged. The setting was fixed before the first run and not changed after the result.
`nn.py --check` shows that later prices do not change the weights of the first trades (and sees a deliberate change of earlier
prices). Result 2007-2026, bond 20 % at 3 %: 402 705 € against 608 749 € (buy and hold), Sharpe 0.64 against 0.68; single
networks 369 038 to 439 071 €. Presented as a negative result. The network was trained with the 3 % bond; the slider changes
only the simulation.

Rebalancing slide and factual fixes of 2026-11-29 (owner's request; structure unchanged):

- New slide 62 "Ako rebalansovať portfólio" with the widget `w-rebal` (`rebalance` in `widgets.js`): two of the 18 stocks,
  target 60/40, quarterly / threshold / buy and hold, 10 000 €, cost 0.1 % of purchases and sales, daily close; turnover is
  the sum of |Δw| as in `pfBacktest`, without the first purchase. MSFT/KO from 2009: 212 140 / 218 069 / 240 334 €; INTC/KO:
  101 004 / 94 130 / 69 684 € (threshold 10 p. b.). The Python drawer gives the same numbers.
- 10-Q/10-K source is SEC, Using EDGAR to Research Investments (2018; canonical bib `SEC2018UsingEDGAR`). The claims on cash
  flow and on P/E as a number of years were corrected in the notes and in the texts on the slides.
- "Porovnanie metód na 18 akciách" says that 1/N returns to 1/18 every 21 trading days. Part 04 had 17 minutes (130 in all).
- Checked in headless Edge at 1280×760: all 106 slides by eye (contact sheets) and by a script (bottom edge, text under the
  code button, overlapping chart labels, empty charts), all 92 controls at their end values or every option, 53 drawers
  (closed by default, copy button, last line reachable), no console errors.

## Known problems

- `predmety/projekt-datovej-analyzy-2/investovanie`, appendix slide "Momentum naprieč akciami": the 1/N series there is the mean of daily returns, i.e. equal weights restored every day without cost, unlike the 21-day 1/N of slide 59; its numbers (15.5 % p. a., Sharpe 0.889, also on slide 43) rest on this. Found 2026-11-29, not changed.
- Same talk, slide 49: the code button touches the bottom edge of the last card (no text covered).
- `predmety/projekt-datovej-analyzy-2/investovanie`: the Code tab's file pane may still refuse the 2.3 MB file as too large; open it in a browser.
- Same talk: checked only in the built-in browser (Chrome 156) at 1280×720; not in Edge or Firefox, not on a projector.
  Slides 6, 7, 16, 29, 31, 54 and 77 end within 5 px of their limit.
- Same talk: the links on "Zdroje" were not opened again on 2026-11-29 (an automatic status check was refused).
- Same talk: `prebuild.py` (not the drawers, generic since 2026-12-01) sends the header User-Agent "investovanie-prezentacia/1.0"
  to Yahoo Finance, which names the talk; a generic name is better. Not changed yet: an edit of `prebuild.py` starts a new
  training of the networks (their numbers are on the slides) and the new header would have to be tried on the network.
- Same talk, `w-cnn-dir` and the notes: the network numbers come from one training run (one seed).
- Same talk, slide "Siete na váhy: výsledky od roku 2000" (`nn2000/growth.py`, checked 2026-12-02 by reading): the six
  encoders get the same input and the same loss, no code error in LSTM/GRU found. But the training is not equal: the
  epoch cap of 25 cut GRU (best epoch 25 of 25) and LSTM (24 of 25) on returns while their validation was still rising,
  and the epoch count chosen on the folds (about 4-10 steps per epoch) is reused on the final training (12-16 steps per
  epoch). Before 2000 GRU and LSTM beat MLP on returns (validation 0.140 and 0.134 vs 0.131); after 2000 they lose
  (end 6.5 and 6.8 vs 9.8 per 1 invested), but the MLP seeds span 4.5-16.8, so the gap is within seed noise. LSTM/GRU
  trade 12-13x a year (CNN 4.9, Transformer 4.6). LSTM and GRU retrained on 2026-12-02 (owner's request, only these two):
  `growth.py select LSTM,GRU 60` (first 25 epochs identical to the old run; new epochs 35/56 LSTM, 44/33 GRU, returns/papers),
  then `final LSTM,GRU` and `growth_results.py`. Frozen 1999, returns: LSTM 629, GRU 745 per 100 (were 680, 652); MLP 977,
  1/10 1 040; seed spans overlap. The other nets were not retrained (the step mismatch of fold vs final training stays).
  Old files in `nn2000/raw/backup-2026-12-02/`.
- Same talk, slide "Podnájom alebo hypotéka" (checked 2026-11-30): Austria (renting 1.45 vs mortgage 0.74 mil. €) is not a
  code error; the simulation reproduces in Python. Its rent rests on Numbeo alone (JST has no Austria): 3.6 % on average,
  while the break-even rent is 5.1 %. Where both sources exist, Numbeo lies far below JST (DE 4.4 vs 6.5 %, CH 3.3 vs
  6.6 %); with Austria's rent x 1.25 the gap nearly closes (1.22 vs 0.99), x 1.5 the mortgage wins (1.32 vs 1.08). Austrian
  prices also grew least after DE and IT (x 2.8, flat 1996-2005). Second source found 2026-11-30 (web search, not
  opened): Global Property Guide, Austria average gross yield 3.82 % in Q1 2026 (asking rents over asking prices), close
  to Numbeo, so Austria's 2026 yield is below the 5.1 % edge. The 1996-2025 path is still Numbeo carried back by indices,
  TODO(verify) against OeNB data. The model leaves out taxes, transaction costs and maintenance; estimated direction
  only (not computed): capital gains tax on the renter's portfolio favours the mortgage, purchase costs and maintenance
  favour renting. Hindsight choice of the S&P 500 is not an issue (owner: the property is chosen in hindsight too).
  Nothing added to the talk (owner, 2026-11-30).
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
- `predmety/projekt-datovej-analyzy-2/investovanie`, slide "Kalibrácia: nájde model skryté parametre?": for some hidden values (e.g. α_n = 1.5, χ = 2.25, seed 9) the estimate misses (α_n = 2.5, χ = 1.5), because J is not monotone in α_n. At the default values 39 of the 60 seeds recover α_n = 1.25 and 5 recover χ = 2.25 (on the slide since 2026-11-29).
- `predmety/projekt-datovej-analyzy-2/investovanie`: prices come from Yahoo Finance's unofficial chart API; fine for teaching, but the HTML embeds the AAPL series, so it should not be redistributed as a data product.
- `predmety/projekt-datovej-analyzy-2/investovanie`, slide "Projekt: návrh zadania" (2026-11-28): a proposal made at the owner's request of that day; an invented portfolio assignment had been removed on 2026-11-26, so the owner decides whether it stays.
- `predmety/projekt-datovej-analyzy-2/investovanie`: since 2026-11-28 agent populations, MSM and the MAD/CVaR LPs are in the optional appendix, unlike the owner's time plan of 2026-11-26.
- `predmety/projekt-datovej-analyzy-2/investovanie`, widget "Porovnanie: učenie na minulosti, test na budúcnosti": on Apple from 2016 the quadratic trend has the lowest test error (19.6 against 33.7 for the line); on synthetic data (seed 11) it has the highest (27.4 against 15.3). The warning on the least-squares slide says "často horšie predpovedá".
- `predmety/projekt-datovej-analyzy-2/investovanie`: the drawers do not run top to bottom in slide order: "Postav si portfólio" and "Backtest" use `max_sharpe`, `cvar_portfolio`, `mad_portfolio` from appendix slides, and the two-stock drawer overwrites `mu`; the comments name the slides.
- `predmety/projekt-datovej-analyzy-2/investovanie`: the 18 stocks are all US firms, so regional diversification is stated but not shown; timing rules hold cash without interest when out of the market (a rule assumption, not an allocation).
- `predmety/projekt-datovej-analyzy-2/investovanie`: `check-text.ps1` reads `.tex`/`.txt` with an English phrase list and does not apply to this Slovak `.qmd`.
