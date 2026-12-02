// Look of the deck: an accent colour per part, a data motif behind each part slide, a part map in the footer,
// lines that draw themselves and numbers that count up when a slide (or a fragment) appears.
(() => {
  const ACC = ["#005596", "#00897b", "#6a4fb3", "#2e8b3e", "#e4572e", "#c77700", "#c4003b", "#a0307e", "#3f51b5"];
  const NS = "http://www.w3.org/2000/svg";

  // ---------- part of every slide ----------
  const slides = () => Reveal.getSlides();
  const isPart = s => s.classList.contains("dark") && !s.classList.contains("closing") && !!s.querySelector(".secnum");
  const partOf = new Map(), names = [];
  const assign = () => {
    let p = -1;
    for (const s of slides()) {
      if (isPart(s)) { p++; names.push(s.querySelector("h1")?.textContent.trim() || ""); }
      partOf.set(s, p);
      if (p >= 0) { s.style.setProperty("--acc", ACC[p % ACC.length]); s.dataset.part = p; }
    }
  };

  // ---------- motifs: a faint picture from the data of each part ----------
  const rng = seed => () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const W = 800, H = 560;
  const line = pts => "M" + pts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join("L");
  const series = (vals, x0 = 0, x1 = W, y0 = H - 20, y1 = 40, log = true) => {
    const v = vals.map(x => log ? Math.log(x) : x), lo = Math.min(...v), hi = Math.max(...v);
    return v.map((y, i) => [x0 + (x1 - x0) * i / (v.length - 1), y0 + (y1 - y0) * (y - lo) / (hi - lo || 1)]);
  };
  const thin = (a, k) => a.filter((_, i) => i % k === 0 || i === a.length - 1);
  const MOTIF = [
    () => {                                                     // firm and share: ownership rings
      const out = [], cx = 520, cy = 300, sl = [[0.45, 0.12, 0.25, 0.18], [0.55, 0.15, 0.3], [0.8, 0.2], [1]];
      sl.forEach((parts, k) => { const r = 230 - k * 52; let a = -Math.PI / 2;
        parts.forEach((f, j) => { const gap = parts.length > 1 ? 0.16 : 0.001, b = a + 2 * Math.PI * f - gap;
          out.push(`<path d="M${cx + r * Math.cos(a)},${cy + r * Math.sin(a)} A${r},${r} 0 ${f > 0.5 ? 1 : 0} 1 ${cx + r * Math.cos(b)},${cy + r * Math.sin(b)}" stroke-width="${24 - k * 3}" stroke-linecap="round" opacity="${[1, 0.45, 0.75, 0.3][j]}"/>`); a = b + gap; }); });
      return out.join("");
    },
    () => {                                                     // price: demand and supply cross
      const d = [], s = [];
      for (let q = 0; q <= 1; q += 0.02) { d.push([140 + 600 * q, 60 + 430 * (q ** 0.7)]); s.push([140 + 600 * q, 500 - 420 * (q ** 1.3)]); }
      const grid = [0, 1, 2, 3, 4, 5].map(i => `<path d="M140,${80 + i * 84}H760" stroke-width="1" opacity="0.35"/>`).join("");
      let k = 0; d.forEach((p, i) => { if (Math.abs(p[1] - s[i][1]) < Math.abs(d[k][1] - s[k][1])) k = i; });
      return grid + `<path d="${line(d)}" stroke-width="5"/><path d="${line(s)}" stroke-width="5"/><circle cx="${d[k][0]}" cy="${(d[k][1] + s[k][1]) / 2}" r="14" fill="#fff" stroke="none"/>`;
    },
    () => {                                                     // derivatives: call payoffs and their smooth price
      let o = "";
      [300, 400, 500].forEach((k, i) => { o += `<path d="M60,${480 - i * 10}L${k},${480 - i * 10}L760,${480 - i * 10 - (760 - k) * 0.8}" stroke-width="${4 - i}"/>`; });
      const c = []; for (let x = 60; x <= 760; x += 10) { const z = (x - 400) / 110; c.push([x, 470 - 0.8 * 110 * (z * 0.5 * (1 + Math.tanh(z * 0.9)) + 0.4 * Math.exp(-z * z / 2))]); }
      return o + `<path d="${line(c)}" stroke-width="5"/>`;
    },
    () => {                                                     // how to invest: the S&P 500 since 1998, monthly buys as dots
      const c = window.SP500?.c?.SPY; if (!c) return "";
      const p = series(thin(c, 5)); const dots = thin(p, 12).map(([x, y]) => `<circle cx="${x}" cy="${y}" r="3.5" fill="#fff" stroke="none"/>`).join("");
      return `<path d="${line(p)}" stroke-width="4"/>` + dots;
    },
    () => {                                                     // quiz pause: question marks of different sizes
      const g = rng(3), o = [];
      for (let i = 0; i < 14; i++) o.push(`<text x="${80 + 640 * g()}" y="${120 + 400 * g()}" font-size="${50 + 150 * g()}" font-weight="700" fill="#fff" stroke="none" opacity="${0.35 + 0.65 * g()}" transform="rotate(${-25 + 50 * g()} 400 300)">?</text>`);
      return o.join("");
    },
    () => {                                                     // stock analysis: efficient frontier and stocks
      const g = rng(5), f = [], pts = [];
      for (let t = -1; t <= 1.6; t += 0.04) f.push([200 + 360 * Math.sqrt(0.15 + t * t), 330 - 190 * t]);
      for (let i = 0; i < 18; i++) { const y = 80 + 380 * g(); const xm = 200 + 360 * Math.sqrt(0.15 + ((330 - y) / 190) ** 2); pts.push(`<circle cx="${xm + 20 + 200 * g()}" cy="${y}" r="7" fill="#fff" stroke="none"/>`); }
      return `<path d="${line(f)}" stroke-width="5"/>` + pts.join("");
    },
    () => {                                                     // testing portfolios: sector ETFs as backtest curves
      const C = window.SP500?.c; if (!C) return "";
      const T = ["XLK", "XLF", "XLE", "XLV", "XLP", "XLY", "XLI", "XLB", "XLU"].filter(t => C[t]);
      const all = T.map(t => thin(C[t], 8).map(v => Math.log(v / C[t][0])));
      const lo = Math.min(...all.flat()), hi = Math.max(...all.flat());
      return all.map((v, i) => `<path d="${line(v.map((y, j) => [W * j / (v.length - 1), H - 30 - (H - 80) * (y - lo) / (hi - lo)]))}" stroke-width="${i === 0 ? 4 : 2}" opacity="${i === 0 ? 1 : 0.6}"/>`).join("");
    },
    () => {                                                     // simulations: a Monte Carlo fan
      const g = rng(11), o = [];
      for (let k = 0; k < 36; k++) { let y = 0; const p = [[60, 300]];
        for (let i = 1; i <= 70; i++) { const z = Math.sqrt(-2 * Math.log(g() || 1e-9)) * Math.cos(2 * Math.PI * g()); y += 0.004 + 0.035 * z; p.push([60 + 700 * i / 70, 300 - 330 * y]); }
        o.push(`<path d="${line(p)}" stroke-width="1.6" opacity="0.7"/>`); }
      return o.join("");
    },
    () => {                                                     // rent or mortgage: a house, the debt paid down and the investment growing
      const debt = [], inv = [];
      for (let m = 0; m <= 360; m += 6) { const i = 0.005, n = 360, a = 1 / (1 - (1 + i) ** -n), left = ((1 + i) ** m - (a * ((1 + i) ** m - 1))) ; debt.push([120 + 620 * m / 360, 520 - 300 * Math.max(0, left)]); inv.push([120 + 620 * m / 360, 520 - 300 * (Math.exp(0.06 * m / 12) - 1) / (Math.exp(0.06 * 30) - 1)]); }
      return `<path d="M520,250 L640,150 L760,250 L760,380 L520,380 Z" stroke-width="6"/><path d="M500,262 L640,140 L780,262" stroke-width="6"/><rect x="615" y="300" width="50" height="80" stroke-width="4"/>` +
        `<path d="${line(debt)}" stroke-width="4"/><path d="${line(inv)}" stroke-width="4" stroke-dasharray="10 8"/>`;
    },
  ];
  const motifs = () => {
    for (const s of slides()) {
      const p = partOf.get(s);
      if (!isPart(s) || p < 0) continue;
      const bg = Reveal.getSlideBackground(s); if (!bg || bg.querySelector(".motif")) continue;
      let body = ""; try { body = MOTIF[p % MOTIF.length](); } catch (e) { console.error("motif", e); }
      const svg = document.createElementNS(NS, "svg");
      svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("preserveAspectRatio", "xMaxYMax meet"); svg.setAttribute("class", "motif");
      svg.innerHTML = `<g fill="none" stroke="#fff">${body}</g>`;
      bg.append(svg);
    }
  };

  // ---------- pure math slides: squared paper and a badge in place of the word "Matematika:" ----------
  const PAPER = "url(\"data:image/svg+xml," + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32"><path d="M32 0H0V32" fill="none" stroke="#1b2533" stroke-opacity="0.07" stroke-width="1"/></svg>') + "\")";
  const mathSlides = () => {
    for (const s of slides()) {
      const h = s.querySelector(":scope > h2"), t = h && h.firstChild;
      if (!t || t.nodeType !== 3 || !t.textContent.startsWith("Matematika:")) continue;
      s.classList.add("puremath");
      // the title text stays the same (algos.js looks cards up by it); only the look changes
      t.textContent = t.textContent.replace(/^Matematika:/, "");
      const b = document.createElement("span"); b.className = "mbadge"; b.append("Matematika");
      const c = document.createElement("span"); c.className = "mcolon"; c.textContent = ":"; b.append(c); h.prepend(b);
      const bg = Reveal.getSlideBackground(s);
      if (bg) { bg.style.backgroundColor = "#fbf9f3"; bg.style.backgroundImage = PAPER; }
    }
  };

  // ---------- quiz slides: a badge before the title ----------
  const quizSlides = () => {
    for (const s of slides()) {
      const h = s.querySelector(":scope > h2");
      if (!h || !s.querySelector(".quiz-lead, .facts") || h.querySelector(".qbadge")) continue;
      const b = document.createElement("span"); b.className = "qbadge"; b.setAttribute("aria-label", "Kvíz"); h.prepend(b);
    }
  };

  // ---------- cards with hidden content: one eye button shows or hides what is under the titles of all cards ----------
  const EYE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M1.5 12S5.5 4.5 12 4.5 22.5 12 22.5 12 18.5 19.5 12 19.5 1.5 12 1.5 12Z"/><circle cx="12" cy="12" r="3.2"/><path class="slash" d="M3 3l18 18"/></svg>';
  const peekCards = () => {
    for (const grid of document.querySelectorAll(".reveal .peek")) {
      if (grid.querySelector(":scope > .eye")) continue;
      grid.classList.add("hid");
      const b = document.createElement("button");
      b.type = "button"; b.className = "eye"; b.innerHTML = EYE;
      const set = () => { const h = grid.classList.contains("hid"); b.querySelector("span").textContent = h ? "Odhaliť" : "Skryť"; b.setAttribute("aria-pressed", String(!h)); };
      b.insertAdjacentHTML("beforeend", "<span></span>");
      b.addEventListener("click", e => { e.stopPropagation(); grid.classList.toggle("hid"); set(); });
      set(); grid.prepend(b);
    }
  };

  // ---------- part map in the footer ----------
  let map;
  const buildMap = () => {
    map = document.createElement("div"); map.className = "partmap";
    names.forEach((n, i) => { const d = document.createElement("span"); d.style.setProperty("--acc", ACC[i % ACC.length]); d.title = `${String(i + 1).padStart(2, "0")} ${n}`; map.append(d); });
    document.querySelector(".reveal").append(map);
  };
  const updateMap = s => {
    const p = partOf.get(s) ?? -1;
    map.hidden = p < 0 || s.classList.contains("closing");
    [...map.children].forEach((d, i) => { d.classList.toggle("on", i === p); d.classList.toggle("done", i < p); });
  };

  // ---------- motion: lines draw themselves, numbers count up ----------
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  // every mark of an Observable Plot chart enters in its own way; the browser drops the effect afterwards
  const EASE = "cubic-bezier(.25,.7,.3,1)";
  const shown = el => el.getClientRects().length > 0;
  const reveal = g => g.animate([{clipPath: "inset(-5% 100% -5% -5%)"}, {clipPath: "inset(-5% -5% -5% -5%)"}], {duration: 1200, easing: EASE});
  const fadeIn = (el, delay = 0, dur = 450) => el.animate([{opacity: 0}, {opacity: 1}], {duration: dur, delay, easing: "ease-out", fill: "backwards"});
  const growBars = g => {
    const R = [...g.querySelectorAll("rect")].filter(r => +r.getAttribute("height") > 0 && +r.getAttribute("width") > 0);
    if (!R.length || R.length > 600) return R.length && fadeIn(g);
    const W = new Set(R.map(r => Math.round(+r.getAttribute("width")))), H = new Set(R.map(r => Math.round(+r.getAttribute("height"))));
    const vertical = W.size <= H.size;                                            // equal widths: bars rise; equal heights: bars grow sideways
    const end = vertical ? R.map(r => Math.round(+r.getAttribute("y") + +r.getAttribute("height"))) : R.map(r => Math.round(+r.getAttribute("x")));
    const mode = a => { const c = new Map(); a.forEach(v => c.set(v, (c.get(v) || 0) + 1)); return [...c].sort((x, y) => y[1] - x[1])[0][0]; };
    const base = mode(end), step = Math.min(40, 500 / R.length);
    R.forEach((r, k) => {
      r.style.transformBox = "fill-box";
      r.style.transformOrigin = vertical ? (Math.abs(end[k] - base) <= 1 ? "50% 100%" : "50% 0%") : (Math.abs(end[k] - base) <= 1 ? "0% 50%" : "100% 50%");
      r.animate([{transform: vertical ? "scaleY(0)" : "scaleX(0)"}, {transform: "none"}], {duration: 750, delay: k * step, easing: EASE, fill: "backwards"});
    });
  };
  const popDots = g => {
    const C = [...g.querySelectorAll("circle, path")];
    if (!C.length) return;
    if (C.length > 400) return fadeIn(g, 0, 700);
    const x = C.map(c => c.getBBox ? c.getBBox().x : 0), lo = Math.min(...x), hi = Math.max(...x) || 1;
    C.forEach((c, k) => {
      c.style.transformBox = "fill-box"; c.style.transformOrigin = "50% 50%";
      c.animate([{opacity: 0, transform: "scale(0.2)"}, {opacity: 1, transform: "none"}], {duration: 500, delay: 700 * (x[k] - lo) / (hi - lo || 1), easing: "cubic-bezier(.3,1.5,.5,1)", fill: "backwards"});
    });
  };
  const charts = root => {
    let n = 0;
    for (const svg of root.querySelectorAll(".widget svg")) {
      if (n >= 12 || !shown(svg) || !svg.querySelector(":scope > g[aria-label]")) continue;
      n++;
      for (const g of svg.querySelectorAll(':scope > g[aria-label="line"], :scope > g[aria-label="area"], :scope > g[aria-label="link"]')) reveal(g);
      for (const g of svg.querySelectorAll(':scope > g[aria-label="bar"], :scope > g[aria-label="rect"]')) growBars(g);
      for (const g of svg.querySelectorAll(':scope > g[aria-label="cell"]')) [...g.children].forEach((c, k, a) => fadeIn(c, 600 * k / a.length, 350));
      for (const g of svg.querySelectorAll(':scope > g[aria-label="dot"]')) popDots(g);
      for (const g of svg.querySelectorAll(':scope > g[aria-label="text"], :scope > g[aria-label="tip"]')) fadeIn(g, 650, 400);
    }
  };
  const NUM = /([−-]?)(\d{1,3}(?:[   ]\d{3})+|\d+)(?:,(\d+))?/;
  const countUp = root => {
    for (const el of root.querySelectorAll(".widget .kpi .k-v, .widget .stat.kc b")) {
      if (el.children.length || !el.getClientRects().length) continue;
      const txt = el.textContent, m = txt.match(NUM); if (!m) continue;
      const sep = (m[2].match(/[   ]/) || [""])[0], dec = m[3] ? m[3].length : 0;
      const v = parseFloat(m[2].replace(/[   ]/g, "") + (m[3] ? "." + m[3] : ""));
      if (!isFinite(v) || v === 0) continue;
      const fmt = x => { const [a, b] = x.toFixed(dec).split("."); return m[1] + a.replace(/\B(?=(\d{3})+(?!\d))/g, sep || "") + (b ? "," + b : ""); };
      const t0 = performance.now(), D = 800;
      const step = t => { if (el.textContent !== txt && !el._counting) return; const k = Math.min(1, (t - t0) / D), e = 1 - (1 - k) ** 3;
        el._counting = k < 1; el.textContent = k < 1 ? txt.replace(m[0], fmt(v * e)) : txt; if (k < 1) requestAnimationFrame(step); };
      el._counting = true; requestAnimationFrame(step);
    }
  };
  const animate = root => { if (calm || !root) return; setTimeout(() => { charts(root); countUp(root); }, 120); };

  const init = () => {
    assign(); motifs(); mathSlides(); quizSlides(); peekCards(); buildMap();
    updateMap(Reveal.getCurrentSlide()); animate(Reveal.getCurrentSlide());
    Reveal.on("slidechanged", e => { updateMap(e.currentSlide); animate(e.currentSlide); });
    Reveal.on("fragmentshown", e => animate(e.fragment));
    document.addEventListener("click", e => {                     // a chart tab chosen with the mouse enters the same way
      const b = e.target.closest(".tabbar button"); if (b && !b.classList.contains("card-btn")) setTimeout(() => animate(b.closest("section")), 0);
    });
  };
  if (window.Reveal && Reveal.isReady && Reveal.isReady()) init();
  else window.addEventListener("load", () => { if (Reveal.isReady()) init(); else Reveal.on("ready", init); });
})();
