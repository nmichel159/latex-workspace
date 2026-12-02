  widgets["w-bands"] = () => mount("w-bands", {
    ...srcInput(),
    rok: range([2007, 2026], 1, 2020, "Rok (skutočné)"),
    stred: wide(Inputs.select(["kĺzavý priemer ± k·σ", "kĺzavý medián ± k·MAD"], {label: "Pásmo"}), "auto"),
    win: range([5, 60], 1, 20, "Okno w"),
    k: range([0.5, 3], 0.25, 2, "Násobok k"),
    seed: range([1, 60], 1, 5, "Seed (syntetické)")
  }, ({src, rok, stred, win: w, k, seed}) => {
    const real = DATA && src === REAL;
    const all = real ? DATA.px.c : priceSeries(seed, 300, 0.0003, 0.018).map(d => d.p);
    const idx = real ? realBars(rok, rok).map(b => b.i) : d3.range(all.length);
    const med = stred.startsWith("kĺzavý medián");
    const out = [];
    for (const i of idx) {
      const x = win(all, i, w);
      if (!x) continue;
      const m = med ? d3.median(x) : d3.mean(x), s = med ? madScale(x) : d3.deviation(x);
      out.push({x: real ? new Date(DATA.px.d[i]) : i, p: all[i], m, lo: m - k * s, hi: m + k * s});
    }
    const outside = out.filter(d => d.p > d.hi || d.p < d.lo);
    return [
      plot({
        width: 1150, height: 300, grid: true, x: {label: real ? "Dátum" : "Deň"}, y: {label: real ? "Cena (USD, upravená)" : "Cena (modelová)"},
        marks: [
          Plot.areaY(out, {x: "x", y1: "lo", y2: "hi", fill: blue, fillOpacity: 0.12}),
          Plot.line(out, {x: "x", y: "m", stroke: blue, strokeWidth: 2}),
          Plot.line(out, {x: "x", y: "p", stroke: "#333", strokeWidth: 1.2}),
          Plot.dot(outside, {x: "x", y: "p", fill: red, r: 3})
        ]
      }),
      html`<div>${stat("Dní mimo pásma:", `${outside.length} z ${out.length}`)}<span class="stat">medián a MAD sú odolné voči jednotlivým skokom</span></div>`
    ];
  }, ({src}) => DATA && src === REAL ? [true, `Skutočné dáta: ${REAL}, Yahoo Finance`] : [false, "Modelové dáta: syntetická cena"]);

  widgets["w-bond"] = () => mount("w-bond", {C: range([0, 10], 0.5, 4, "Kupón (%)"), T: range([1, 30], 1, 10, "Splatnosť (roky)"), y: range([0, 10], 0.1, 5, "Výnos y (%)")}, ({C, T, y}) => {
    const price = (n, z) => { let s = 0, q = 0; for (let t = 1; t <= n; t++) { const v = (C + (t === n ? 100 : 0)) / Math.pow(1 + z / 100, t); s += v; q += t * v; } return [s, q / s]; };
    const L = [...new Set([1, T, 30])], col = {1: green, 30: "#6b4fb3", [T]: red}, [P, D] = price(T, y), up = price(T, y + 1)[0] / P - 1;
    return [plot({width: 1150, height: 235, grid: true, x: {label: "Výnos do splatnosti y (%)"}, y: {label: "Cena (istina 100)"}, color: {legend: true, domain: L.map(n => `${n} r.`), range: L.map(n => col[n])}, marks: [Plot.line(L.flatMap(n => d3.range(0, 10.01, 0.2).map(z => ({z, p: price(n, z)[0], n: `${n} r.`}))), {x: "z", y: "p", stroke: "n", strokeWidth: 2.2}), Plot.ruleY([100], {stroke: "#999", strokeDasharray: "4,3"}), Plot.dot([{z: y, p: P}], {x: "z", y: "p", fill: red, r: 6})]}),
      html`<div>${stat("Cena:", P.toFixed(2))}${stat("Durácia:", D.toFixed(2) + " r.")}${stat("Pri y + 1 p. b. presne:", (100 * up).toFixed(2) + " %")}${stat("odhad z durácie:", (-D / (1 + y / 100)).toFixed(2) + " %")}</div>`];
  });

  widgets["w-cap"] = () => mount("w-cap", {
    a1: range([0, 100], 5, 25, "Anjel: nové akcie (%)"),
    a2: range([0, 150], 5, 50, "Fond (VC): nové akcie (%)"),
    a3: range([0, 100], 5, 20, "IPO: nové akcie (%)"),
    g: range([0.5, 8], 0.5, 4, "Cena akcie v kole ×")
  }, ({a1, a2, a3, g}) => {
    const T = capTable([a1, a2, a3], g);
    const rows = T.flatMap(s => Object.entries(s.shares).map(([h, n]) => ({stage: s.stage, h, p: 100 * n / s.total})));
    const eur = v => sk.format(",.0f")(v) + " €", pct = v => sk.format(".0f")(v) + " %";
    const last = T.at(-1);
    return [
      plot({
        width: 1100, height: 190, marginLeft: 100, x: {label: "Podiel na firme (%)", domain: [0, 100]},
        y: {label: "Kolo", domain: T.map(s => s.stage)},
        color: {legend: true, domain: CAP_HOLDERS, range: [blue, "#e09a00", "#6a4fb3", red]},
        marks: [
          Plot.barX(rows, Plot.stackX({y: "stage", x: "p", fill: "h", order: CAP_HOLDERS})),
          Plot.text(rows, Plot.stackX({y: "stage", x: "p", z: "h", order: CAP_HOLDERS, text: d => d.p >= 7 ? pct(d.p) : "", fill: "white", fontSize: 14}))
        ]
      }),
      html`<div>${stat("Podiel zakladateľov:", `100 % → ${pct(100 * last.shares.Zakladatelia / last.total)}`)}${stat("Hodnota ich akcií:", `${eur(T[0].foundersValue)} → ${eur(last.foundersValue)}`)}${stat("Hodnota firmy pri IPO:", eur(last.firmValue))}</div>`
    ];
  });

  widgets["w-cmd"] = () => mount("w-cmd", {
    view: Inputs.radio(["Rast 100 $", "Prepad od maxima"], {label: "Zobraziť", value: "Rast 100 $"})
  }, ({view}) => {
    if (!window.CMD || !window.SP500) return html`<span class="stat">dáta nie sú v tomto súbore</span>`;
    const start = window.CMD.BTC.d[0], S = window.SP500, i0 = S.d.findIndex(x => x >= start);
    const sets = [["Bitcoin", window.CMD.BTC.d, window.CMD.BTC.c, 365, "#e09a00"], ["Zlato", window.CMD.GOLD.d.filter(x => x >= start), window.CMD.GOLD.c.slice(window.CMD.GOLD.d.findIndex(x => x >= start)), 252, "#9a7b00"], ["S&P 500", S.d.slice(i0), S.c.SPY.slice(i0), 252, blue]];
    const st = sets.map(([k, d, c, per, col]) => {
      let top = 0, dd = 0; const rows = c.map((v, i) => { top = Math.max(top, v); dd = Math.min(dd, v / top - 1); return {x: new Date(d[i]), g: 100 * v / c[0], dd: 100 * (v / top - 1), k}; });
      const r = d3.range(1, c.length).map(i => Math.log(c[i] / c[i - 1])), yrs = (new Date(d.at(-1)) - new Date(d[0])) / 3.156e10;
      return {k, col, rows, pa: Math.pow(c.at(-1) / c[0], 1 / yrs) - 1, vol: d3.deviation(r) * Math.sqrt(per), dd};
    });
    const pct = v => sk.format(".0f")(100 * v) + " %", g = view === "Rast 100 $";
    return [
      plot({width: 1100, height: 245, grid: true, x: {label: null, type: "utc"}, y: g ? {label: "Hodnota 100 $ (log)", type: "log"} : {label: "Prepad od maxima (%)"},
        color: {legend: true, domain: st.map(q => q.k), range: st.map(q => q.col)},
        marks: [Plot.line(st.flatMap(q => q.rows), {x: "x", y: g ? "g" : "dd", stroke: "k", strokeWidth: 1.8}), ...(g ? [] : [Plot.ruleY([0])])]}),
      kpis(st.map(q => ({l: q.k, v: `${pct(q.pa)} ročne`, s: `volatilita ${pct(q.vol)} · najhorší prepad ${pct(q.dd)}`, c: q.col}))),
      takeaway("Bitcoin ani zlato neplatia zisk ani úrok: ", html`<b>ich cenu drží len to, koľko ľudí ich chce mať</b>`, ", preto pri zmene nálady padajú o desiatky percent.")
    ];
  });

  widgets["w-cnn-day"] = () => mount("w-cnn-day", {
    filt: wide(Inputs.select(["všetky dni", "pravidlo: doji", "pravidlo: kladivo", "pravidlo: býčie pohltenie", "pravidlo: medvedie pohltenie", "sieť vidí vzor"], {label: "Zobraziť"}), "auto"),
    pos: range([0, 100], 1, 50, "Poloha (%)")
  }, ({filt, pos}) => {
    if (!CNN) return html`<span class="stat">výsledky siete nie sú v tomto súbore</span>`;
    const D = CNN.den, V = CNN.vzory;
    let list = d3.range(D.i.length);
    if (filt.startsWith("pravidlo:")) { const k = V.indexOf(filt.slice(10)); list = list.filter(j => D.pravidlo[j] === k); }
    if (filt === "sieť vidí vzor") list = list.filter(j => d3.maxIndex(D.pv[j]) > 0);
    if (!list.length) return html`<span class="stat">žiadny deň</span>`;
    const j = list[Math.min(list.length - 1, Math.round(pos / 100 * (list.length - 1)))], t = D.i[j];
    const px = DATA.px, rows = d3.range(t - 19, Math.min(t + 6, px.d.length)).map((i, k) =>
      ({k, o: px.o[i], h: px.h[i], l: px.l[i], c: px.c[i], fut: i > t}));
    const top = d3.sort(V.map((v, q) => ({v, p: D.pv[j][q]})), d => -d.p).slice(0, 2);
    return [
      html`<div class="row">${candles(rows, {width: 760, height: 300, xlabel: "posledných 20 dní (bez šedej zóny) + 5 dní po rozhodnutí",
        marks: [Plot.rect([{a: 19.5, b: rows.length - 0.5}], {x1: "a", x2: "b", fill: "#e9edf2"})]})}
      <div class="sidecard">
        <div class="kv"><span>Deň</span><b>${px.d[t]}</b></div>
        <div class="kv"><span>Pravidlo</span><b>${V[D.pravidlo[j]]}</b></div>
        ${top.map(d => html`<div class="kv"><span>Sieť: ${d.v}</span><b>${(100 * d.p).toFixed(0)} %</b></div>`)}
        <div class="kv"><span>Sieť: P(rast o 5 dní)</span><b>${(100 * D.pr[j]).toFixed(0)} %</b></div>
        <div class="kv"><span>Skutočnosť</span><b>${D.buduci[j] < 0 ? "–" : D.buduci[j] ? "rast" : "pokles"}</b></div>
        <div class="kv"><span>Dní v zozname</span><b>${list.length}</b></div>
      </div></div>`
    ];
  });

  widgets["w-fxc"] = () => mount("w-fxc", {
    mu: range([-5, 20], 1, 8, "Oč. výnos μ (%)"), a: range([2, 20], 1, 8, "σ meny (%)"), b: range([20, 120], 5, 70, "σ krypto (%)"), seed: range([1, 200], 1, 3, "Seed")
  }, ({mu, a, b, seed}) => {
    const K = [["Mena", a, blue], ["Kryptomena", b, "#e09c00"]], P = K.map(([k, s], q) => ({k, s, v: gbm(1000 * q + seed, 1260, mu / 100, s / 100)})), names = K.map(x => x[0]), col = K.map(x => x[2]);
    const line = pickPlot("w-fxc", names, col, on => ({width: 760, height: 250, grid: true, x: {label: "Roky"}, y: {label: "Hodnota 100 vložených (log)", type: "log"}, color: {domain: names, range: col, legend: true},
      marks: [Plot.line(P.filter(p => on(p.k)).flatMap(p => p.v.filter((_, i) => i % 5 === 0).map((y, i) => ({x: i / 50.4, y, k: p.k}))), {x: "x", y: "y", stroke: "k", strokeWidth: 1.8})]}));
    const g = s => 100 * (mu / 100 - s * s / 20000), xs = d3.range(0, 121, 2);
    const cur = plot({width: 380, height: 250, grid: true, x: {label: "Volatilita σ (%)"}, y: {label: "Rast mediánu μ − σ²/2 (% p. a.)"}, marks: [Plot.ruleY([0]), Plot.line(xs.map(s => ({s, g: g(s)})), {x: "s", y: "g", stroke: "#555"}), Plot.dot(K, {x: q => q[1], y: q => g(q[1]), fill: q => q[2], r: 7})]});
    return html`<div class="row">${line}${cur}</div><div>${P.map(p => stat(`${p.k}: koniec`, `${p.v.at(-1).toFixed(0)}, max. prepad ${(100 * worst(p.v)).toFixed(0)} %`))}</div>`;
  });

  widgets["w-msm"] = () => mount("w-msm", {
    an: range([0.5, 2.5], 0.25, 1.25, "Skutočná stádovitosť"),
    chi: range([1.5, 3], 0.25, 2.25, "Skutočná sila trendu"),
    seed: range([1, 60], 1, 9, "Seed dát")
  }, ({an, chi, seed}) => {
    const {W, cells: grid} = getMsm();
    const mData = abmMoments(abmRun(2500, an, chi, 12, 1000 + seed).p);
    const cells = grid.map(g => ({an: g.an, chi: g.chi, J: d3.sum(d3.range(4), k => W[k] * (g.m[k] - mData[k]) ** 2)}));
    const best = cells.reduce((a, b) => b.J < a.J ? b : a);
    return [
      plot({
        width: 900, height: 210, padding: 0.04, style: {fontSize: "13px"},
        marginLeft: 80,
        x: {label: "Sila trendu χ", type: "band", tickFormat: sk.format(".2f")},
        y: {label: "Stádovitosť α_n", type: "band", tickFormat: sk.format(".2f"), reverse: true},
        color: {type: "log", scheme: "Blues", reverse: true, legend: true, ticks: 4, label: "J(θ), nižšie = lepšie",
                tickFormat: d => [1, 2, 3, 5, 7].includes(+(d / 10 ** Math.floor(Math.log10(d) + 1e-9)).toPrecision(3)) ? sk.format("~g")(d) : ""},
        marks: [
          Plot.cell(cells, {x: "chi", y: "an", fill: "J"}),
          Plot.cell([best], {x: "chi", y: "an", stroke: red, strokeWidth: 4, fill: "none"}),
          Plot.cell([{an, chi}], {x: "chi", y: "an", stroke: "#111", strokeWidth: 2, strokeDasharray: "4,3", fill: "none"})
        ]
      }),
      html`<div>${stat("Odhad:", `α_n = ${best.an.toFixed(2)}, χ = ${best.chi.toFixed(2)}`)}${stat("Skutočnosť (čiarkovane):", `α_n = ${an.toFixed(2)}, χ = ${chi.toFixed(2)}`)}</div>`
    ];
  });

  widgets["w-opt"] = () => mount("w-opt", {
    type: Inputs.select(["kúpená call", "kúpená put", "predaná call", "predaná put"], {label: "Pozícia"}),
    K: range([50, 150], 1, 100, "Strike K"),
    prem: range([0, 20], 0.5, 5, "Prémia")
  }, ({type, K, prem}) => {
    const data = d3.range(0, 201, 1).map(S => {
      const call = Math.max(S - K, 0), put = Math.max(K - S, 0);
      const v = type === "kúpená call" ? call - prem : type === "kúpená put" ? put - prem
              : type === "predaná call" ? prem - call : prem - put;
      return {S, v};
    });
    return plot({
      width: 1100, height: 360, grid: true,
      x: {label: "Cena podkladu pri splatnosti S"}, y: {label: "Zisk / strata"},
      marks: [
        Plot.ruleY([0]),
        Plot.ruleX([K], {stroke: "#999", strokeDasharray: "4,4"}),
        Plot.areaY(data, {x: "S", y: d => Math.max(d.v, 0), fill: blue, fillOpacity: 0.15}),
        Plot.areaY(data, {x: "S", y: d => Math.min(d.v, 0), fill: red, fillOpacity: 0.15}),
        Plot.line(data, {x: "S", y: "v", stroke: blue, strokeWidth: 3})
      ]
    });
  });

  widgets["w-resample"] = () => mount("w-resample", {
    per: Inputs.select(PFW ? Object.keys(PFW) : [], {label: "Obdobie", value: "2020–2026"})
  }, ({per}) => {
    if (!PFW) return html`<span class="stat">dáta nie sú v tomto súbore</span>`;
    const W = PFW[per], names = W.names, S = W.samples;
    const mean = names.map((_, i) => d3.mean(S, x => x[i]));
    const ordIdx = d3.sort(d3.range(names.length), i => -mean[i]), at = new Map(ordIdx.map((i, k) => [i, k]));
    const r = mulberry32(3);
    const dots = S.flatMap(x => x.map((v, i) => ({k: at.get(i) + (r() - 0.5) * 0.5, v})));
    const orig = names.map((n, i) => ({k: at.get(i), v: W.w["Max Sharpe"][i]})), avg = names.map((n, i) => ({k: at.get(i), v: mean[i]}));
    const nBig = d3.mean(S, x => x.filter(v => v > 0.05).length);
    return [
      plot({
        width: 1150, height: 225, grid: true, y: {label: "Váha (podiel)", domain: [0, 1]},
        x: {label: "Akcia", domain: [-0.6, names.length - 0.4], ticks: d3.range(names.length), tickFormat: k => names[ordIdx[k]]},
        color: {legend: true, domain: ["60 prevzorkovaní", "max Sharpe z pôvodných dát", "priemer prevzorkovaní"], range: ["#9aa5b4", red, "#111"]},
        marks: [Plot.dot(dots, {x: "k", y: "v", r: 2, fill: () => "60 prevzorkovaní", fillOpacity: 0.5}),
                Plot.ruleY(avg, {x1: d => d.k - 0.3, x2: d => d.k + 0.3, y: "v", stroke: () => "priemer prevzorkovaní", strokeWidth: 3}),
                Plot.dot(orig, {x: "k", y: "v", fill: () => "max Sharpe z pôvodných dát", r: 5})]
      }),
      html`<div>${stat("Akcií s váhou nad 5 % v jednom prevzorkovaní:", sk.format(".1f")(nBig))}${stat("v priemere prevzorkovaní:", mean.filter(v => v > 0.05).length)}<span class="stat">priemer = prevzorkované (robustnejšie) portfólio</span></div>`
    ];
  });

  widgets["w-roe"] = () => mount("w-roe", {g: range([20, 250], 5, 120, "EBIT dobrý rok"), b: range([-50, 120], 5, 20, "EBIT zlý rok"), i: range([1, 12], 0.5, 5, "Úrok i (%)"), d: range([0, 90], 1, 40, "Podiel dlhu (%)")}, ({g, b, i, d}) => {
    const roe = (e, q) => { const D = 10 * q, x = e - i / 100 * D; return 100 * (x > 0 ? 0.8 * x : x) / (1000 - D); }, K = [["dobrý rok", g, green], ["zlý rok", b, red]];
    return [plot({width: 1150, height: 270, grid: true, x: {label: "Podiel dlhu na financovaní (%)"}, y: {label: "ROE (%)"}, color: {legend: true, domain: K.map(q => q[0]), range: K.map(q => q[2])}, marks: [Plot.ruleY([0]), Plot.ruleX([d], {strokeDasharray: "4,3"}), Plot.line(K.flatMap(([k, e]) => d3.range(0, 91).map(q => ({q, y: roe(e, q), k}))), {x: "q", y: "y", stroke: "k", strokeWidth: 2.2, clip: true}), Plot.dot(K, {x: () => d, y: q => roe(q[1], d), fill: q => q[2], r: 6})]}),
      html`<div>${K.map(([k, e]) => stat(`ROE ${k}:`, roe(e, d).toFixed(1) + " %"))}${stat("D/E:", (d / (100 - d)).toFixed(2))}${K.map(([k, e]) => stat(`Krytie ${k}:`, d ? (e / (i / 100 * 10 * d)).toFixed(2) + "×" : "–"))}</div>`];
  });

  widgets["w-ter"] = () => mount("w-ter", {r: range([0, 12], 0.5, 7, "Výnos (% p. a.)"), a: range([0, 1], 0.01, 0.07, "TER A (%)"), b: range([0, 3], 0.05, 1.5, "TER B (%)"), T: range([5, 40], 1, 30, "Roky")}, ({r, a, b, T}) => {
    const f = (c, t) => 100 * Math.pow((1 + r / 100) * (1 - c / 100), t), K = [["bez nákladu", 0, "#9aa5b3"], [`TER ${a} %`, a, blue], [`TER ${b} %`, b, red]];
    return [plot({width: 1150, height: 150, grid: true, x: {label: "Roky"}, y: {label: "Hodnota 100"}, color: {legend: true, domain: K.map(k => k[0]), range: K.map(k => k[2])}, marks: [Plot.line(K.flatMap(([k, c]) => d3.range(0, T + 1).map(t => ({t, y: f(c, t), k}))), {x: "t", y: "y", stroke: "k", strokeWidth: 2})]}),
      html`<div>${K.slice(1).map(([k, c]) => stat(`${k}:`, `${f(c, T).toFixed(0)} (−${(100 - 100 * f(c, T) / f(0, T)).toFixed(0)} %)`))}</div>`];
  });

    "Príbeh firmy: prví": ["Investor vloží peniaze do firmy a dostane novo vytvorené akcie. Zakladateľ svoje akcie nepredáva.", "podiel investora = I / (V + I)", ["Dohodne sa hodnota firmy pred vkladom (pre-money V).", "Cena akcie = V / počet doterajších akcií.", "Nové akcie = vklad / cena. Hodnota po vklade (post-money) = V + I."], "V = 4 mil. €, 1 mil. akcií → cena 4 €. Vklad 1 mil. € → 250 000 nových akcií, podiel 250 / 1 250 = 20 %."],

    "Príbeh firmy: riedenie": ["Pri každom kole pribudnú akcie, takže percento starých majiteľov klesne. Hodnota ich podielu však môže rásť.", "pₖ = pₖ₋₁ · N / (N + m)", ["V každom kole vznikne m nových akcií.", "Podiel zakladateľov sa vynásobí N / (N + m).", "Hodnota podielu = počet akcií · cena v kole."], "Dve kolá, v každom 20 % nových akcií → 1 / 1,2² = 69,4 %.\nCena v každom kole dvojnásobná → hodnota akcií zakladateľov je 4-násobná."],

    "Príbeh firmy: IPO": ["IPO je prvý verejný predaj akcií. Peniaze za nové akcie dostane firma, za existujúce ich majitelia.", "firma: cena · nové akcie,   majitelia: cena · predané existujúce akcie", ["Firma a banka napíšu prospekt pre regulátora.", "Banka zbiera záujem investorov a podľa neho určí cenu.", "Akcie sa pridelia a začne obchodovanie na burze."], "Cena 20 €, 3 mil. nových a 2 mil. existujúcich akcií → firma 60 mil. €, predávajúci 40 mil. € (pred poplatkami banky)."],

    "Príbeh firmy: burza": ["Burza páruje pokyny. Trhový pokyn berie ponuky od najlacnejšej, kým nie je vybavený.", "spread = ask − bid", ["Ask = najnižšia cena, za ktorú niekto predáva. Bid = najvyššia, za ktorú niekto kupuje.", "Veľký trhový nákup zoberie viac cenových hladín, priemerná cena je horšia.", "Limitný pokyn má strop ceny, zvyšok čaká v knihe."], "Predaj: 300 ks za 100,02, 500 ks za 100,05, 400 ks za 100,10.\nTrhový nákup 900 ks: (300 · 100,02 + 500 · 100,05 + 100 · 100,10) / 900 = 100,046 €."],

    "Akciový index a ETF": ["Index je pravidlo, ETF fond, ktorý ho napodobňuje. Náklad TER sa strháva každý rok, preto sa jeho vplyv násobí.", "V = V₀ · ((1 + r)(1 − TER))ᵀ", ["Fyzická replikácia: fond drží akcie indexu. Syntetická: výnos dodá protistrana cez swap.", "Distribučný fond dividendy vypláca, akumulačný (Acc) ich reinvestuje.", "TER sa neplatí zvlášť, je už v cene fondu."], "10 000 €, 7 % ročne, 30 rokov: bez nákladu 76 123 €, TER 0,07 % 74 540 €, TER 1,5 % 48 373 €."],

    "S&P 500, STOXX": ["Tri rôzne pravidlá výberu a váženia akcií.", "wᵢ = voľne obchodovateľná hodnota firmy / súčet", ["Voľne obchodovateľná hodnota: cena · akcie, ktoré nie sú trvalo v rukách štátu či zakladateľov.", "Strop váhy: prebytok sa rozdelí medzi ostatné firmy.", "Dividendový index vyberá firmy podľa dividend, nie podľa veľkosti."], "Firma za 100 mld., 30 % drží štát → do indexu sa počíta 70 mld.\nFirmy 70, 20 a 10 mld. → váhy 70 %, 20 %, 10 %."],

    "Dlhopisy a": ["Dlhopis je pôžička: pravidelné kupóny a na konci istina. Keď úrokové sadzby stúpnu, jeho cena klesne.", "P = Σ C / (1 + y)ᵗ + N / (1 + y)ᵀ", ["Každá platba sa diskontuje výnosom do splatnosti y.", "Durácia D: o koľko % klesne cena, keď y stúpne o 1 p. b. Rastie so splatnosťou.", "Krátke dlhopisy (do 1 roka, IB01) majú duráciu pod 1, preto sa ich cena takmer nehýbe.", "Výnosová krivka: výnosy štátnych dlhopisov podľa splatnosti. Inverzia: krátke nesú viac než dlhé."], "Istina 100, kupón 4 %, 10 rokov: y = 4 % → 100; y = 5 % → 92,28; y = 3 % → 108,53.\nTen istý dlhopis na 1 rok: y = 5 % → 104 / 1,05 = 99,05."],

    "Meny a kryptomeny": ["Mena nesie úrok svojej krajiny a pohyb kurzu. Kryptomena nenesie nič, výnos je len zmena ceny.", "r = (1 + i) · S₁/S₀ − 1", ["S je cena cudzej meny v eurách.", "Nezaistený výnos závisí od kurzu; zaistenie forwardom ho nahradí rozdielom úrokov.", "Vyššia volatilita pri rovnakom μ znižuje medián: rast mediánu je μ − σ²/2."], "Úrok 5 %, mena oslabí o 5 % → 1,05 · 0,95 − 1 = −0,25 %.\nμ = 10 %: σ = 10 % → medián rastie o 9,5 % ročne, σ = 70 % → −14,5 %."],

    "Dlh a návratnosť": ["Dlh zvyšuje ROE, keď majetok zarába viac než úrok, a znižuje ho, keď menej.", "ROE = (EBIT − i·D)(1 − τ) / (A − D)", ["EBIT: zisk pred úrokmi a daňou.", "Zaplatí sa úrok i·D, zvyšok sa zdaní a vydelí vlastným kapitálom A − D.", "Pri strate sa daň neplatí.", "Úrokové krytie pod 1: zisk nestačí na úroky."], "A = 1 000, D = 400, i = 5 %, τ = 20 %: EBIT 120 → 80 / 600 = 13,3 % (bez dlhu 9,6 %).\nEBIT 20 → 0 % (bez dlhu 1,6 %), krytie 1."],

    "Oceňovanie: tri": ["Hodnota akcie sa odhaduje z porovnania s podobnými firmami, alebo z budúcich peňazí.", "hodnota = budúce peniaze / (1 + sadzba)ᵗ", ["Násobky: rýchle, ale preberajú aj chybu trhu.", "DCF: z voľného cash flow, citlivé na WACC a g.", "Gordon: len pre firmy so stabilnou dividendou."], "EPS 2 €, medián P/E skupiny 16 → 32 €.\nDividenda 1 € o rok, r = 8 %, g = 2 % → 1 / 0,06 = 16,67 €."],

    "Oceňovanie: tri": [
      ["Otázka", "Každý prístup odpovedá na inú otázku.", "relatívna hodnota  ×  vnútorná hodnota", ["Násobky: cena oproti iným firmám.", "DCF a dividendy: cena oproti budúcim peniazom."], "Celé odvetvie predražené o 30 % → násobky dajú o 30 % viac, DCF nie."],
      ["Dáta", "Čo treba zohnať.", "násobky < dividendový model < DCF (počet predpokladov)", ["Násobky: výkazy firmy a 5 až 10 porovnateľných firiem.", "DCF: predpoveď tržieb, marží, investícií a WACC."], "WACC: 70 % vlastný kapitál po 9 %, 30 % dlh po 5 % s daňou 20 % → 0,7·9 + 0,3·5·0,8 = 7,5 %."],
      ["Princíp", "Ako sa z dát stane cena.", "P = násobok · ukazovateľ   alebo   Σ tok / (1 + r)ᵗ", ["Medián skupiny je odolný voči jednej výnimočnej firme.", "Terminálna hodnota tvorí v DCF zvyčajne väčšinu."], "P/E skupiny 14, 16, 17, 19, 25 → medián 17 (priemer 18,2); EPS 2 € → 34 €."]],

// ---- helpers left without callers ----
  const getMsm = () => msmData || (msmData = cache.msm || msmGrid());

  const madScale = v => { const m = d3.median(v); return 1.4826 * d3.median(v, x => Math.abs(x - m)); };

  const pvSum = (f, r, n) => d3.sum(d3.range(1, n + 1), t => f(t) / (1 + r) ** t);

// ---- helpers left without callers ----
  function msmGrid() {
    const ms = d3.range(10, 22).map(s => abmMoments(abmRun(2500, 1.3, 2.35, 12, s).p));
    const W = d3.range(4).map(k => 1 / d3.variance(ms, m => m[k]));
    const cells = [];
    for (const a of d3.range(0.5, 2.51, 0.25)) for (const c of d3.range(1.5, 3.01, 0.25)) {
      const sims = [1, 2, 3].map(s => abmMoments(abmRun(2500, a, c, 12, s).p));
      cells.push({an: a, chi: c, m: d3.range(4).map(k => d3.mean(sims, x => x[k]))});
    }
    return {W, cells};
  }

  function abmRun(n, aN, chi, aP, seed) {
    const phi = 0.18, sF = 0.79, sC = 1.91, a0 = -0.15, beta = 2, mu = 0.01;
    const r = mulberry32(seed), p = new Float64Array(n + 1), nf = new Float64Array(n + 1).fill(0.5);
    for (let t = 1; t < n; t++) {
      const a = a0 + aN * (2 * nf[t] - 1) + aP * p[t] * p[t];
      nf[t + 1] = 1 / (1 + Math.exp(-beta * a));
      const dF = phi * (0 - p[t]) + sF * randn(r);
      const dC = chi * (p[t] - p[t - 1]) + sC * randn(r);
      p[t + 1] = p[t] + mu * (nf[t + 1] * dF + (1 - nf[t + 1]) * dC);
    }
    return {p, nf};
  }

  function abmMoments(p) {
    const r = Array.from({length: p.length - 1}, (_, i) => p[i + 1] - p[i]);
    const ab = r.map(Math.abs);
    return [d3.deviation(r), exKurt(r), corrLag(r, 1), d3.mean(d3.range(1, 11), k => corrLag(ab, k))];
  }

  function candles(rows, o = {}) {
    const col = d => d.c >= d.o ? green : red;
    return plot({
      width: o.width || 700, height: o.height || 300, grid: true, marginLeft: 50,
      x: {label: o.xlabel || null, ticks: o.ticks || 6, tickFormat: o.tickFormat}, y: {label: o.ylabel || "Cena (USD)", type: "log"},
      marks: [
        ...(o.marks || []),
        Plot.ruleX(rows, {x: "k", y1: "l", y2: "h", stroke: col}),
        Plot.ruleX(rows, {x: "k", y1: "o", y2: "c", stroke: col, strokeWidth: o.body || 9})
      ]
    });
  }

  const gbm = (seed, n, mu, s) => { const r = mulberry32(seed), v = [100]; for (let i = 1; i <= n; i++) v.push(v[i - 1] * Math.exp((mu - s * s / 2) / 252 + s / Math.sqrt(252) * randn(r))); return v; };

  function capTable(newPct, growth, founders = 1e6, price0 = 0.10) {
    const stages = ["Založenie", "Anjel", "Fond (VC)", "IPO"], hold = {Zakladatelia: founders}, out = [];
    stages.forEach((st, k) => {
      if (k > 0) hold[CAP_HOLDERS[k]] = d3.sum(Object.values(hold)) * newPct[k - 1] / 100;
      const tot = d3.sum(Object.values(hold)), price = price0 * growth ** k;
      out.push({stage: st, shares: {...hold}, total: tot, price, foundersValue: founders * price, firmValue: tot * price});
    });
    return out;
  }

  const CAP_HOLDERS = ["Zakladatelia", "Anjel", "Fond (VC)", "IPO investori"];
