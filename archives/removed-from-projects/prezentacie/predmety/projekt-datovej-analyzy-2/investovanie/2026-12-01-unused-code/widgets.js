// Interactive charts of the deck: plain JavaScript on d3, Plot, Inputs and htl (embedded as globals),
// so that the HTML file works when opened directly from disk (file://), without a server or internet.
(function () {
  "use strict";
  const html = typeof htl !== "undefined" ? htl.html : null;   // absent when Node runs the precompute
  const blue = "rgb(0,85,150)", red = "rgb(250,0,75)", green = "#1f9e74";

  // ---------- helpers ----------
  // ---- core start ---- (pure computations; the build precomputes msmGrid and buildData with Node)
  function mulberry32(a) {
    return function () {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      let t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  function randn(r) {
    let u = 0;
    while (u === 0) u = r();
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * r());
  }
  function priceSeries(seed, n, mu, sig) {
    const r = mulberry32(seed);
    let p = 100;
    const out = [{t: 0, p}];
    for (let t = 1; t < n; t++) { p *= Math.exp(mu + sig * randn(r)); out.push({t, p}); }
    return out;
  }
  function solveLin(A, b) {
    const n = b.length, M = A.map((row, i) => [...row, b[i]]);
    for (let c = 0; c < n; c++) {
      let piv = c;
      for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[piv][c])) piv = r;
      [M[c], M[piv]] = [M[piv], M[c]];
      for (let r = 0; r < n; r++) {
        if (r === c) continue;
        const f = M[r][c] / M[c][c];
        for (let k = c; k <= n; k++) M[r][k] -= f * M[c][k];
      }
    }
    return M.map((row, i) => row[n] / row[i]);
  }
  function polyfit(xs, ys, deg, w) {
    const s = Math.max(...xs) || 1, m = deg + 1;
    const A = Array.from({length: m}, () => Array(m).fill(0)), b = Array(m).fill(0);
    xs.forEach((x, i) => {
      const u = x / s, wi = w ? w[i] : 1, pw = [];
      for (let k = 0; k < m; k++) pw.push(u ** k);
      for (let j = 0; j < m; j++) {
        b[j] += wi * pw[j] * ys[i];
        for (let k = 0; k < m; k++) A[j][k] += wi * pw[j] * pw[k];
      }
    });
    const c = solveLin(A, b);
    return x => c.reduce((acc, ck, k) => acc + ck * (x / s) ** k, 0);
  }
  function l1fit(xs, ys) {
    let f = polyfit(xs, ys, 1);
    for (let it = 0; it < 80; it++) {
      const w = xs.map((x, i) => 1 / Math.max(Math.abs(ys[i] - f(x)), 1e-6));
      f = polyfit(xs, ys, 1, w);
    }
    return f;
  }
  function median(a) {
    const s = Float64Array.from(a).sort(), m = s.length >> 1;
    return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
  }
  function theilSen(xs, ys) {
    const sl = [];
    for (let i = 0; i < xs.length; i++)
      for (let j = i + 1; j < xs.length; j++) sl.push((ys[j] - ys[i]) / (xs[j] - xs[i]));
    const b = median(sl), a = median(xs.map((x, i) => ys[i] - b * x));
    return x => a + b * x;
  }
  function exKurt(x) {
    const m = d3.mean(x), s2 = d3.mean(x, v => (v - m) ** 2);
    return d3.mean(x, v => (v - m) ** 4) / (s2 * s2) - 3;
  }
  function corrLag(x, k) {
    const a = x.slice(0, x.length - k), b = x.slice(k);
    const ma = d3.mean(a), mb = d3.mean(b);
    let num = 0, da = 0, db = 0;
    for (let i = 0; i < a.length; i++) {
      num += (a[i] - ma) * (b[i] - mb); da += (a[i] - ma) ** 2; db += (b[i] - mb) ** 2;
    }
    return num / Math.sqrt(da * db);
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
  // calibration grid: weights W and mean simulated moments for every (alpha_n, chi) cell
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
  function buildData() {
    const r = mulberry32(7), T = 750, n = 4;
    const muD = [0.0002, 0.0004, 0.0005, 0.0003], vol = [0.008, 0.012, 0.018, 0.010];
    const kor = [[1, 0.3, 0.2, 0.1], [0.3, 1, 0.4, 0.2], [0.2, 0.4, 1, 0.3], [0.1, 0.2, 0.3, 1]];
    const C = kor.map((row, i) => row.map((c, j) => c * vol[i] * vol[j]));
    const L = C.map(() => Array(n).fill(0));                 // Cholesky: C = L L'
    for (let i = 0; i < n; i++) for (let j = 0; j <= i; j++) {
      let s = C[i][j];
      for (let k = 0; k < j; k++) s -= L[i][k] * L[j][k];
      L[i][j] = i === j ? Math.sqrt(s) : s / L[j][j];
    }
    const R = Array.from({length: T}, () => {
      const z = Array.from({length: n}, () => randn(r));
      return muD.map((m, i) => m + d3.sum(d3.range(i + 1), k => L[i][k] * z[k]));
    });
    for (let i = 0; i < n; i++) {                         // centre on the true means
      const m = d3.mean(R, x => x[i]);
      for (const x of R) x[i] += muD[i] - m;
    }
    const mu = d3.range(n).map(i => 252 * d3.mean(R, x => x[i]));
    const S = d3.range(n).map(i => d3.range(n).map(j => {
      const mi = mu[i] / 252, mj = mu[j] / 252;
      return 252 * d3.sum(R, x => (x[i] - mi) * (x[j] - mj)) / (T - 1);
    }));
    const nTail = Math.round(0.05 * T), loss = new Float64Array(T);
    const evalW = w => {
      for (let t = 0; t < T; t++) { let v = 0; for (let i = 0; i < n; i++) v -= R[t][i] * w[i]; loss[t] = v; }
      const srt = Float64Array.from(loss).sort();
      let cv = 0; for (let k = T - nTail; k < T; k++) cv += srt[k];
      let va = 0; for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) va += w[i] * S[i][j] * w[j];
      return {w, mu: d3.sum(w, (x, i) => x * mu[i]), sd: Math.sqrt(va), cvar: cv / nTail};
    };
    const pts = [evalW([0.25, 0.25, 0.25, 0.25])];
    for (let i = 0; i < n; i++) pts.push(evalW(d3.range(n).map(j => +(i === j))));
    for (let k = 0; k < 20000; k++) {
      const e = d3.range(n).map(() => -Math.log(1 - r())), sum = d3.sum(e);
      pts.push(evalW(e.map(x => x / sum)));
    }
    return pts;
  }
  // portfolios as Float32 base64: per portfolio w1..w4, mu, sd, cvar
  function encodeBuild(pts) {
    const f = new Float32Array(pts.length * 7);
    pts.forEach((p, i) => f.set([...p.w, p.mu, p.sd, p.cvar], 7 * i));
    return Buffer.from(f.buffer).toString("base64");
  }
  function decodeBuild(b64) {
    const bin = atob(b64), u8 = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
    const f = new Float32Array(u8.buffer), pts = [];
    for (let i = 0; i < f.length; i += 7)
      pts.push({w: Array.from(f.subarray(i, i + 4)), mu: f[i + 4], sd: f[i + 5], cvar: f[i + 6]});
    return pts;
  }
  // trading rules on daily closes: position decided at close i is held on day i + 1
  function rollMean(a, w) {
    const out = new Float64Array(a.length).fill(NaN);
    let s = 0;
    for (let i = 0; i < a.length; i++) {
      s += a[i];
      if (i >= w) s -= a[i - w];
      if (i >= w - 1) out[i] = s / w;
    }
    return out;
  }
  function rollStd(a, w) {
    const out = new Float64Array(a.length).fill(NaN);
    for (let i = w - 1; i < a.length; i++) {
      let s = 0, q = 0;
      for (let k = i - w + 1; k <= i; k++) { s += a[k]; q += a[k] * a[k]; }
      const m = s / w;
      out[i] = Math.sqrt(Math.max(0, (q - w * m * m) / (w - 1)));
    }
    return out;
  }
  function rollMedian(a, w) {
    const out = new Float64Array(a.length).fill(NaN), buf = [];
    const pos = v => { let lo = 0, hi = buf.length; while (lo < hi) { const m = (lo + hi) >> 1; if (buf[m] < v) lo = m + 1; else hi = m; } return lo; };
    for (let i = 0; i < a.length; i++) {
      buf.splice(pos(a[i]), 0, a[i]);
      if (i >= w) buf.splice(pos(a[i - w]), 1);
      if (i >= w - 1) out[i] = w % 2 ? buf[w >> 1] : (buf[w / 2 - 1] + buf[w / 2]) / 2;
    }
    return out;
  }
  function rsi(c, n) {
    const out = new Float64Array(c.length).fill(NaN);
    let g = 0, l = 0;
    for (let i = 1; i < c.length; i++) {
      const d = c[i] - c[i - 1], up = Math.max(d, 0), dn = Math.max(-d, 0);
      if (i <= n) { g += up; l += dn; if (i === n) { g /= n; l /= n; out[i] = l === 0 ? 100 : 100 - 100 / (1 + g / l); } }
      else { g = (g * (n - 1) + up) / n; l = (l * (n - 1) + dn) / n; out[i] = l === 0 ? 100 : 100 - 100 / (1 + g / l); }
    }
    return out;
  }
  const STRATS = {
    "SMA 50/200": c => { const f = rollMean(c, 50), s = rollMean(c, 200); return Array.from(c, (_, i) => +(f[i] > s[i])); },
    "Kĺzavý medián 50/200": c => { const f = rollMedian(c, 50), s = rollMedian(c, 200); return Array.from(c, (_, i) => +(f[i] > s[i])); },
    "Cena nad SMA 200": c => { const s = rollMean(c, 200); return Array.from(c, (v, i) => +(v > s[i])); },
    "Prielom 55/20": c => {
      const out = new Array(c.length).fill(0);
      let p = 0;
      for (let i = 55; i < c.length; i++) {
        let hi = -Infinity, lo = Infinity;
        for (let k = i - 55; k < i; k++) hi = Math.max(hi, c[k]);
        for (let k = i - 20; k < i; k++) lo = Math.min(lo, c[k]);
        if (c[i] > hi) p = 1; else if (c[i] < lo) p = 0;
        out[i] = p;
      }
      return out;
    },
    "Momentum 12–1": c => {
      const out = new Array(c.length).fill(0);
      let p = 0;
      for (let i = 252; i < c.length; i++) { if (i % 21 === 0) p = +(c[i - 21] > c[i - 252]); out[i] = p; }
      return out;
    },
    "Bollinger: návrat k priemeru": c => {
      const m = rollMean(c, 20), s = rollStd(c, 20), out = new Array(c.length).fill(0);
      let p = 0;
      for (let i = 20; i < c.length; i++) { if (c[i] < m[i] - 2 * s[i]) p = 1; else if (c[i] > m[i]) p = 0; out[i] = p; }
      return out;
    },
    "RSI 14: návrat": c => {
      const r = rsi(c, 14), out = new Array(c.length).fill(0);
      let p = 0;
      for (let i = 15; i < c.length; i++) { if (r[i] < 30) p = 1; else if (r[i] > 55) p = 0; out[i] = p; }
      return out;
    },
    "Cielená volatilita 15 %": c => {
      const lr = Array.from(c, (v, i) => i ? Math.log(v / c[i - 1]) : 0), sd = rollStd(lr, 20);
      return Array.from(c, (_, i) => isNaN(sd[i]) || sd[i] === 0 ? 0 : Math.min(1, 0.15 / (sd[i] * Math.sqrt(252))));
    }
  };
  // money outside stocks is in IB01: a fixed 4.3 % a year everywhere (assumption; the yield to maturity published on 27 Nov 2026)
  const IB01_RATE = 0.043, IB01_MODEL = Math.pow(1 + IB01_RATE, 1 / 252) - 1;
  function ib01Returns(dates) {
    return dates.map((x, i) => i ? Math.pow(1 + IB01_RATE, (Date.parse(x) - Date.parse(dates[i - 1])) / 864e5 / 365) - 1 : 0);
  }
  // returns of a position series from index `from` to `to` (inclusive), cost per unit of position change; the rest is in IB01 and
  // every change of the position trades both the stock and IB01
  function backtest(c, pos, from, to, ib, cost = 0.001) {
    const rs = [], rb = [];
    let prev = 0, trades = 0, expo = 0;
    for (let i = from + 1; i <= to; i++) {
      const r = c[i] / c[i - 1] - 1, p = pos[i - 1], d = Math.abs(p - prev);
      if (d > 0.5) trades++;
      rs.push(p * r + (1 - p) * ib[i] - 2 * cost * d);
      rb.push(r);
      expo += p;
      prev = p;
    }
    return {rs, rb, expo: expo / rs.length, trades};
  }
  function perf(rs, rf = 0) {                             // rf: a year; the Sharpe ratio is above it
    let eq = 1, peak = 1, mdd = 0;
    for (const r of rs) { eq *= 1 + r; peak = Math.max(peak, eq); mdd = Math.min(mdd, eq / peak - 1); }
    const m = d3.mean(rs), s = d3.deviation(rs);
    return {cagr: Math.pow(eq, 252 / rs.length) - 1, vol: s * Math.sqrt(252), sharpe: s ? (m - (Math.pow(1 + rf, 1 / 252) - 1)) / s * Math.sqrt(252) : 0, mdd, end: eq};
  }
  const SCAN_PERIODS = [[2007, 2026], [2007, 2012], [2013, 2019], [2020, 2026]];
  function yearIndex(dates, y0, y1) {
    let a = -1, b = -1;
    dates.forEach((d, i) => { const y = +d.slice(0, 4); if (y >= y0 && y <= y1) { if (a < 0) a = i; b = i; } });
    return [a, b];
  }
  // every rule on every stock and period: metrics of the rule and of buy and hold
  function scanAll(all) {
    const out = {}, ib = ib01Returns(all.d);
    for (const [t, c] of Object.entries(all.c)) {
      const posBy = Object.fromEntries(Object.entries(STRATS).map(([n, f]) => [n, f(c)]));
      for (const [y0, y1] of SCAN_PERIODS) {
        const key = `${y0}–${y1}`, [a, b] = yearIndex(all.d, y0, y1);
        out[key] = out[key] || {};
        out[key][t] = {};
        for (const [n, pos] of Object.entries(posBy)) {
          const bt = backtest(c, pos, a, b, ib), s = perf(bt.rs, IB01_RATE), h = perf(bt.rb, IB01_RATE);
          const r4 = v => Math.round(v * 1e4) / 1e4;
          out[key][t][n] = {s: [r4(s.cagr), r4(s.vol), r4(s.sharpe), r4(s.mdd)], b: [r4(h.cagr), r4(h.vol), r4(h.sharpe), r4(h.mdd)],
                            expo: r4(bt.expo), tr: bt.trades};
        }
      }
    }
    return out;
  }
  // ---------- portfolio construction on real stocks (core: also run by Node at build time) ----------
  function meanCov(R) {                                   // R: rows of daily returns -> annual mu and Sigma
    const T = R.length, n = R[0].length, m = new Array(n).fill(0);
    for (const r of R) for (let j = 0; j < n; j++) m[j] += r[j] / T;
    const S = Array.from({length: n}, () => new Array(n).fill(0));
    for (const r of R) for (let a = 0; a < n; a++) { const da = r[a] - m[a]; for (let b = a; b < n; b++) S[a][b] += da * (r[b] - m[b]); }
    for (let a = 0; a < n; a++) for (let b = a; b < n; b++) { S[a][b] *= 252 / (T - 1); S[b][a] = S[a][b]; }
    return {mu: m.map(v => v * 252), S};
  }
  const mv = (S, w) => S.map(row => row.reduce((s, v, j) => s + v * w[j], 0));
  const quad = (S, w) => { const m = mv(S, w); return w.reduce((s, v, i) => s + v * m[i], 0); };
  function projSimplex(v) {                               // Euclidean projection onto {w >= 0, sum w = 1}
    const u = [...v].sort((a, b) => b - a);
    let css = 0, rho = 0, theta = 0;
    for (let k = 0; k < u.length; k++) { css += u[k]; const t = (css - 1) / (k + 1); if (u[k] - t > 0) { rho = k; theta = t; } }
    return v.map(x => Math.max(x - theta, 0));
  }
  function minVarW(S, iters = 3000) {                     // long-only minimum variance, projected gradient
    const n = S.length, tr = S.reduce((s, r, i) => s + r[i], 0), lr = 1 / (2 * tr);
    let w = new Array(n).fill(1 / n);
    for (let k = 0; k < iters; k++) { const g = mv(S, w); w = projSimplex(w.map((x, i) => x - lr * 2 * g[i])); }
    return w;
  }
  function maxSharpeW(mu, S, rf = 0, iters = 4000) {     // long-only max Sharpe, projected gradient ascent
    const n = S.length;
    if (Math.max(...mu) <= rf) return minVarW(S);
    let w = new Array(n).fill(1 / n), step = 0.05;
    const f = w => (w.reduce((s, v, i) => s + v * mu[i], 0) - rf) / Math.sqrt(quad(S, w));
    let fw = f(w);
    for (let k = 0; k < iters; k++) {
      const Sw = mv(S, w), v = w.reduce((s, x, i) => s + x * Sw[i], 0), sd = Math.sqrt(v), ex = w.reduce((s, x, i) => s + x * mu[i], 0) - rf;
      const g = mu.map((m, i) => m / sd - ex * Sw[i] / (sd * v));
      const cand = projSimplex(w.map((x, i) => x + step * g[i])), fc = f(cand);
      if (fc > fw) { w = cand; fw = fc; step *= 1.1; } else step *= 0.5;
      if (step < 1e-9) break;
    }
    return w;
  }
  function shrinkS(S, delta = 0.5) {
    const n = S.length, avg = S.reduce((s, r, i) => s + r[i], 0) / n;
    return S.map((r, i) => r.map((v, j) => (1 - delta) * v + (i === j ? delta * avg : 0)));
  }
  function invVolW(S) { const iv = S.map((r, i) => 1 / Math.sqrt(r[i])), s = d3.sum(iv); return iv.map(v => v / s); }
  function riskParityW(S, iters = 500) {                  // equal risk contributions w_i (S w)_i, fixed point
    let w = invVolW(S);
    for (let k = 0; k < iters; k++) {
      const Sw = mv(S, w), nw = w.map((x, i) => Math.sqrt(x / Sw[i])), s = d3.sum(nw);
      w = nw.map(v => v / s);
    }
    return w;
  }
  // eigenvalues and eigenvectors of a symmetric matrix (cyclic Jacobi rotations)
  function eigSym(A) {
    const n = A.length, a = A.map(r => [...r]), V = d3.range(n).map(i => d3.range(n).map(j => +(i === j)));
    for (let sweep = 0; sweep < 100; sweep++) {
      let off = 0;
      for (let p = 0; p < n; p++) for (let q = p + 1; q < n; q++) off += a[p][q] ** 2;
      if (off < 1e-20) break;
      for (let p = 0; p < n; p++) for (let q = p + 1; q < n; q++) {
        if (Math.abs(a[p][q]) < 1e-15) continue;
        const phi = 0.5 * Math.atan2(2 * a[p][q], a[q][q] - a[p][p]), c = Math.cos(phi), sn = Math.sin(phi);
        for (let k = 0; k < n; k++) { const x = a[k][p], y = a[k][q]; a[k][p] = c * x - sn * y; a[k][q] = sn * x + c * y; }
        for (let k = 0; k < n; k++) { const x = a[p][k], y = a[q][k]; a[p][k] = c * x - sn * y; a[q][k] = sn * x + c * y; }
        for (let k = 0; k < n; k++) { const x = V[k][p], y = V[k][q]; V[k][p] = c * x - sn * y; V[k][q] = sn * x + c * y; }
      }
    }
    const idx = d3.sort(d3.range(n), i => -a[i][i]);
    return {values: idx.map(i => a[i][i]), vectors: idx.map(i => V.map(r => r[i]))};
  }
  // HRP: correlation distance -> single-linkage tree -> leaf order -> recursive bisection by cluster variance
  function hrpTree(S) {
    const n = S.length, sd = S.map((r, i) => Math.sqrt(r[i]));
    const D = S.map((r, i) => r.map((v, j) => Math.sqrt(Math.max(0, 0.5 * (1 - v / (sd[i] * sd[j]))))));
    const E = D.map(a => D.map(b => Math.sqrt(a.reduce((s, v, k) => s + (v - b[k]) ** 2, 0))));
    let cl = d3.range(n).map(i => ({items: [i], id: i, h: 0}));
    const merges = [];
    let next = n;
    while (cl.length > 1) {
      let best = [0, 1, Infinity];
      for (let a = 0; a < cl.length; a++) for (let b = a + 1; b < cl.length; b++) {
        let d = Infinity;
        for (const i of cl[a].items) for (const j of cl[b].items) d = Math.min(d, E[i][j]);
        if (d < best[2]) best = [a, b, d];
      }
      const [a, b, d] = best, node = {items: [...cl[a].items, ...cl[b].items], id: next++, h: d, l: cl[a], r: cl[b]};
      merges.push(node);
      cl = cl.filter((_, k) => k !== a && k !== b).concat([node]);
    }
    return {root: cl[0], order: cl[0].items, merges};
  }
  function hrpW(S) {
    const {order} = hrpTree(S), w = new Array(S.length).fill(1);
    const clusterVar = c => { const iv = c.map(i => 1 / S[i][i]), s = d3.sum(iv), cw = iv.map(v => v / s);
      let v = 0; c.forEach((i, a) => c.forEach((j, b) => { v += cw[a] * S[i][j] * cw[b]; })); return v; };
    const stack = [order];
    while (stack.length) {
      const c = stack.pop();
      if (c.length < 2) continue;
      const c1 = c.slice(0, c.length >> 1), c2 = c.slice(c.length >> 1), v1 = clusterVar(c1), v2 = clusterVar(c2), al = 1 - v1 / (v1 + v2);
      c1.forEach(i => { w[i] *= al; }); c2.forEach(i => { w[i] *= 1 - al; });
      stack.push(c1, c2);
    }
    return w;
  }
  const PF_METHODS = {
    "1/N": (mu, S) => new Array(S.length).fill(1 / S.length),
    "Min. rozptyl": (mu, S) => minVarW(S),
    "Min. rozptyl + zmrštenie": (mu, S) => minVarW(shrinkS(S, 0.5)),
    "Max Sharpe": (mu, S) => maxSharpeW(mu, S),
    "Inverzná volatilita": (mu, S) => invVolW(S),
    "Risk parity": (mu, S) => riskParityW(S),
    "HRP": (mu, S) => hrpW(S)
  };
  function dailyReturns(all) {
    const C = Object.values(all.c), T = all.d.length;
    return d3.range(1, T).map(t => C.map(c => c[t] / c[t - 1] - 1));
  }
  // walk-forward: every `step` days new weights from the last `look` days only; weights drift between rebalances
  function pfBacktest(all, method, look, step = 21, cost = 0.001, startYear = 2008) {
    const R = dailyReturns(all), dates = all.d.slice(1), n = R[0].length;
    const start = Math.max(look, dates.findIndex(d => +d.slice(0, 4) >= startYear));
    let w = new Array(n).fill(0), turn = 0, nreb = 0;
    const rs = [], wh = [], dd = [];
    for (let t = start; t < R.length; t++) {
      if ((t - start) % step === 0) {
        const {mu, S} = meanCov(R.slice(t - look, t)), nw = PF_METHODS[method](mu, S);
        const tv = d3.sum(nw, (x, i) => Math.abs(x - w[i]));
        if (nreb > 0) turn += tv;
        nreb++;
        rs.push(-cost * tv);                              // cost booked before the day's return
        w = nw;
        wh.push({d: dates[t], w: w.map(x => Math.round(x * 1000) / 1000)});
      } else rs.push(0);
      const r = R[t], pr = d3.sum(w, (x, i) => x * r[i]);
      rs[rs.length - 1] = (1 + rs[rs.length - 1]) * (1 + pr) - 1;
      w = w.map((x, i) => x * (1 + r[i]) / (1 + pr));
      dd.push(dates[t]);
    }
    return {rs, dates: dd, wh, turnover: turn / Math.max(1, nreb - 1) * 12};   // annual one-way turnover
  }
  function pfScan(all) {
    const out = {};
    for (const look of [252, 756]) {
      const key = look === 252 ? "1 rok" : "3 roky";
      out[key] = {};
      for (const m of Object.keys(PF_METHODS)) {
        const bt = pfBacktest(all, m, look), p = perf(bt.rs);
        let eq = 1;
        const curve = bt.rs.map((r, k) => { eq *= 1 + r; return k % 5 === 0 ? [bt.dates[k], Math.round(eq * 1e4) / 1e4] : null; }).filter(Boolean);
        out[key][m] = {perf: [p.cagr, p.vol, p.sharpe, p.mdd].map(v => Math.round(v * 1e4) / 1e4), turnover: Math.round(bt.turnover * 100) / 100,
                       curve, wh: bt.wh.filter((_, k) => k % 3 === 0)};
      }
    }
    return out;
  }
  // HRP tree and resampled max-Sharpe weights for a window of years
  function pfWindows(all) {
    const R = dailyReturns(all), dates = all.d.slice(1), names = Object.keys(all.c), out = {};
    for (const [y0, y1] of [[2007, 2012], [2013, 2019], [2020, 2026], [2024, 2026]]) {
      const idx = dates.map((d, i) => [+d.slice(0, 4), i]).filter(([y]) => y >= y0 && y <= y1).map(([, i]) => i);
      const Rw = idx.map(i => R[i]), {mu, S} = meanCov(Rw), tree = hrpTree(S);
      const sd = S.map((r, i) => Math.sqrt(r[i])), corr = S.map((r, i) => r.map((v, j) => Math.round(v / (sd[i] * sd[j]) * 100) / 100));
      const flat = node => node.l ? {h: node.h, l: flat(node.l), r: flat(node.r)} : {leaf: node.items[0]};
      const rnd = mulberry32(5), samples = [];
      for (let k = 0; k < 60; k++) {
        const Rb = Rw.map(() => Rw[Math.floor(rnd() * Rw.length)]), e = meanCov(Rb);
        samples.push(maxSharpeW(e.mu, e.S).map(x => Math.round(x * 1000) / 1000));
      }
      const eg = eigSym(S.map((r, i) => r.map((v, j) => v / (sd[i] * sd[j])))), sign = v => (d3.sum(v) < 0 ? v.map(x => -x) : v);
      const pca = {ev: eg.values.map(x => Math.round(x * 1000) / 1000), v1: sign(eg.vectors[0]).map(x => Math.round(x * 1000) / 1000),
                   v2: sign(eg.vectors[1]).map(x => Math.round(x * 1000) / 1000)};
      out[`${y0}–${y1}`] = {names, corr, pca, tree: flat(tree.root), order: tree.order,
        w: Object.fromEntries(Object.entries(PF_METHODS).map(([m, f]) => [m, f(mu, S).map(x => Math.round(x * 1000) / 1000)])),
        samples};
    }
    return out;
  }
  // ---- core end ----
  // results precomputed by the build (window.WIDGET_CACHE); computed here only if missing
  const cache = (typeof window !== "undefined" && window.WIDGET_CACHE) || {};
  let msmData = null, build = null;
  const getMsm = () => msmData || (msmData = cache.msm || msmGrid());
  const getBuild = () => build || (build = cache.build ? decodeBuild(cache.build) : buildData());

  // real prices injected by the build (window.DATA_CACHE); without them the slides fall back to synthetic data
  const DATA = (typeof window !== "undefined" && window.DATA_CACHE) || null;
  const REAL = DATA ? DATA.show : null;
  const SYN = "syntetické";   // select label: ticker of the real stock or "syntetické"
  const srcInput = () => DATA ? {src: Inputs.select([REAL, SYN], {label: "Dáta"})} : {};
  function realBars(fromYear, toYear) {
    const px = DATA.px, out = [];
    for (let i = 0; i < px.d.length; i++) {
      const y = +px.d[i].slice(0, 4);
      if (y >= fromYear && y <= toYear)
        out.push({i, x: new Date(px.d[i]), o: px.o[i], h: px.h[i], l: px.l[i], c: px.c[i]});
    }
    return out;
  }
  const win = (a, i, w) => i + 1 < w ? null : a.slice(i - w + 1, i + 1);
  const madScale = v => { const m = d3.median(v); return 1.4826 * d3.median(v, x => Math.abs(x - m)); };
  function ema(a, w) {
    const k = 2 / (w + 1), out = new Array(a.length);
    a.forEach((v, i) => { out[i] = i === 0 ? v : k * v + (1 - k) * out[i - 1]; });
    return out;
  }
  function smooth(a, w, typ) {
    if (typ === "EMA") return ema(a, w).map((v, i) => i + 1 < w ? NaN : v);
    const f = typ === "kĺzavý medián" ? d3.median : d3.mean;
    return a.map((_, i) => { const x = win(a, i, w); return x ? f(x) : NaN; });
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
  const range = (ext, step, value, label) => Inputs.range(ext, {step, value, label});
  // Slovak numbers: decimal comma, thin space between thousands
  const sk = d3.formatLocale({decimal: ",", thousands: "\u00a0", grouping: [3], currency: ["", "\u00a0€"]});
  const skNum = v => String(v).replace(/(\d),(?=\d{3}\b)/g, "$1\u00a0").replace(/(\d)\.(\d)/g, "$1,$2").replace(/(^|[^\w])-(?=\d)/g, "$1−");
  const stat = (label, value) => html`<span class="stat kc"><span class="k-l">${String(label).replace(/:\s*$/, "")}</span><b>${skNum(value)}</b></span>`;   // a result card; a row of them is laid out by .kc in custom.scss
  // result cards under a chart: {l: label, v: value, s: small line, c: colour of the series, best}; takeaway: one sentence
  const kpis = items => html`<div class="kpis">${items.map(q => html`<div class=${"kpi" + (q.best ? " best" : "")} style=${`--c:${q.c}`}><div class="k-l">${q.l}</div><div class="k-v">${q.v}</div><div class="k-s">${q.s}</div></div>`)}</div>`;
  const takeaway = () => document.createComment("");                      // owner: no explanatory sentences on slides
  const logLabel = d => {                                               // label 1, 2, 3, 5 × 10^k only; the other ticks stay unlabelled
    const m = d / 10 ** Math.floor(Math.log10(d) + 1e-9);
    return [1, 2, 3, 5].some(x => Math.abs(m - x) < 1e-6) ? sk.format("~g")(d) : "";
  };
  const dateLabel = d => d.getUTCDate() !== 1 ? `${d.getUTCDate()}. ${d.getUTCMonth() + 1}. ${d.getUTCFullYear()}`
    : d.getUTCMonth() === 0 ? String(d.getUTCFullYear()) : `${d.getUTCMonth() + 1}/${d.getUTCFullYear()}`;
  // size of the charts of every widget: height factor (fitted to the slide by tmp/rebal/fit2.py) and width factor
  const FIT = {"w-cnn-vz": [1, 1], "w-cmp3": [1, 1], "w-rw": [1, 1], "w-al-mark": [1, 1.1], "w-al-minv": [1, 1.1], "w-al-shrp": [1, 1.1], "w-al-aver": [1, 1.1], "w-al-shrk": [1, 1.1], "w-al-mad": [1, 1.1], "w-al-cvar": [1, 1.1], "w-al-nomu": [1, 1.1], "w-lp": [0.8, 1.1], "w-indep": [1.05, 1.1], "w-sd": [1.0, 1.1], "w-book": [1.0, 1.1], "w-cmd": [1.0, 1.1], "w-early": [0.78, 1.1], "w-random": [0.86, 1.1], "w-missed": [1.05, 1.1], "w-timing": [1.05, 1.1], "w-dca": [1.22, 1.1], "w-dcax": [1.25, 1.1], "w-beta": [1.5, 1.1], "w-cap": [1.68, 1.145], "w-ter": [2.3, 1.1], "w-index": [1.48, 1.145], "w-bond": [1.75, 1.1], "w-option": [1.22, 1.1], "w-lev": [1.36, 1.1], "w-fxc": [1.57, 1.1], "w-roe": [1.41, 1.1], "w-real": [1.32, 1.1], "w-tails": [1.12, 1.145], "w-fit": [1.28, 1.1], "w-ma": [1.32, 1.1], "w-strat": [1.06, 1.093], "w-scan": [1.2, 1.1], "w-xsmom": [1.44, 1.1], "w-cnn-train": [1.75, 1.123], "w-cnn-pat": [1.43, 1.397], "w-cnn-dir": [1.52, 1.259], "w-risk": [1.66, 1.1], "w-order": [1.62, 1.1], "w-hrp": [1.23, 1.114], "w-pca": [1.28, 1.1], "w-divn": [1.37, 1.1], "w-mix": [1.24, 1.1], "w-front": [1.27, 1.136], "w-build": [1.75, 1.1], "w-pfcmp": [1.35, 1.093], "w-rebal": [2.25, 1.013], "w-sphow": [0.84, 1.1], "w-spcmp": [0.9, 1.1], "w-art": [0.93, 1.1], "w-ep": [1.03, 1.072], "w-eptr": [0.76, 1.036], "w-inv": [0.96, 1.093], "w-invr": [0.9, 1.061], "w-mc": [1.45, 1.093], "w-abm": [1.02, 1.093], "w-abmf": [1.27, 1.1], "w-dcf": [0.89, 1.093], "w-valx": [1.01, 1.093], "w-val": [1.36, 1.093]};
  let CUR = "";
  function plot(o) {
    if (CUR !== "w-rent") { o.width = Math.round(o.width * (FIT[CUR]?.[1] ?? 1.1)); o.height = Math.round(o.height * (FIT[CUR]?.[0] ?? 1)); }
    o.style = {fontSize: "13px", ...(o.style || {})};                     // Plot's default 10 px is too small on a projector
    // room for the x-axis title under the tick labels: in Plot's default margin of 30 px it runs over them at 13 px
    if (o.marginBottom === undefined && o.x && o.x.label && o.x.axis !== null) o.marginBottom = 42;
    if (o.x && o.x.label === "Dátum" && o.x.ticks === undefined) o.x.ticks = 10;
    // a color ramp keeps its end labels (−1,0) inside the card
    if (o.color && o.color.legend && o.color.scheme) o.color = {marginLeft: 18, marginRight: 18, width: 276, ...o.color};
    const logAxes = [];
    for (const a of ["x", "y"]) {
      o[a] = o[a] || {};
      if (o[a].axis === null || o[a].type === "band" || o[a].tickFormat) continue;
      const f = o[a].type === "log" ? logLabel : sk.format(",~f");
      if (o[a].type === "log") logAxes.push(a);
      o[a].tickFormat = d => typeof d === "number" ? f(d) : d instanceof Date ? dateLabel(d) : d;
    }
    let el = Plot.plot(o), short = false;
    for (const a of logAxes) {                                            // a short range holds no 1, 2, 3, 5 × 10^k: label round values
      const [lo, hi] = d3.extent(el.scale(a).domain), e = Math.floor(Math.log10(lo));
      const n = d3.range(e, e + 8).flatMap(k => [1, 2, 3, 5].map(q => q * 10 ** k)).filter(v => v >= lo && v <= hi).length;
      if (n >= 3) continue;
      const f = sk.format(",~f");
      o[a].ticks = d3.ticks(lo, hi, 4); o[a].tickFormat = d => f(d); short = true;
    }
    if (short) el = Plot.plot(o);
    return el;
  }

  // a performance chart with a drop-down list of its curves: an unticked curve leaves the chart, the choice survives a redraw
  const pickOff = {};
  function pickPlot(id, names, colors, make) {
    const off = pickOff[id] || (pickOff[id] = new Set()), on = k => !off.has(names.indexOf(k));
    const box = document.createElement("div"), btn = document.createElement("button"), list = document.createElement("div"), chart = document.createElement("div");
    box.className = "pick"; btn.type = "button"; btn.className = "pick-btn"; list.className = "pick-list"; list.hidden = !(pickPlot.open === id);
    const label = () => { btn.textContent = `Krivky ${names.length - [...off].filter(i => i < names.length).length}/${names.length} ▾`; };
    const draw = () => { label(); chart.replaceChildren(plot(make(on))); };
    const rows = names.map((k, i) => {
      const l = document.createElement("label"), c = document.createElement("input"), s = document.createElement("span");
      c.type = "checkbox"; c.checked = !off.has(i); s.className = "sw"; if (colors && colors[i]) s.style.background = colors[i]; else s.hidden = true;
      c.onchange = () => {
        if (!c.checked && names.filter((_, j) => !off.has(j)).length <= 1) { c.checked = true; return; }   // one curve stays
        if (c.checked) off.delete(i); else off.add(i);
        draw();
      };
      l.append(c, s, document.createTextNode(k));
      return [l, c];
    });
    const all = document.createElement("div"), b1 = document.createElement("button"), b2 = document.createElement("button");
    all.className = "pick-all"; b1.type = b2.type = "button"; b1.textContent = "všetky"; b2.textContent = "len prvá";
    b1.onclick = () => { off.clear(); rows.forEach(([, c]) => { c.checked = true; }); draw(); };
    b2.onclick = () => { off.clear(); rows.forEach(([, c], i) => { c.checked = i === 0; if (i) off.add(i); }); draw(); };
    all.append(b1, b2);
    list.append(all, ...rows.map(r => r[0]));
    btn.onclick = e => { e.stopPropagation(); list.hidden = !list.hidden; pickPlot.open = list.hidden ? null : id; };
    list.onclick = e => e.stopPropagation();
    for (const e of ["keydown", "wheel"]) list.addEventListener(e, x => x.stopPropagation());
    box.append(chart, btn, list);
    draw();
    return box;
  }
  if (typeof document !== "undefined") document.addEventListener("click", () => { pickPlot.open = null; for (const l of document.querySelectorAll(".pick-list")) l.hidden = true; });

  // mount(id, {name: input}, draw, kind): inputs go to .ctl, draw(values) fills .out, redraw on every input;
  // kind(values) -> [real, text] fills the slide's switching data badge (.datakind.dyn) when the data source can change
  // a select with long options: "auto" drops the fixed label width, "span" takes two columns of the controls
  const wide = (el, cls) => { el.classList.add(cls); return el; };

  function mount(id, inputs, draw, kind) {
    const root = document.getElementById(id);
    if (!root) return;
    const ctl = document.createElement("div"); ctl.className = "ctl";
    const out = document.createElement("div"); out.className = "out";
    if (Object.keys(inputs).length) root.append(ctl);
    root.append(out);
    for (const el of Object.values(inputs)) ctl.append(el);
    const exp = root.closest(".mtab, section")?.querySelector(".expline"); if (exp) (Object.keys(inputs).length ? ctl : root).append(exp);
    const badge = kind ? root.closest("section")?.querySelector(".datakind.dyn") : null;
    const update = () => {
      const v = Object.fromEntries(Object.entries(inputs).map(([k, el]) => [k, el.value]));
      CUR = id;
      out.replaceChildren(...[].concat(draw(v)));
      if (badge) { const [real, text] = kind(v); badge.className = `datakind dyn ${real ? "real" : "model"}`; badge.textContent = text; }
    };
    for (const el of Object.values(inputs)) el.addEventListener("input", update);
    update();
  }

  const widgets = {};

  // ---------- options payoff ----------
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

  // ---------- fat tails ----------
  widgets["w-tails"] = () => mount("w-tails", {
    df: range([3, 30], 1, 4, "Stupne voľnosti t")
  }, ({df}) => {
    const r = mulberry32(5), N = 100000, sc = Math.sqrt((df - 2) / df);
    const tS = new Float64Array(N), nS = new Float64Array(N);
    for (let i = 0; i < N; i++) {
      let chi = 0;
      for (let k = 0; k < df; k++) { const g = randn(r); chi += g * g; }
      tS[i] = randn(r) / Math.sqrt(chi / df) * sc;
      nS[i] = randn(r);
    }
    const bins = d3.range(-7, 7.01, 0.25), w = 0.25, rows = [];
    for (const [name, arr] of [["normálne", nS], ["Studentovo t", tS]]) {
      const cnt = new Array(bins.length).fill(0);
      for (const v of arr) { const k = Math.round((v + 7) / w); if (k >= 0 && k < bins.length) cnt[k]++; }
      bins.forEach((x, k) => { if (cnt[k] > 0) rows.push({x, d: cnt[k] / (N * w), name}); });
    }
    const p3 = arr => arr.filter(v => Math.abs(v) > 3).length / N;
    return [
      plot({
        width: 1100, height: 330, grid: true, marginLeft: 56,
        x: {label: "Výnos v násobkoch σ"},
        y: {label: "Hustota", type: "log", tickFormat: d => Number.isInteger(Math.log10(d)) ? sk.format("~g")(d) : ""},
        color: {legend: true, domain: ["normálne", "Studentovo t"], range: [blue, red]},
        marks: [Plot.line(rows, {x: "x", y: "d", stroke: "name", strokeWidth: 2.5})]
      }),
      html`<div>
        ${stat("Špicatosť: normálne", exKurt(nS).toFixed(2))}${stat("Špicatosť: Studentovo t", exKurt(tS).toFixed(2))}
        ${stat("P(|r| > 3σ): normálne", (100 * p3(nS)).toFixed(2) + " %")}${stat("P(|r| > 3σ): Studentovo t", (100 * p3(tS)).toFixed(2) + " %")}
      </div>`
    ];
  });

  // ---------- trend methods: learn on the past, test on the future ----------
  widgets["w-fit"] = () => mount("w-fit", {
    ...srcInput(),
    od: range([2006, 2023], 1, 2016, "Od roku (skutočné)"),
    seed: range([1, 60], 1, 11, "Seed (syntetické)"),
    train: range([0.5, 0.95], 0.05, 0.75, "Podiel na učenie")
  }, ({src, od, seed, train}) => {
    const real = DATA && src === REAL;
    const data = real
      ? realBars(od, 2100).filter((_, k) => k % 5 === 0).map((b, k) => ({t: k, p: b.c, x: b.x}))
      : priceSeries(seed, 300, 0.0006, 0.016).map(d => ({...d, x: d.t}));
    const nTr = Math.floor(data.length * train);
    const tr = data.slice(0, nTr), xs = tr.map(d => d.t), ys = tr.map(d => d.p);
    const fits = {
      "Lineárna (MNŠ)": polyfit(xs, ys, 1),
      "Kvadratická (MNŠ)": polyfit(xs, ys, 2),
      "L1 (lineárne programovanie)": l1fit(xs, ys),
      "Mediánová (Theil–Sen)": theilSen(xs, ys)
    };
    const lines = Object.entries(fits).flatMap(([m, f]) => data.map(d => ({x: d.x, v: f(d.t), m})));
    const test = data.slice(nTr);
    const err = Object.entries(fits).map(([m, f]) => ({m, mae: d3.mean(test, d => Math.abs(d.p - f(d.t)))}));
    return [
      plot({
        width: 1150, height: 262, grid: true, x: {label: real ? "Dátum (týždenné ceny)" : "Deň"}, y: {label: real ? "Cena (USD, upravená)" : "Cena (modelová)"},
        color: {legend: true, range: [blue, red, "#2a9d5b", "#e09a00"]},
        marks: [
          Plot.rect([{a: data[nTr].x, b: data.at(-1).x}], {x1: "a", x2: "b", fill: "#eef2f7"}),
          Plot.line(data, {x: "x", y: "p", stroke: "#333", strokeWidth: 1.2}),
          Plot.line(lines, {x: "x", y: "v", stroke: "m", strokeWidth: 2.5})
        ]
      }),
      html`<div>${err.map(e => stat(e.m + ": chyba testu", e.mae.toFixed(2)))}</div>`
    ];
  }, ({src}) => DATA && src === REAL ? [true, `Skutočné dáta: ${REAL}, Yahoo Finance`] : [false, "Modelové dáta: syntetická cena"]);

  // ---------- same daily returns in another order: same volatility and end value, different drawdown ----------
  widgets["w-order"] = () => mount("w-order", {
    clump: range([0, 100], 10, 40, "Straty za sebou (%)"),
    seed: range([1, 60], 1, 7, "Seed (výnosy)")
  }, ({clump, seed}) => {
    const g = mulberry32(seed), base = Array.from({length: 500}, () => 0.0004 + 0.012 * randn(g));
    const loss = base.map((r, i) => r < 0 ? i : -1).filter(i => i >= 0), moved = loss.slice(0, Math.round(clump / 100 * loss.length));
    const inBlock = new Set(moved), rest = base.filter((_, i) => !inBlock.has(i)), k = Math.floor(0.4 * rest.length);
    const other = [...rest.slice(0, k), ...moved.map(i => base[i]), ...rest.slice(k)];
    const path = rs => {
      let v = 100, top = 100, dd = 0;
      const rows = rs.map((r, t) => { v *= 1 + r; top = Math.max(top, v); dd = Math.min(dd, v / top - 1); return {t: t + 1, v, d: v / top - 1}; });
      return {rows, end: v, dd, sd: d3.deviation(rs) * Math.sqrt(252)};
    };
    const A = path(base), B = path(other), names = ["pôvodné poradie", "časť strát za sebou"];
    const rows = [...A.rows.map(d => ({...d, k: names[0]})), ...B.rows.map(d => ({...d, k: names[1]}))];
    const pct = v => sk.format(".1f")(100 * v) + " %", up = dd => "+" + sk.format(".0f")(100 * (1 / (1 + dd) - 1)) + " %";
    const col = {domain: names, range: ["#555", red]};
    return [
      html`<div class="row">${pickPlot("w-order", [...new Set(rows.map(q => q.k))], null, on => ({
        width: 570, height: 235, grid: true, x: {label: "Deň"}, y: {label: "Hodnota 100 vložených"}, color: {...col, legend: true},
        marks: [Plot.line(rows.filter(q => on(q.k)), {x: "t", y: "v", stroke: "k", strokeWidth: 2})]
      }))}${plot({
        width: 570, height: 235, grid: true, marginLeft: 52, x: {label: "Deň"}, y: {label: "Prepad od maxima (%)", tickFormat: v => sk.format(".0f")(100 * v)}, color: {...col, legend: true},
        marks: [Plot.line(rows, {x: "t", y: "d", stroke: "k", strokeWidth: 2}), Plot.ruleY([0])]
      })}</div>`,
      html`<div>${stat("Volatilita p.a.:", `${pct(A.sd)} a ${pct(B.sd)}`)}${stat("Koniec:", `${sk.format(".0f")(A.end)} a ${sk.format(".0f")(B.end)}`)}${stat("Max. prepad:", `${pct(A.dd)} a ${pct(B.dd)}`)}${stat("Na dohnanie:", `${up(A.dd)} a ${up(B.dd)}`)}</div>`
    ];
  });

  // ---------- regular buying (DCA) on a real stock: the real path vs a straight line and a smooth curve with the same start and end ----------
  const monthEnd = (d, c) => { const m = new Map(); d.forEach((x, i) => m.set(x.slice(0, 7), c[i])); return m; };
  widgets["w-dca"] = () => mount("w-dca", {
    t: Inputs.select(DATA && DATA.all ? Object.keys(DATA.all.c) : [], {label: "Akcia", value: "AAPL"}),
    od: range([2006, 2021], 1, 2016, "Od roku")
  }, ({t, od}) => {
    if (!DATA || !DATA.all) return html`<span class="stat">skutočné dáta nie sú v tomto súbore</span>`;
    const M = [...monthEnd(DATA.all.d, DATA.all.c[t])].filter(([q]) => +q.slice(0, 4) >= od), T = M.length - 1, c = 100;
    const real = M.map(q => q[1]), p0 = real[0], pT = real[T], date = k => new Date(M[k][0] + "-28");
    const P = {"skutočná cena": real, "priamka": real.map((_, k) => p0 + (pT - p0) * k / T), "hladká krivka": real.map((_, k) => p0 * Math.pow(pT / p0, k / T))};
    const names = Object.keys(P), col = {domain: [...names, "vložené"], range: [red, "#6b4fb3", blue, "#9aa5b3"]};
    const buy = X => { let n = 0; const v = X.map((p, k) => { if (k < T) n += c / p; return n * p; }); return {n, v, end: n * pT, avg: T * c / n}; }, R = Object.fromEntries(names.map(k => [k, buy(P[k])]));
    const below = d3.mean(real.slice(0, T), (p, i) => p < P["hladká krivka"][i]), pct = v => (v >= 0 ? "+" : "") + sk.format(",.0f")(100 * v) + " %";
    const usd = v => sk.format(",.0f")(v) + " $", all = Object.keys(DATA.all.c), wins = all.filter(name => {
      const q = [...monthEnd(DATA.all.d, DATA.all.c[name])].filter(([m]) => +m.slice(0, 4) >= od).map(m => m[1]), L = q.length - 1;
      return d3.sum(q.slice(0, L), p => 1 / p) > d3.sum(q.slice(0, L), (p, k) => 1 / (q[0] * Math.pow(q[L] / q[0], k / L)));
    }).length;
    return [
      html`<div class="row">${plot({width: 570, height: 235, grid: true, x: {label: null, type: "utc"}, y: {label: `Cena ${t} ($)`, zero: true}, color: {...col, legend: true},
        marks: [Plot.line(names.flatMap(k => P[k].map((y, i) => ({x: date(i), y, k}))), {x: "x", y: "y", stroke: "k", strokeWidth: 2})]})}${plot({
        width: 570, height: 235, grid: true, marginLeft: 60, x: {label: null, type: "utc"}, y: {label: "Hodnota nakúpených akcií ($)", zero: true}, color: {...col, legend: true},
        marks: [Plot.line(real.map((_, i) => ({x: date(i), y: c * Math.min(i + 1, T), k: "vložené"})), {x: "x", y: "y", stroke: "k", strokeDasharray: "4,3"}),
                Plot.line(names.flatMap(k => R[k].v.map((y, i) => ({x: date(i), y, k}))), {x: "x", y: "y", stroke: "k", strokeWidth: 2})]
      })}</div>`,
      kpis([{l: "Vložené", v: usd(T * c), s: `100 $ mesačne, ${T} mesiacov`, c: "#9aa5b3"},
            ...names.map((k, i) => ({l: k[0].toUpperCase() + k.slice(1), v: usd(R[k].end), s: `priem. cena ${usd(R[k].avg)} · ${pct(R[k].end / (T * c) - 1)}`, c: col.range[i], best: R[k].end === d3.max(names, q => R[q].end)}))]),
      takeaway(`Cena ${t} bola pod hladkou krivkou ${sk.format(".0f")(100 * below)} % mesiacov, preto skutočná cesta `, html`<b>${R[names[0]].end > R[names[2]].end ? "porazila" : "prehrala s"}</b>`,
               ` krivkou. Od roku ${od} porazila skutočná cesta krivku v ${wins} z ${all.length} akcií.`)
    ];
  });

  // ---------- DCA from the 2000 peak: monthly buying vs the whole sum at once ----------
  const SPX = {"S&P 500 (SPY)": "SPY", "Technológie (XLK)": "XLK"};
  widgets["w-dcax"] = () => mount("w-dcax", {
    i: Inputs.select(Object.keys(SPX), {label: "Index"}),
    y: range([2002, 2026], 1, 2010, "Do roku")
  }, ({i, y}) => {
    if (!window.SP500) return html`<span class="stat">dáta nie sú v tomto súbore</span>`;
    const M = [...monthEnd(window.SP500.d, window.SP500.c[SPX[i]])].filter(([q]) => q >= "2000-03" && +q.slice(0, 4) <= y), T = M.length - 1, c = 100;
    const P = M.map(q => q[1]), date = k => new Date(M[k][0] + "-28");
    let n = 0, top = 0, dd = 0;
    const rows = P.flatMap((p, k) => { if (k < T) n += c / p; top = Math.max(top, p); dd = Math.min(dd, p / top - 1); return [{x: date(k), y: n * p, k: "mesačne 100 $"}, {x: date(k), y: T * c * p / P[0], k: "všetko naraz na začiatku"}, {x: date(k), y: c * Math.min(k + 1, T), k: "vložené mesačne"}]; });
    const dca = n * P[T] / (T * c) - 1, lump = P[T] / P[0] - 1, pct = v => (v >= 0 ? "+" : "") + sk.format(".0f")(100 * v) + " %", usd = v => sk.format(",.0f")(v) + " $";
    const col = {domain: ["mesačne 100 $", "všetko naraz na začiatku", "vložené mesačne"], range: [red, blue, "#9aa5b3"]};
    return [
      html`<div class="row">${plot({width: 570, height: 235, grid: true, x: {label: null, type: "utc"}, y: {label: `${i}: cena (marec 2000 = 100)`, zero: true},
        marks: [Plot.ruleY([100], {stroke: "#111", strokeDasharray: "4,3"}), Plot.line(P.map((p, k) => ({x: date(k), y: 100 * p / P[0]})), {x: "x", y: "y", stroke: blue, strokeWidth: 2})]})}${plot({
        width: 570, height: 235, grid: true, marginLeft: 60, x: {label: null, type: "utc"}, y: {label: "Hodnota ($)", zero: true}, color: {...col, legend: true},
        marks: [Plot.line(rows.filter(q => q.k === "vložené mesačne"), {x: "x", y: "y", stroke: "k", strokeDasharray: "4,3"}), Plot.line(rows.filter(q => q.k !== "vložené mesačne"), {x: "x", y: "y", stroke: "k", strokeWidth: 2})]})}</div>`,
      kpis([{l: "Vložené", v: usd(T * c), s: `marec 2000 až ${y}, ${T} mesiacov`, c: "#9aa5b3"},
            {l: "Všetko naraz na začiatku", v: usd(T * c * (1 + lump)), s: `výnos ${pct(lump)}`, c: blue, best: lump > dca},
            {l: "Mesačne 100 $ (DCA)", v: usd(T * c * (1 + dca)), s: `výnos ${pct(dca)}`, c: red, best: dca > lump},
            {l: "Najväčší prepad ceny", v: sk.format(".0f")(100 * dd) + " %", s: "od vrcholu v marci 2000", c: "#9aa5b3"}]),
      takeaway(`Kto vložil všetko na vrchole, mal po ${sk.format(".0f")(T / 12)} rokoch ${pct(lump)}; kto kupoval každý mesiac, `, html`<b>${pct(dca)}</b>`,
               dca > lump ? ": počas prepadu kúpil veľa akcií lacno." : ": tentoraz bol vklad naraz lepší.")
    ];
  });

  // ---------- when in the month to buy: the same 100 $ every month into the S&P 500 (SPY with dividends) from 2000 ----------
  widgets["w-timing"] = () => mount("w-timing", {}, () => {
    if (!window.SP500) return html`<span class="stat">dáta nie sú v tomto súbore</span>`;
    const S = window.SP500, i0 = S.d.findIndex(d => d >= "2000"), d = S.d.slice(i0), c = S.c.SPY.slice(i0), M = d3.groups(d3.range(d.length), i => d[i].slice(0, 7));
    const last = c.at(-1), v = 100, n = M.length;
    const K = [["Najhorší deň v mesiaci", "kúpa pri najvyššej cene mesiaca", red, ix => v / d3.max(ix, i => c[i])],
               ["Najlepší deň v mesiaci", "kúpa pri najnižšej cene mesiaca", green, ix => v / d3.min(ix, i => c[i])],
               ["Prvý obchodný deň", "kúpa vždy na začiatku mesiaca", blue, ix => v / c[ix[0]]],
               ["Každý deň kúsok", "mesačná suma rozdelená na všetky dni", "#6b4fb3", ix => d3.sum(ix, i => v / ix.length / c[i])]];
    const R = K.map(([l, sub, col, f]) => ({l, sub, col, end: last * d3.sum(M, ([, ix]) => f(ix))})), best = d3.max(R, r => r.end), worst = d3.min(R, r => r.end);
    const usd = x => sk.format(",.0f")(x) + " $", pct = x => (x >= 0 ? "+" : "") + sk.format(",.0f")(100 * x) + " %";
    return [
      plot({width: 1100, height: 190, marginLeft: 190, marginRight: 70, x: {label: "Hodnota na konci ($)", grid: true, zero: true}, y: {label: null, domain: R.map(r => r.l)},
        marks: [Plot.barX(R, {x: "end", y: "l", fill: r => r.col}), Plot.text(R, {x: "end", y: "l", text: r => usd(r.end), dx: 8, textAnchor: "start", fontSize: 14, fontWeight: 700})]}),
      kpis(R.map(r => ({l: r.l, v: usd(r.end), s: `výnos ${pct(r.end / (n * v) - 1)}${r.end === best ? "" : ` · o ${sk.format(".1f")(100 * (1 - r.end / best))} % menej`}`, c: r.col, best: r.end === best}))),
      takeaway(`Vložené ${usd(n * v)} za ${n} mesiacov. Aj kto by každý mesiac trafil najdrahší deň, má len o ${sk.format(".1f")(100 * (1 - worst / best))} % menej než neomylný jasnovidec: `, html`<b>dôležité je investovať pravidelne, nie trafiť deň</b>`, ".")
    ];
  });

  // ---------- missing the best days: 10 000 $ in the S&P 500 (SPY with dividends) from 2000, cash earns nothing on the missed days ----------
  widgets["w-missed"] = () => mount("w-missed", {}, () => {
    if (!window.SP500) return html`<span class="stat">dáta nie sú v tomto súbore</span>`;
    const S = window.SP500, i0 = S.d.findIndex(d => d >= "2000") - 1, c = S.c.SPY.slice(i0), r = d3.range(1, c.length).map(i => c[i] / c[i - 1] - 1);
    const order = d3.range(r.length).sort((a, b) => r[b] - r[a]);
    const N = [0, 5, 10, 20, 30, 50], R = N.map(n => ({n, l: n ? `bez ${n} najlepších dní` : "všetky dni", v: 1e4 * r.reduce((v, x, i) => order.slice(0, n).includes(i) ? v : v * (1 + x), 1)}));
    const both = 1e4 * r.reduce((v, x, i) => order.slice(0, 10).includes(i) || order.slice(-10).includes(i) ? v : v * (1 + x), 1);
    const day = i => S.d[i0 + 1 + i], near = order.slice(0, 10).filter(b => order.slice(-20).some(w => Math.abs(new Date(day(b)) - new Date(day(w))) <= 14 * 864e5)).length;
    const usd = x => sk.format(",.0f")(x) + " $", col = n => n === 0 ? blue : n <= 10 ? "#e8798f" : red;
    return [
      plot({width: 1100, height: 205, marginLeft: 190, marginRight: 80, x: {label: "Hodnota 10 000 $ v októbri 2026 ($)", grid: true, zero: true}, y: {label: null, domain: R.map(q => q.l)},
        marks: [Plot.barX(R, {x: "v", y: "l", fill: q => col(q.n)}), Plot.ruleX([1e4], {stroke: "#111", strokeDasharray: "4,3"}), Plot.text(R, {x: "v", y: "l", text: q => usd(q.v), dx: 8, textAnchor: "start", fontSize: 14, fontWeight: 700})]}),
      kpis([{l: "Všetky dni", v: usd(R[0].v), s: `${r.length} obchodných dní`, c: blue, best: true},
            {l: "Bez 10 najlepších dní", v: usd(R[2].v), s: `o ${sk.format(".0f")(100 * (1 - R[2].v / R[0].v))} % menej`, c: "#e8798f"},
            {l: "Bez 30 najlepších dní", v: usd(R[4].v), s: `o ${sk.format(".0f")(100 * (1 - R[4].v / R[0].v))} % menej`, c: red},
            {l: "Bez 10 najlepších aj 10 najhorších", v: usd(both), s: "20 dní mimo trhu", c: "#9aa5b3"}]),
      takeaway(`${near} z 10 najlepších dní prišlo do dvoch týždňov od niektorého z 20 najhorších: `, html`<b>kto utečie pred poklesom, zvyčajne zmešká aj odraz</b>`, ".")
    ];
  });

  // ---------- start early or late: Anna 100 €/month from 20 to 30, Boris 100 €/month from 30 to 65; the same assumed return ----------
  widgets["w-early"] = () => mount("w-early", {r: range([2, 10], 0.5, 7, "Predpokladaný výnos (% p. a.)")}, ({r}) => {
    const m = Math.pow(1 + r / 100, 1 / 12) - 1, path = (a, b) => { let x = 0, put = 0; const out = []; for (let k = 20 * 12; k <= 65 * 12; k++) { out.push({age: k / 12, v: x}); x *= 1 + m; if (k >= a * 12 && k < b * 12) { x += 100; put += 100; } } return {out, end: x, put}; };
    const A = path(20, 30), B = path(30, 65), eur = x => sk.format(",.0f")(x) + " €", win = A.end > B.end;
    const rows = [...A.out.map(q => ({...q, k: "Anna: 20 až 30 rokov"})), ...B.out.map(q => ({...q, k: "Boris: 30 až 65 rokov"}))];
    return [
      plot({width: 1100, height: 215, grid: true, marginLeft: 64, x: {label: "Vek"}, y: {label: "Hodnota (€)"}, color: {legend: true, domain: ["Anna: 20 až 30 rokov", "Boris: 30 až 65 rokov"], range: [red, blue]},
        marks: [Plot.ruleX([30], {stroke: "#9aa5b3", strokeDasharray: "4,3"}), Plot.line(rows, {x: "age", y: "v", stroke: "k", strokeWidth: 2.5})]}),
      kpis([{l: "Anna vložila", v: eur(A.put), s: "10 rokov po 100 €", c: red}, {l: "Anna má v 65", v: eur(A.end), s: `${sk.format(".1f")(A.end / A.put)}-násobok vkladu`, c: red, best: win},
            {l: "Boris vložil", v: eur(B.put), s: "35 rokov po 100 €", c: blue}, {l: "Boris má v 65", v: eur(B.end), s: `${sk.format(".1f")(B.end / B.put)}-násobok vkladu`, c: blue, best: !win}]),
      takeaway(win ? "Anna vložila 3,5-krát menej a má viac: " : "Pri tomto výnose Boris dobehne Annu, ale vložil 3,5-krát viac: ", html`<b>rozhoduje, ako dlho peniaze rastú</b>`, ". Výnos je predpoklad, nie predpoveď.")
    ];
  });

  // ---------- a thousand random rules: in or out of the S&P 500 by a coin with memory; the best of the past is chosen, then tested ----------
  widgets["w-random"] = () => mount("w-random", {N: Inputs.select([10, 100, 1000], {label: "Počet pravidiel", value: 1000})}, ({N}) => {
    if (!window.SP500) return html`<span class="stat">dáta nie sú v tomto súbore</span>`;
    const S = window.SP500, i0 = S.d.findIndex(d => d >= "2000") - 1, d = S.d.slice(i0 + 1), c = S.c.SPY.slice(i0), r = d3.range(1, c.length).map(i => c[i] / c[i - 1] - 1);
    const cut = d.findIndex(x => x >= "2013"), yrs = (a, b) => (b - a) / 252, cagr = (v, a, b) => Math.pow(v, 1 / yrs(a, b)) - 1;
    const g = mulberry32(2026), rules = d3.range(N).map(() => {
      let on = g() < 0.5, va = 1, vb = 1;
      for (let t = 0; t < r.length; t++) { if (g() < 0.05) { on = !on; if (t < cut) va *= 0.999; else vb *= 0.999; } if (on) { if (t < cut) va *= 1 + r[t]; else vb *= 1 + r[t]; } }
      return {a: cagr(va, 0, cut), b: cagr(vb, cut, r.length)};
    });
    const best = rules.reduce((p, q) => q.a > p.a ? q : p), bh = {a: cagr(r.slice(0, cut).reduce((v, x) => v * (1 + x), 1), 0, cut), b: cagr(r.slice(cut).reduce((v, x) => v * (1 + x), 1), cut, r.length)};
    const pct = v => (v >= 0 ? "+" : "") + sk.format(".1f")(100 * v) + " %", rank = rules.filter(q => q.b > best.b).length + 1;
    return [
      plot({width: 1100, height: 225, grid: true, x: {label: "Výnos p. a. na minulosti 2000–2012 (%)", tickFormat: v => sk.format(".0f")(100 * v)}, y: {label: "Výnos p. a. v teste 2013–2026 (%)", tickFormat: v => sk.format(".0f")(100 * v)},
        marks: [Plot.dot(rules, {x: "a", y: "b", r: 2.5, fill: "#8fb3d6", fillOpacity: 0.7}), Plot.dot([best], {x: "a", y: "b", r: 8, fill: red}), Plot.dot([bh], {x: "a", y: "b", r: 8, fill: blue}),
                Plot.text([{...best, l: "najlepšie na minulosti"}], {x: "a", y: "b", text: "l", dx: -12, textAnchor: "end", fontSize: 14, fontWeight: 700, fill: red, stroke: "white", strokeWidth: 4, paintOrder: "stroke"}),
                Plot.text([{...bh, l: "kúp a drž"}], {x: "a", y: "b", text: "l", dy: -14, fontSize: 14, fontWeight: 700, fill: blue, stroke: "white", strokeWidth: 4, paintOrder: "stroke"})]}),
      kpis([{l: "Najlepšie pravidlo: minulosť", v: pct(best.a), s: `najlepšie z ${N} náhodných`, c: red},
            {l: "To isté pravidlo: test", v: pct(best.b), s: `${rank}. z ${N} v teste`, c: red},
            {l: "Kúp a drž: minulosť / test", v: `${pct(bh.a)} / ${pct(bh.b)}`, s: "S&P 500 s dividendami", c: blue},
            {l: "Medián pravidiel v teste", v: pct(d3.median(rules, q => q.b)), s: "1 000 pravidiel", c: "#9aa5b3"}]),
      takeaway(`Každé pravidlo je hod mincou s pamäťou, bez akejkoľvek informácie o trhu. Medzi ${N} pokusmi sa vždy nájde „génius“: `, html`<b>čím viac pokusov, tým krajší backtest a tým menej znamená</b>`, ".")
    ];
  });

  // ---------- price from supply and demand: linear curves Q_D = a - b P, Q_S = c + d P; a demand shift moves the price by Δa / (b + d) ----------
  widgets["w-sd"] = () => mount("w-sd", {
    da: range([-30, 30], 1, 15, "Posun dopytu Δa (kusy)"),
    d: range([0, 3], 0.25, 1, "Pružnosť ponuky d")
  }, ({da, d}) => {
    const a = 100, b = 2, c = d === 0 ? 40 : 40 - 30 * d, eq = (aa) => d === 0 ? {P: (aa - 40) / b, Q: 40} : {P: (aa - c) / (b + d), Q: c + d * (aa - c) / (b + d)};
    const E0 = eq(a), E1 = eq(a + da), Ps = d3.range(0, 50.01, 0.5);
    const line = (f, k) => Ps.map(P => ({P, Q: f(P), k})).filter(q => q.Q >= 0 && q.Q <= 110);
    const rows = [...line(P => a - b * P, "dopyt pred správou"), ...line(P => a + da - b * P, "dopyt po správe")];
    const sup = d === 0 ? [{P: 0, Q: 40, k: "ponuka"}, {P: 50, Q: 40, k: "ponuka"}] : line(P => c + d * P, "ponuka");
    const col = {domain: ["dopyt pred správou", "dopyt po správe", "ponuka"], range: ["#9aa5b3", blue, red]};
    const f1 = v => sk.format(".1f")(v);
    return [
      plot({width: 1100, height: 250, grid: true, x: {label: "Množstvo Q (kusy)", domain: [0, 110]}, y: {label: "Cena P (€)", domain: [0, 50]}, color: {...col, legend: true},
        marks: [Plot.line(rows.filter(q => q.k === "dopyt pred správou"), {x: "Q", y: "P", stroke: "k", strokeWidth: 2.5, strokeDasharray: "5,4"}),
                Plot.line([...rows.filter(q => q.k !== "dopyt pred správou"), ...sup], {x: "Q", y: "P", stroke: "k", strokeWidth: 2.5}),
                Plot.dot([{...E0, f: "#9aa5b3"}, {...E1, f: blue}], {x: "Q", y: "P", r: 7, fill: "f"}),
                Plot.text([E1], {x: "Q", y: "P", text: q => `nová cena ${f1(q.P)} €`, dx: 12, textAnchor: "start", fontSize: 15, fontWeight: 700, fill: blue, stroke: "white", strokeWidth: 4, paintOrder: "stroke"})]}),
      kpis([{l: "Cena pred správou", v: f1(E0.P) + " €", s: `predá sa ${f1(E0.Q)} kusov`, c: "#9aa5b3"},
            {l: "Cena po správe", v: f1(E1.P) + " €", s: `predá sa ${f1(E1.Q)} kusov`, c: blue},
            {l: "Zmena ceny", v: (E1.P >= E0.P ? "+" : "") + sk.format(".0f")(100 * (E1.P / E0.P - 1)) + " %", s: `Δa / (b + d) = ${da} / ${f1(b + d)}`, c: red, best: true}]),
      takeaway(d === 0 ? "Ponuka je pevná: " : "Ponuka sa prispôsobí, časť zmeny dopytu pohltí množstvo. ", html`<b>${d === 0 ? "celá zmena dopytu sa prejaví len v cene" : "čím menej pružná ponuka, tým viac sa hýbe cena"}</b>`, ".")
    ];
  });

  // ---------- order book: limit orders wait, a market buy takes the cheapest asks and moves the last price ----------
  widgets["w-book"] = () => mount("w-book", {
    q: range([0, 3000], 100, 900, "Trhový nákup (akcie)")
  }, ({q}) => {
    const asks = [[100.05, 300], [100.10, 400], [100.20, 500], [100.35, 600], [100.55, 800], [100.80, 1000]], bids = [[99.95, 350], [99.90, 450], [99.80, 500], [99.65, 700], [99.45, 900], [99.20, 1000]];
    let left = q, cost = 0, last = asks[0][0];
    const taken = asks.map(([p, n]) => { const t = Math.min(left, n); left -= t; cost += t * p; if (t > 0) last = p; return t; });
    const done = q - left, avg = done ? cost / done : asks[0][0], mid = (asks[0][0] + bids[0][0]) / 2;
    const rows = [...bids.map(([p, n]) => ({p: p.toFixed(2), n, k: "kupujúci čakajú (bid)"})),
                  ...asks.map(([p, n], i) => ({p: p.toFixed(2), n: n - taken[i], k: "predávajúci čakajú (ask)"})),
                  ...asks.map(([p], i) => ({p: p.toFixed(2), n: taken[i], k: "zobral váš nákup"}))];
    const P = [...bids.map(b => b[0]).reverse(), ...asks.map(a => a[0])].map(p => p.toFixed(2));
    const f2 = v => sk.format(".2f")(v) + " €";
    return [
      plot({width: 1100, height: 240, grid: true, x: {label: "Cena (€)", domain: P, type: "band", padding: 0.15}, y: {label: "Počet akcií v knihe"},
        color: {legend: true, domain: ["kupujúci čakajú (bid)", "predávajúci čakajú (ask)", "zobral váš nákup"], range: [blue, "#f4a3b8", red]},
        marks: [Plot.barY(rows, {x: "p", y: "n", fill: "k"}), Plot.ruleY([0])]}),
      kpis([{l: "Najlepšia ponuka predať / kúpiť", v: `${f2(asks[0][0])} / ${f2(bids[0][0])}`, s: `spread ${f2(asks[0][0] - bids[0][0])}`, c: blue},
            {l: "Priemerná cena nákupu", v: done ? f2(avg) : "—", s: `${sk.format(",")(done)} akcií kúpených`, c: red},
            {l: "Posledný obchod = nová cena", v: f2(last), s: `${(last >= mid ? "+" : "") + sk.format(".2f")(100 * (last / mid - 1))} % od stredu ${f2(mid)}`, c: red, best: true}]),
      takeaway("Cena je cena posledného obchodu: ", html`<b>veľký nákup vyčerpá lacné ponuky a cena stúpne</b>`, ", hoci sa o firme nič nové nedozvedel nikto.")
    ];
  });

  // ---------- bitcoin, gold and the S&P 500 from the first bitcoin price in the data: growth and drawdowns ----------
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

  // ---------- N independent stocks with the same mean and variance: the mean of an equal-weight portfolio stays, its volatility falls as σ/√N ----------
  // ---------- quiz: which chart is the real S&P 500? the other three use the same daily changes in a random order ----------
  widgets["w-rw"] = () => mount("w-rw", {}, () => {
    const D = window.SP500.d, P = window.SP500.c.SPY, r = d3.range(1, P.length).map(i => Math.log(P[i] / P[i - 1]));
    const shuffle = (a, g) => { const b = a.slice(); for (let i = b.length - 1; i > 0; i--) { const j = Math.floor(g() * (i + 1)); [b[i], b[j]] = [b[j], b[i]]; } return b; };
    const g = mulberry32(21), REAL = 2, order = [0, 1, 2, 3].map(k => k === REAL ? r : shuffle(r, g));
    const path = x => { let v = 100; return [100, ...x.map(d => v *= Math.exp(d))]; };
    const dd = v => { let hi = -Infinity, m = 0; for (const x of v) { hi = Math.max(hi, x); m = Math.min(m, x / hi - 1); } return m; };
    const ac = x => { const a = x.map(Math.abs), m = d3.mean(a), s2 = d3.sum(a, v => (v - m) ** 2); return d3.sum(d3.range(1, a.length), i => (a[i] - m) * (a[i - 1] - m)) / s2; };
    const pct = v => sk.format(".0f")(100 * v) + " %", ys = order.map(path), lo = d3.min(ys.flat()), hi = d3.max(ys.flat());
    const span = `${D[0].slice(0, 4)}–${D[D.length - 1].slice(0, 4)}`;
    const panels = ys.map((v, k) => html`<div class=${"rw-p" + (k === REAL ? " real" : "")}><span class="rw-n">${"ABCD"[k]}</span>${plot({width: 600, height: 200, marginLeft: 8, marginRight: 8, marginTop: 8, marginBottom: 8,
        x: {axis: null}, y: {axis: null, type: "log", domain: [lo, hi]}, marks: [Plot.line(v.map((y, i) => ({i, y})), {x: "i", y: "y", stroke: blue, strokeWidth: 1.4})]})}
      <div class="rw-lab"><b>${k === REAL ? `S&P 500 (SPY), ${span}` : "tie isté dni, náhodné poradie"}</b> · prepad ${pct(dd(v))}</div></div>`);
    const acs = order.map(ac);
    return [html`<div class="rw-grid">${panels}</div>`,
      html`<div class="rw-lab rw-kpis">${kpis([{l: "Zhluky volatility, skutočný (C)", v: sk.format(".2f")(acs[REAL]), s: "korelácia |rₜ| a |rₜ₋₁|", c: red},
        {l: "Náhodné poradie (A, B, D)", v: [0, 1, 3].map(k => sk.format(".2f")(acs[k])).join(" / "), s: "korelácia |rₜ| a |rₜ₋₁|", c: "#9aa5b3"},
        {l: "Koniec všetkých štyroch", v: sk.format(",.0f")(ys[0][ys[0].length - 1]) + " $", s: `zo 100 $, ${r.length} obchodných dní`, c: blue}])}</div>`];
  });

  widgets["w-indep"] = () => mount("w-indep", {
    N: range([1, 50], 1, 1, "Počet akcií N"),
    seed: range([1, 30], 1, 4, "Iné náhodné čísla")
  }, ({N, seed}) => {
    const mu = 0.08, sg = 0.30, Y = 20, M = Y * 12, m = mu / 12, sm = sg / Math.sqrt(12), g = mulberry32(seed), K = 50;
    const R = d3.range(K).map(() => d3.range(M).map(() => m + sm * randn(g)));                          // monthly returns of 50 stocks
    const P = d3.range(M).map(t => d3.mean(R.slice(0, N), r => r[t]));                                   // equal weights, rebalanced monthly
    const path = r => { let v = 100; return [{t: 0, v}, ...r.map((x, t) => ({t: (t + 1) / 12, v: v *= 1 + x}))]; };
    const rows = [...R.slice(0, N).flatMap((r, i) => path(r).map(q => ({...q, k: "akcia " + i}))), ...path(P).map(q => ({...q, k: "portfólio"}))];
    const yearly = d3.range(Y).map(y => P.slice(12 * y, 12 * y + 12).reduce((v, x) => v * (1 + x), 1) - 1);
    const pct = v => sk.format(".1f")(100 * v) + " %", curve = d3.range(1, 51).map(n => ({n, vol: 100 * sg / Math.sqrt(n), mean: 100 * mu}));
    return [
      html`<div class="row">${plot({width: 600, height: 250, grid: true, x: {label: "Roky"}, y: {label: "Hodnota 100 € (log)", type: "log"},
        marks: [Plot.line(rows.filter(q => q.k !== "portfólio"), {x: "t", y: "v", z: "k", stroke: "#9fb6cf", strokeWidth: 1, strokeOpacity: 0.7}),
                Plot.line(rows.filter(q => q.k === "portfólio"), {x: "t", y: "v", stroke: red, strokeWidth: 3})]})}${plot({
        width: 520, height: 250, grid: true, x: {label: "Počet akcií N"}, y: {label: "% ročne", domain: [0, 32]}, color: {legend: true, domain: ["priemerný výnos", "volatilita σ/√N"], range: [blue, red]},
        marks: [Plot.line(curve, {x: "n", y: "mean", stroke: () => "priemerný výnos", strokeWidth: 2.5}), Plot.line(curve, {x: "n", y: "vol", stroke: () => "volatilita σ/√N", strokeWidth: 2.5}),
                Plot.dot([{n: N, vol: 100 * sg / Math.sqrt(N)}], {x: "n", y: "vol", r: 7, fill: red}), Plot.dot([{n: N, mean: 100 * mu}], {x: "n", y: "mean", r: 7, fill: blue})]})}</div>`,
      kpis([{l: "Očakávaný výnos portfólia", v: pct(mu), s: "rovnaký pri každom N", c: blue},
            {l: "Volatilita portfólia", v: pct(sg / Math.sqrt(N)), s: `30 % / √${N}`, c: red},
            {l: "Najhorší rok v simulácii", v: pct(d3.min(yearly)), s: `${Y} rokov, ${N} ${N === 1 ? "akcia" : N < 5 ? "akcie" : "akcií"}`, c: "#9aa5b3"}]),
      takeaway("Červená čiara je portfólio, sivé sú jednotlivé akcie. Pri nulovej korelácii sa ich náhodné výkyvy navzájom rušia: ", html`<b>výnos ostáva, kolísanie klesá</b>`, ".")
    ];
  });

  // ---------- LP: maximise expected return on the simplex; the optimum is a vertex = one stock (with a cap: greedy fill) ----------
  widgets["w-lp"] = () => mount("w-lp", {
    a: range([0, 15], 0.5, 5, "μ A (%)"), b: range([0, 15], 0.5, 10, "μ B (%)"), c: range([0, 15], 0.5, 12.5, "μ C (%)"), d: range([0, 15], 0.5, 7.5, "μ D (%)"),
    cap: range([25, 100], 5, 100, "Max. váha jednej akcie (%)")
  }, ({a, b, c, d, cap}) => {
    const names = ["A", "B", "C", "D"], mu = [a, b, c, d], sd = [12.7, 19.0, 28.6, 15.9];
    const K = [[1, 0.3, 0.2, 0.1], [0.3, 1, 0.4, 0.2], [0.2, 0.4, 1, 0.3], [0.1, 0.2, 0.3, 1]];
    const w = [0, 0, 0, 0]; let left = 1;
    for (const i of d3.range(4).sort((x, y) => mu[y] - mu[x])) { const t = Math.min(cap / 100, left); w[i] = t; left -= t; }   // LP optimum: fill the best stocks up to the cap
    const ret = d3.sum(w, (x, i) => x * mu[i]), vol = Math.sqrt(d3.sum(d3.range(4), i => d3.sum(d3.range(4), j => w[i] * w[j] * sd[i] * sd[j] * K[i][j])));
    const held = w.filter(x => x > 1e-9).length, f1 = v => sk.format(".1f")(v) + " %";
    return [
      plot({width: 1100, height: 165, grid: true, x: {label: null, domain: names, type: "band", padding: 0.35}, y: {label: "Váha (%)", domain: [0, 100]},
        marks: [Plot.barY(names.map((n, i) => ({n, w: 100 * w[i]})), {x: "n", y: "w", fill: q => q.w > 0 ? red : "#c9d1db"}), Plot.text(names.map((n, i) => ({n, w: 100 * w[i], m: mu[i]})), {x: "n", y: "w", text: q => `${sk.format(".0f")(q.w)} % (μ ${sk.format(".1f")(q.m)} %)`, dy: -10, fontSize: 14, fontWeight: 700})]}),
      kpis([{l: "Akcií v portfóliu", v: String(held), s: cap === 100 ? "bez limitu" : `limit ${cap} % na akciu`, c: red, best: held === 1},
            {l: "Očakávaný výnos", v: f1(ret), s: "μᵀw", c: blue},
            {l: "Volatilita", v: f1(vol), s: "volatilita portfólia", c: "#9aa5b3"}]),
      takeaway("Lineárna funkcia má na simplexe maximum vo vrchole: ", html`<b>celé peniaze idú do akcie s najvyšším μ</b>`, ". Až limit váhy alebo rozptyl v cieli (Markowitz) vynútia viac akcií.")
    ];
  });

  // ---------- how each portfolio method splits money among the model stocks A-D (true parameters of the slide "Výnos a volatilita") ----------
  // every long-only portfolio on a grid of the simplex (step 1 % or 5 %); a method picks the best one by its own criterion
  const AD = {n: ["A", "B", "C", "D"], mu: [5.04, 10.08, 12.6, 7.56], sd: [12.7, 19.05, 28.58, 15.87],
    K: [[1, 0.3, 0.2, 0.1], [0.3, 1, 0.4, 0.2], [0.2, 0.4, 1, 0.3], [0.1, 0.2, 0.3, 1]]};
  const adCov = (m = 1) => AD.K.map((r, i) => r.map((k, j) => AD.sd[i] * AD.sd[j] * (i === j ? 1 : Math.min(0.95, k * m))));
  const adRet = w => d3.sum(w, (x, i) => x * AD.mu[i]);
  const adVar = (w, S) => d3.sum(w, (x, i) => d3.sum(w, (y, j) => x * y * S[i][j]));
  const adGrid = step => { const N = Math.round(1 / step), out = []; for (let a = 0; a <= N; a++) for (let b = 0; b <= N - a; b++) for (let c = 0; c <= N - a - b; c++) out.push([a, b, c, N - a - b - c].map(x => x / N)); return out; };
  const AD_G1 = adGrid(0.01), AD_G5 = adGrid(0.05);
  const adBest = (G, score) => { let best = null, bs = Infinity; for (const w of G) { const v = score(w); if (v < bs) { bs = v; best = w; } } return best; };
  const adScen = (() => { let cache = null; return () => {                       // 756 daily scenarios from the true parameters (Cholesky)
    if (cache) return cache;
    const C = AD.K.map(r => r.slice()), L = C.map(() => [0, 0, 0, 0]);
    for (let i = 0; i < 4; i++) for (let j = 0; j <= i; j++) { let sum = C[i][j]; for (let k = 0; k < j; k++) sum -= L[i][k] * L[j][k]; L[i][j] = i === j ? Math.sqrt(sum) : sum / L[j][j]; }
    const g = mulberry32(7);
    cache = d3.range(756).map(() => { const z = d3.range(4).map(() => randn(g)); return d3.range(4).map(i => AD.mu[i] / 100 / 252 + AD.sd[i] / 100 / Math.sqrt(252) * d3.sum(d3.range(i + 1), k => L[i][k] * z[k])); });
    return cache; }; })();
  const adView = (w, extra, note, cmp, cards) => {                                         // bars of the weights, cards, one sentence
    const S = adCov(), f1 = v => sk.format(".1f")(v) + " %", held = w.filter(x => x > 0.005).length;
    const rows = cmp ? cmp.flatMap(([m, ww]) => AD.n.map((n, i) => ({n, m, w: 100 * ww[i]}))) : AD.n.map((n, i) => ({n, m: "váha", w: 100 * w[i]}));
    const chart = cmp
      ? plot({width: 1100, height: 105, grid: true, fx: {label: null}, x: {axis: null}, y: {label: "Váha (%)", domain: [0, 100]}, color: {legend: true, domain: cmp.map(c => c[0]), range: [red, blue, "#9aa5b3", "#6b4fb3"]},
          marks: [Plot.barY(rows, {fx: "n", x: "m", y: "w", fill: "m"})]})
      : plot({width: 1100, height: 120, grid: true, x: {label: null, domain: AD.n, type: "band", padding: 0.35}, y: {label: "Váha (%)", domain: [0, 100]},
          marks: [Plot.barY(rows, {x: "n", y: "w", fill: q => q.w > 0.5 ? red : "#c9d1db"}), Plot.text(rows, {x: "n", y: "w", text: q => `${sk.format(".0f")(q.w)} %`, dy: -9, fontSize: 14, fontWeight: 700})]});
    return [chart, cards ? kpis(cards) : kpis([{l: "Akcií v portfóliu", v: String(held), s: "A, B, C, D: μ 5 / 10 / 12,6 / 7,6 %, σ 13 / 19 / 29 / 16 %", c: red},
      {l: "Očakávaný výnos", v: f1(adRet(w)), s: "pri skutočných μ", c: blue}, {l: "Volatilita", v: f1(Math.sqrt(adVar(w, S))), s: "pri skutočnej Σ", c: "#9aa5b3"}, ...extra]), takeaway(...note)];
  };
  widgets["w-al-mark"] = () => mount("w-al-mark", {r: range([5, 12.5], 0.5, 9, "Cieľový výnos r_min (%)")}, ({r}) => {
    const S = adCov(), w = adBest(AD_G1, w => adRet(w) >= r - 1e-9 ? adVar(w, S) : Infinity);
    return adView(w, [], ["Najmenší rozptyl pri výnose aspoň r_min: ", html`<b>čím vyšší cieľ, tým viac rizikovej akcie C</b>`, "; pri 12,6 % zostane len C."]);
  });
  widgets["w-al-minv"] = () => mount("w-al-minv", {m: range([0, 2], 0.1, 1, "Násobok korelácií")}, ({m}) => {
    const S = adCov(m), w = adBest(AD_G1, w => adVar(w, S));
    return adView(w, [], ["Bez ohľadu na výnos: ", html`<b>najviac dostane najpokojnejšia akcia A</b>`, "; čím vyššie korelácie, tým menej pomáha mať ich viac."]);
  });
  widgets["w-al-shrp"] = () => mount("w-al-shrp", {rf: range([0, 8], 0.25, 2, "Bezriziková sadzba r_f (%)")}, ({rf}) => {
    const S = adCov(), w = adBest(AD_G1, w => -(adRet(w) - rf) / Math.sqrt(adVar(w, S)));
    return adView(w, [{l: "Sharpe", v: sk.format(".2f")((adRet(w) - rf) / Math.sqrt(adVar(w, S))), s: `(μ − ${sk.format(".2f")(rf)} %) / σ`, c: red}],
      ["Najlepší pomer výnosu nad r_f k riziku: ", html`<b>vyššia r_f posúva váhy k výnosnejším akciám</b>`, "."]);
  });
  widgets["w-al-aver"] = () => mount("w-al-aver", {l: range([0.5, 20], 0.5, 4, "Averzia k riziku λ")}, ({l}) => {
    const S = adCov(), w = adBest(AD_G1, w => -(adRet(w) / 100 - l / 2 * adVar(w, S) / 1e4));
    return adView(w, [], ["Malé λ: investor chce výnos, ", html`<b>veľké λ: utečie k najmenšiemu riziku</b>`, "."]);
  });
  widgets["w-al-shrk"] = () => mount("w-al-shrk", {d: range([0, 1], 0.05, 0, "Zmrštenie δ"), seed: range([1, 30], 1, 3, "Iných 60 dní")}, ({d, seed}) => {
    const g = mulberry32(100 + seed), Sc = adScen(), T = 60, X = d3.range(T).map(() => Sc[Math.floor(g() * Sc.length)]);
    const m = d3.range(4).map(i => d3.mean(X, x => x[i])), Sh = d3.range(4).map(i => d3.range(4).map(j => 252 * 1e4 * d3.sum(X, x => (x[i] - m[i]) * (x[j] - m[j])) / (T - 1)));
    const avg = d3.mean(d3.range(4), i => Sh[i][i]), Sd = Sh.map((r, i) => r.map((v, j) => (1 - d) * v + (i === j ? d * avg : 0)));
    const w = adBest(AD_G1, w => adVar(w, Sd)), wt = adBest(AD_G1, w => adVar(w, adCov())), S = adCov();
    return adView(w, [], ["Min. rozptyl z odhadu z 60 dní; ", html`<b>zmrštenie δ tlmí chybu odhadu a váhy sa priblížia k pravým</b>`, "."], [["z odhadu Σ̂_δ", w], ["so skutočnou Σ", wt]],
      [{l: "Skutočná volatilita portfólia z odhadu", v: sk.format(".1f")(Math.sqrt(adVar(w, S))) + " %", s: `δ = ${sk.format(".2f")(d)}`, c: red}, {l: "Najlepšie možné (skutočná Σ)", v: sk.format(".1f")(Math.sqrt(adVar(wt, S))) + " %", s: "min. rozptyl so skutočnou Σ", c: blue}]);
  });
  widgets["w-al-mad"] = () => mount("w-al-mad", {r: range([5, 12.5], 0.5, 8, "Cieľový výnos r_min (%)")}, ({r}) => {
    const Sc = adScen(), w = adBest(AD_G5, w => { if (adRet(w) < r - 1e-9) return Infinity; const x = Sc.map(s => d3.sum(s, (v, i) => v * w[i])), mm = d3.mean(x); return d3.mean(x, v => Math.abs(v - mm)); });
    return adView(w, [], ["LP so scenármi (mriežka po 5 %): ", html`<b>priemerná absolútna odchýlka vyberie podobné váhy ako rozptyl</b>`, ", ale bez matice Σ."]);
  });
  widgets["w-al-cvar"] = () => mount("w-al-cvar", {a: range([90, 99], 1, 95, "Hladina α (%)"), r: range([5, 12.5], 0.5, 8, "Cieľový výnos r_min (%)")}, ({a, r}) => {
    const Sc = adScen(), k = Math.max(1, Math.round((1 - a / 100) * Sc.length));
    const cv = w => { const x = Sc.map(s => d3.sum(s, (v, i) => v * w[i])).sort((p, q) => p - q); return -d3.mean(x.slice(0, k)); };
    const w = adBest(AD_G5, w => adRet(w) >= r - 1e-9 ? cv(w) : Infinity);
    return adView(w, [{l: `CVaR ${a} % (denný)`, v: sk.format(".2f")(100 * cv(w)) + " %", s: `priemer ${k} najhorších dní z 756`, c: red}],
      ["Minimalizuje priemer najhorších dní: ", html`<b>chráni pred chvostom, nie pred bežným kolísaním</b>`, "."]);
  });
  widgets["w-al-nomu"] = () => mount("w-al-nomu", {}, () => {
    const S = adCov(), eq = [0.25, 0.25, 0.25, 0.25], iv = AD.sd.map(x => 1 / x), ivw = iv.map(x => x / d3.sum(iv));
    let rp = eq.slice(); for (let it = 0; it < 200; it++) { const Sw = S.map(r => d3.sum(r, (v, j) => v * rp[j])); rp = rp.map((x, i) => Math.sqrt(x / Sw[i])); const t = d3.sum(rp); rp = rp.map(x => x / t); }
    const mv = adBest(AD_G1, w => adVar(w, S)), vol = w => sk.format(".1f")(Math.sqrt(adVar(w, S))) + " %";
    return adView(rp, [], ["Žiadna metóda nepotrebuje μ: ", html`<b>váhy sú pokojné, lebo Σ sa odhaduje oveľa lepšie než μ</b>`, "."], [["1/N", eq], ["inverzná volatilita", ivw], ["risk parity", rp], ["min. rozptyl", mv]],
      [["1/N", eq, red], ["Inverzná volatilita", ivw, blue], ["Risk parity", rp, "#9aa5b3"], ["Min. rozptyl", mv, "#6b4fb3"]].map(([l, ww, c]) => ({l, v: vol(ww), s: "volatilita", c})));
  });

  // ---------- beta of the 18 stocks against the S&P 500 (SPY with dividends), monthly ----------
  widgets["w-beta"] = () => mount("w-beta", {
    t: Inputs.select(DATA && DATA.all ? Object.keys(DATA.all.c) : [], {label: "Akcia", value: "AAPL"})
  }, ({t}) => {
    if (!DATA || !DATA.all || !window.SP500) return html`<span class="stat">skutočné dáta nie sú v tomto súbore</span>`;
    const M = monthEnd(window.SP500.d, window.SP500.c.SPY), ret = m => { const k = [...m.keys()]; return new Map(k.slice(1).map((q, i) => [q, m.get(q) / m.get(k[i]) - 1])); };
    const rm = ret(M), fit = name => {
      const rs = ret(monthEnd(DATA.all.d, DATA.all.c[name])), P = [...rs].filter(([q]) => rm.has(q)).map(([q, y]) => ({q, x: rm.get(q), y}));
      const mx = d3.mean(P, p => p.x), my = d3.mean(P, p => p.y), b = d3.sum(P, p => (p.x - mx) * (p.y - my)) / d3.sum(P, p => (p.x - mx) ** 2), a = my - b * mx;
      const r2 = 1 - d3.sum(P, p => (p.y - a - b * p.x) ** 2) / d3.sum(P, p => (p.y - my) ** 2);
      return {name, P, b, a, r2};
    };
    const all = Object.keys(DATA.all.c).map(fit).sort((u, v) => v.b - u.b), F = all.find(f => f.name === t), xs = d3.extent(F.P, p => p.x);
    return [
      html`<div class="row">${plot({width: 560, height: 260, grid: true, x: {label: "Mesačný výnos S&P 500 (%)"}, y: {label: `Mesačný výnos ${t} (%)`}, marks: [
        Plot.ruleX([0]), Plot.ruleY([0]), Plot.dot(F.P, {x: p => 100 * p.x, y: p => 100 * p.y, r: 2.5, fill: blue, fillOpacity: 0.55}),
        Plot.line(xs.map(x => ({x: 100 * x, y: 100 * (F.a + F.b * x)})), {x: "x", y: "y", stroke: red, strokeWidth: 2.5})]})}${plot({
        width: 560, height: 260, grid: true, marginLeft: 52, x: {label: "Beta β", zero: true}, y: {label: null, domain: all.map(f => f.name)}, marks: [
        Plot.barX(all, {x: "b", y: "name", fill: f => f.name === t ? red : "#8fb3d6"}), Plot.ruleX([1], {stroke: "#111", strokeDasharray: "4,3"})]})}</div>`,
      html`<div>${stat("β:", sk.format(".2f")(F.b))}${stat("α p.a.:", sk.format(".1f")(1200 * F.a) + " %")}${stat("R² (podiel trhového rizika):", sk.format(".0f")(100 * F.r2) + " %")}${stat("Mesiace:", F.P.length)}</div>`
    ];
  });

  // ---------- variance bands ----------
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

  // ---------- moving averages ----------
  widgets["w-ma"] = () => mount("w-ma", {
    ...(DATA && DATA.all ? {src: Inputs.select([...Object.keys(DATA.all.c), SYN], {label: "Akcia", value: "INTC"})} : {}),
    od: range([2007, 2025], 1, 2020, "Od roku (skutočné)"),
    typ: Inputs.select(["SMA", "EMA", "kĺzavý medián"], {label: "Typ"}),
    fast: range([3, 100], 1, 50, "Rýchly"),
    slow: range([10, 250], 1, 200, "Pomalý"),
    seed: range([1, 60], 1, 23, "Seed (syntetické)")
  }, ({src, od, typ, fast, slow, seed}) => {
    const real = DATA && DATA.all && src !== SYN;
    const all = real ? DATA.all.c[src] : priceSeries(seed, 500, 0.0003, 0.017).map(d => d.p);
    const f = smooth(all, fast, typ), sl = smooth(all, slow, typ);
    const first = real ? Math.max(0, DATA.all.d.findIndex(d => +d.slice(0, 4) >= od)) : 0;
    const ib = real ? ib01Returns(DATA.all.d) : null;
    let eqS = 100, eqB = 100, inPos = false, trades = 0;
    const rows = [];
    for (let t = first; t < all.length; t++) {
      if (t > first) { const r = all[t] / all[t - 1]; eqB *= r; eqS *= inPos ? r : 1 + (real ? ib[t] : IB01_MODEL); }
      const now = !isNaN(sl[t]) && f[t] > sl[t];
      if (now !== inPos && t > first) trades++;
      inPos = now;                                   // platí až od zajtra
      rows.push({x: real ? new Date(DATA.all.d[t]) : t, kup: eqB, strat: eqS});
    }
    return [
      pickPlot("w-ma", ["Kúp a drž", `Pravidlo (${typ})`], ["#333", red], on => ({
        width: 1150, height: 250, grid: true, x: {label: real ? "Dátum" : "Deň"}, y: {label: "Hodnota 100 vložených (log)", type: "log"},
        color: {legend: true, domain: ["Kúp a drž", `Pravidlo (${typ})`], range: ["#333", red]},
        marks: [
          Plot.line(on("Kúp a drž") ? rows : [], {x: "x", y: "kup", stroke: () => "Kúp a drž"}),
          Plot.line(on(`Pravidlo (${typ})`) ? rows : [], {x: "x", y: "strat", stroke: () => `Pravidlo (${typ})`, strokeWidth: 2})
        ]
      })),
      html`<div>${stat("Kúp a drž:", rows.at(-1).kup.toFixed(1))}${stat("Pravidlo:", rows.at(-1).strat.toFixed(1))}${stat("Obchodov:", trades)}</div>`
    ];
  }, ({src}) => DATA && DATA.all && src !== SYN ? [true, `Skutočné dáta: ${src}, Yahoo Finance`] : [false, "Modelové dáta: syntetická cena"]);

  // ---------- two assets: efficient frontier and max Sharpe ----------
  widgets["w-front"] = () => mount("w-front", {
    mu1: range([0, 15], 0.5, 7, "Výnos A (%)"),
    s1: range([1, 40], 1, 18, "Volatilita A (%)"),
    mu2: range([0, 15], 0.5, 11, "Výnos B (%)"),
    s2: range([1, 40], 1, 32, "Volatilita B (%)"),
    rho: range([-1, 1], 0.05, 0.2, "Korelácia ρ"),
    rf: range([0, 6], 0.25, 2, "Bezriziková r_f (%)")
  }, ({mu1, s1, mu2, s2, rho, rf}) => {
    const front = d3.range(0, 1.0001, 0.01).map(w => ({
      w, mu: w * mu1 + (1 - w) * mu2,
      sd: Math.sqrt(w * w * s1 * s1 + (1 - w) ** 2 * s2 * s2 + 2 * w * (1 - w) * rho * s1 * s2)
    }));
    const pMin = front.reduce((a, b) => b.sd < a.sd ? b : a);
    const pTan = front.reduce((a, b) => (b.mu - rf) / b.sd > (a.mu - rf) / a.sd ? b : a), X = Math.ceil(1.15 * Math.max(s1, s2)), X0 = Math.floor(0.7 * pMin.sd);
    const ys = [mu1, mu2], Y0 = Math.floor(Math.min(...ys) - 0.25 * Math.abs(mu2 - mu1) - 1), Y1 = Math.ceil(Math.max(...ys) + 0.25 * Math.abs(mu2 - mu1) + 1);
    return [
      plot({
        width: 1100, height: 290, grid: true,
        x: {label: "Volatilita (% p.a.)", domain: [X0, X]}, y: {label: "Výnos (% p.a.)", domain: [Y0, Y1]},
        marks: [
          Plot.text([{...pMin, l: "min. rozptyl"}], {x: "sd", y: "mu", text: "l", dx: -12, textAnchor: "end", fontSize: 15, fill: blue, stroke: "white", strokeWidth: 4, paintOrder: "stroke"}),
          Plot.text([{...pTan, l: "max Sharpe"}], {x: "sd", y: "mu", text: "l", dy: -16, fontSize: 15, fill: red, stroke: "white", strokeWidth: 4, paintOrder: "stroke"}),
          Plot.line([{sd: 0, mu: rf}, {sd: X, mu: rf + (pTan.mu - rf) / pTan.sd * X}], {clip: true, x: "sd", y: "mu", stroke: red, strokeDasharray: "6,4"}),
          Plot.line(front, {x: "sd", y: "mu", stroke: blue, strokeWidth: 3}),
          Plot.dot([front[100], front[0]], {x: "sd", y: "mu", fill: "#333", r: 5}),
          Plot.text([{...front[100], l: "A"}, {...front[0], l: "B"}], {x: "sd", y: "mu", text: "l", dx: 12, fontSize: 16, fill: "#1b2533", stroke: "white", strokeWidth: 4, paintOrder: "stroke"}),
          Plot.dot([pMin], {x: "sd", y: "mu", fill: blue, r: 7}),
          Plot.dot([pTan], {x: "sd", y: "mu", fill: red, r: 8})
        ]
      }),
      html`<div>${stat("Min. rozptyl:", `${Math.round(pMin.w * 100)} % A, σ ${pMin.sd.toFixed(1)} %`)}${stat("Max Sharpe:", `${Math.round(pTan.w * 100)} % A, Sharpe ${pTan.sd > 1e-9 ? ((pTan.mu - rf) / pTan.sd).toFixed(2) : "neurčený (σ = 0)"}`)}</div>`
    ];
  });

  // ---------- DCF ----------
  function dcf(f0, g1, r, g, debt, n) {
    let f = f0, pv = 0;
    for (let t = 1; t <= 5; t++) { f *= 1 + g1; pv += f / (1 + r) ** t; }
    const tv = f * (1 + g) / (r - g), pvTv = tv / (1 + r) ** 5;
    return {pv, pvTv, ev: pv + pvTv, perShare: (pv + pvTv - debt) / n};
  }
  // ---------- valuation calculators: one model firm (per share in €, totals in mil. €), fair value as an interval ----------
  // inputs: [key, label, low, high, step, value, uncertainty ±]; parts: pieces of the estimate, they add up to the value; axes of the sensitivity map
  const pvSum = (f, r, n) => d3.sum(d3.range(1, n + 1), t => f(t) / (1 + r) ** t);
  const VM = {
    dcf: {n: "DCF", unit: "€", in: [["fcf", "FCF (mil. €)", 10, 300, 5, 90, 5], ["gr", "Rast 5 rokov (%)", -5, 20, 1, 6, 2], ["w", "WACC (%)", 5, 15, 0.5, 9, 1], ["g", "Večný rast (%)", 0, 4, 0.5, 2, 0.5], ["debt", "Dlh (mil. €)", -300, 1500, 50, 300, 0], ["sh", "Akcie (mil.)", 10, 300, 10, 50, 0]], ax: ["w", "g"],
      parts: p => { const r = p.w / 100, f = t => p.fcf * (1 + p.gr / 100) ** t, tv = f(5) * (1 + p.g / 100) / (r - p.g / 100) / (1 + r) ** 5; return [...d3.range(1, 6).map(t => [`${t}. rok`, f(t) / (1 + r) ** t / p.sh]), ["po 5. roku", tv / p.sh], ["dlh", -p.debt / p.sh]]; }},
    pe: {n: "P/E", in: [["eps", "Zisk EPS (€)", 0.2, 10, 0.1, 2, 0.1], ["m", "P/E skupiny", 5, 40, 1, 17, 3]], ax: ["m", "eps"], parts: p => [["EPS × P/E", p.eps * p.m]]},
    ev: {n: "EV/EBITDA", in: [["e", "EBITDA (mil. €)", 20, 600, 10, 200, 10], ["m", "EV/EBITDA", 3, 20, 0.5, 9, 1.5], ["debt", "Dlh (mil. €)", -300, 1500, 50, 300, 0], ["sh", "Akcie (mil.)", 10, 300, 10, 50, 0]], ax: ["m", "e"], parts: p => [["EV na akciu", p.e * p.m / p.sh], ["dlh", -p.debt / p.sh]]},
    pb: {n: "P/B", in: [["b", "Účtovná hodn. (€)", 1, 60, 1, 12, 0.5], ["m", "P/B skupiny", 0.5, 8, 0.1, 2.5, 0.5]], ax: ["m", "b"], parts: p => [["B × P/B", p.b * p.m]]},
    ps: {n: "P/S", in: [["s", "Tržby/akciu (€)", 2, 100, 1, 20, 1], ["m", "P/S skupiny", 0.2, 8, 0.1, 1.5, 0.3]], ax: ["m", "s"], parts: p => [["tržby × P/S", p.s * p.m]]},
    gordon: {n: "Gordonov dividendový model", in: [["d", "Dividenda (€)", 0.1, 10, 0.1, 1, 0], ["g", "Rast dividend (%)", 0, 7, 0.5, 5, 0.5], ["r", "Pož. výnos r (%)", 8, 15, 0.5, 10, 1]], ax: ["r", "g"],
      parts: p => { const r = p.r / 100, g = p.g / 100, q = (1 + g) / (1 + r), v = n => p.d * (1 + g) / (r - g) * (1 - q ** n); return [["1.–10. rok", v(10)], ["11.–20. rok", v(20) - v(10)], ["21.–30. rok", v(30) - v(20)], ["ďalej", p.d * (1 + g) / (r - g) - v(30)]]; }},
    two: {n: "Dvojfázový dividendový model", in: [["d", "Dividenda (€)", 0.1, 10, 0.1, 1, 0], ["g1", "Rast 5 rokov (%)", 0, 25, 1, 8, 2], ["g", "Večný rast (%)", 0, 5, 0.5, 3, 0.5], ["r", "Pož. výnos r (%)", 7, 15, 0.5, 10, 1]], ax: ["r", "g"],
      parts: p => { const r = p.r / 100, f = t => p.d * (1 + p.g1 / 100) ** t; return [...d3.range(1, 6).map(t => [`${t}. rok`, f(t) / (1 + r) ** t]), ["po 5. roku", f(5) * (1 + p.g / 100) / (r - p.g / 100) / (1 + r) ** 5]]; }},
    ri: {n: "Reziduálny zisk", in: [["b", "Účtovná hodn. (€)", 1, 60, 1, 12, 0], ["roe", "ROE (%)", 2, 40, 1, 17, 2], ["r", "Pož. výnos r (%)", 6, 15, 0.5, 10, 1], ["pay", "Vyplatené (%)", 0, 100, 10, 50, 0], ["n", "Roky nadpriemeru", 1, 30, 1, 15, 3]], ax: ["roe", "r"],
      parts: p => { const r = p.r / 100, h = p.roe / 100, k = 1 + h * (1 - p.pay / 100), n = Math.round(p.n), f = t => (h - r) * p.b * k ** (t - 1), S = (a, b) => d3.sum(d3.range(a, Math.min(b, n) + 1), t => f(t) / (1 + r) ** t); return [["účtovná hodnota", p.b], ["1.–5. rok", S(1, 5)], ["6.–10. rok", S(6, 10)], ["ďalšie roky", S(11, 99)]]; }},
    epv: {n: "Hodnota bez rastu (EPV)", in: [["eps", "Zisk EPS (€)", 0.2, 10, 0.1, 2, 0.1], ["r", "Pož. výnos r (%)", 5, 15, 0.5, 10, 1]], ax: ["r", "eps"], parts: p => [["EPS / r", p.eps / (p.r / 100)]]}
  };
  const vVal = (k, p) => d3.sum(VM[k].parts(p), d => d[1]), vDef = k => Object.fromEntries(VM[k].in.map(q => [q[0], q[5]]));
  // 4 000 draws, every uncertain input from a triangular distribution value ± u (a draw with r ≤ g is drawn again)
  function vDraws(k, p, u) {
    const r = mulberry32(17), out = [];
    for (let i = 0; out.length < 4000 && i < 40000; i++) { const q = {...p}; for (const x of VM[k].in) if (x[6]) q[x[0]] += u * x[6] * (r() + r() - 1); if ((q.w ?? q.r ?? 99) - (q.g ?? -99) < 0.5) continue; const v = vVal(k, q); if (Number.isFinite(v)) out.push(v); }
    return Float64Array.from(out).sort();
  }
  const euro = (v, d = 1) => sk.format(`.${d}f`)(v).replace("-", "−") + " €";
  function valuation(id, keys) {
    const root = document.getElementById(id);
    if (!root) return;
    const build = k => {
      root.replaceChildren();
      const M = VM[k], inputs = {};
      if (keys.length > 1) inputs._m = wide(Inputs.select(new Map(keys.map(q => [VM[q].n, q])), {label: "Metóda", value: k}), "auto");
      for (const [key, label, lo, hi, st, v] of M.in) inputs[key] = range([lo, hi], st, v, label);
      inputs._u = range([0.5, 2], 0.5, 1, "Neistota ×"); inputs._p = range([5, 100], 1, 32, "Cena burza (€)");
      mount(id, inputs, v => {
        if (v._m && v._m !== k) { setTimeout(() => build(v._m)); return html`<span></span>`; }
        const p = Object.fromEntries(M.in.map(q => [q[0], v[q[0]]])), parts = M.parts(p), val = vVal(k, p), D = vDraws(k, p, v._u), lo = d3.quantileSorted(D, 0.05), hi = d3.quantileSorted(D, 0.95);
        if (!(val < 1e5 && val > -1e5) || (p.g !== undefined && (p.w ?? p.r) <= p.g)) return html`<span class="stat">Diskontná sadzba musí byť vyššia než večný rast.</span>`;
        let c = 0; const W = parts.map(([n, x]) => { const a = c; c += x; return {n, a, b: c, x, f: x < 0 ? red : blue}; }); if (parts.length > 1) W.push({n: "férová hodnota", a: 0, b: val, x: val, f: green}); else { const q = M.in.find(z => z[0] === M.ax[0]); W.length = 0; for (const j of [-1, 0, 1]) { const m = +(p[q[0]] + j * v._u * q[6]).toFixed(2), y = vVal(k, {...p, [q[0]]: m}); W.push({n: `${q[1].replace(/ \(.*/, "").replace(" skupiny", "")} ${sk.format("~g")(m)}${/%/.test(q[1]) ? " %" : ""}`, a: 0, b: y, x: y, f: j ? blue : green}); } }
        const bins = d3.bin().domain([D[20], D[3979]]).thresholds(40)(D.slice(20, 3980)), B = bins.filter(b => b.x1 > b.x0).map(b => ({x1: b.x0, x2: b.x1, y: 100 * b.length / D.length, f: (b.x0 + b.x1) / 2 >= lo && (b.x0 + b.x1) / 2 <= hi ? blue : "#b9c6d6"}));
        const [ka, kb] = M.ax, ia = M.in.find(q => q[0] === ka), ib = M.in.find(q => q[0] === kb), around = (q, n, v0) => [...new Set(d3.range(-n, n + 1).map(j => +Math.max(q[2], Math.min(q[3], v0 + j * (q[6] || q[4]) * 0.5)).toFixed(2)))];
        const cells = d3.cross(around(ia, 4, p[ka]), around(ib, 2, p[kb])).map(([a, b]) => ({a, b, v: vVal(k, {...p, [ka]: a, [kb]: b}), ok: !((ka === "w" || ka === "r") && kb === "g" && a <= b)})).filter(d => d.ok), dom = d3.max(cells, d => Math.abs(d.v - v._p)) || 1;
        const pos = v._p < lo ? "pod intervalom" : v._p > hi ? "nad intervalom" : "v intervale", sm = s => sk.format("~g")(s);
        return [
          html`<div class="row">${plot({width: 560, height: 190, marginLeft: 52, marginTop: 34, x: {label: null, domain: W.map(d => d.n), tickSize: 0}, y: {label: "Ako vzniká odhad (€ na akciu)", grid: true, ticks: 5}, marks: [Plot.ruleY([0]), Plot.barY(W, {x: "n", y1: "a", y2: "b", fill: d => d.f, fillOpacity: 0.85}), Plot.text(W, {x: "n", y: d => Math.max(d.a, d.b), text: d => sk.format(".1f")(d.x).replace("-", "−"), dy: -8, fontWeight: 600})]})}
            ${plot({width: 560, height: 190, marginLeft: 46, x: {label: "Férová hodnota (€ na akciu)"}, y: {label: "Podiel simulácií (%)", grid: true, ticks: 4}, marks: [Plot.rectY(B, {x1: "x1", x2: "x2", y: "y", fill: "f", insetLeft: 0.5, insetRight: 0.5}), Plot.ruleX([val], {stroke: green, strokeWidth: 2.5}), Plot.ruleX([v._p], {stroke: red, strokeWidth: 2, strokeDasharray: "6,4"}), Plot.ruleY([0])]})}</div>`,
          plot({width: 1150, height: 165, marginLeft: 52, padding: 0.04, x: {label: ia[1], type: "band", tickFormat: sm}, y: {label: ib[1], type: "band", tickFormat: sm}, color: {type: "diverging", scheme: "RdYlGn", pivot: v._p, domain: [v._p - dom, v._p + dom]}, marks: [Plot.cell(cells, {x: "a", y: "b", fill: "v"}), Plot.text(cells, {x: "a", y: "b", text: d => sk.format(".1f")(d.v), fill: d => Math.abs(d.v - v._p) > 0.72 * dom ? "white" : "#1b2533", fontWeight: d => d.a === p[ka] && d.b === p[kb] ? 800 : 400})]}),
          html`<div>${stat("Férová hodnota:", euro(val))}${stat("Interval 90 %:", `${euro(lo)} až ${euro(hi)}`)}${stat(`Cena ${v._p} € je`, pos)}${stat("Rozdiel:", sk.format("+.0f")(100 * (v._p / val - 1)).replace("-", "−") + " %")}<button type="button" class="strat-btn" data-strat="v_${k}" style="margin-left:10px">Ako to funguje <b>?</b></button></div>`
        ];
      });
    };
    build(keys[0]);
  }
  widgets["w-dcf"] = () => valuation("w-dcf", ["dcf"]);
  widgets["w-valx"] = () => valuation("w-valx", ["pe", "ev", "pb", "ps", "gordon", "two", "ri", "epv"]);
  widgets["w-val"] = () => mount("w-val", {u: range([0.5, 2], 0.5, 1, "Neistota vstupov ×"), price: range([5, 60], 1, 32, "Cena na burze (€)")}, ({u, price}) => {
    const C = {dcf: red, pe: blue, ev: blue, pb: blue, ps: blue, gordon: green, two: green, ri: "#6b4fb3", epv: "#e08a00"}, rows = Object.keys(VM).map(k => { const p = vDef(k), D = vDraws(k, p, u); return {m: VM[k].n, lo: d3.quantileSorted(D, 0.05), mid: vVal(k, p), hi: d3.quantileSorted(D, 0.95), c: C[k]}; }), mids = rows.map(d => d.mid), L = d3.median(rows, d => d.lo), Hh = d3.median(rows, d => d.hi);
    return [plot({width: 1150, height: 300, marginLeft: 230, marginRight: 110, color: {type: "identity"}, x: {label: "Hodnota na akciu (€)", grid: true, domain: [0, Math.max(50, 1.05 * d3.max(rows, d => d.hi))]}, y: {label: null, domain: rows.map(d => d.m), tickSize: 0},
        marks: [Plot.rectX([0], {x1: () => L, x2: () => Hh, fill: "#999", fillOpacity: 0.12}), Plot.barX(rows, {y: "m", x1: "lo", x2: "hi", fill: "c", fillOpacity: 0.32, insetTop: 4, insetBottom: 4}), Plot.dot(rows, {y: "m", x: "mid", fill: "c", r: 6}), Plot.ruleX([price], {stroke: red, strokeDasharray: "6,4", strokeWidth: 2}), Plot.text(rows, {y: "m", x: "hi", text: d => `${sk.format(".0f")(d.lo)}–${sk.format(".0f")(d.hi)} €`, dx: 8, textAnchor: "start", fill: "#1b2533"})]}),
      html`<div>${stat("Stredné odhady:", `${euro(d3.min(mids))} až ${euro(d3.max(mids))}`)}${stat("Medián metód:", euro(d3.median(mids)))}${stat("Typický interval (sivý):", `${euro(L)} až ${euro(Hh)}`)}${stat("Cena v intervale:", `${rows.filter(d => price >= d.lo && price <= d.hi).length} z ${rows.length} metód`)}</div>`];
  });

  // ---------- Monte Carlo ----------
  widgets["w-mc"] = () => mount("w-mc", {
    mu: range([0, 12], 0.5, 6, "Výnos μ (% p.a.)"),
    sig: range([1, 40], 1, 16, "Volatilita σ (% p.a.)"),
    years: range([1, 30], 1, 15, "Roky"),
    start: range([0, 50000], 1000, 10000, "Vklad na začiatku (€)"),
    monthly: range([0, 1000], 25, 100, "Mesačný vklad (€)"),
    shock: range([-50, 0], 5, 0, "Krach na začiatku (%)"),
    dist: wide(Inputs.select(["normálne", "ťažké chvosty (t, 4 st. v.)"], {label: "Rozdelenie"}), "auto")
  }, ({mu, sig, years, start, monthly, shock, dist}) => {
    const r = mulberry32(2026), dt = 1 / 12, steps = years * 12, N = 1500;
    const m = mu / 100, s = sig / 100, heavy = dist !== "normálne";
    const shockZ = () => {                       // Student t with 4 degrees of freedom, scaled to unit variance
      if (!heavy) return randn(r);
      let c = 0;
      for (let k = 0; k < 4; k++) { const g = randn(r); c += g * g; }
      return randn(r) / Math.sqrt(c / 4) * Math.SQRT1_2;
    };
    const paths = Array.from({length: N}, () => new Float64Array(steps + 1));
    for (const p of paths) {
      p[0] = start * (1 + shock / 100);
      for (let k = 1; k <= steps; k++)
        p[k] = p[k - 1] * Math.exp((m - s * s / 2) * dt + s * Math.sqrt(dt) * shockZ()) + monthly;
    }
    const qs = [];
    for (let k = 0; k <= steps; k++) {
      const col = Float64Array.from(paths, p => p[k]).sort();
      qs.push({y: k / 12, q05: d3.quantileSorted(col, 0.05), q25: d3.quantileSorted(col, 0.25),
               q50: d3.quantileSorted(col, 0.5), q75: d3.quantileSorted(col, 0.75), q95: d3.quantileSorted(col, 0.95)});
    }
    const invested = start + monthly * steps;
    const pLoss = paths.filter(p => p[steps] < invested).length / N;
    const sample = paths.slice(0, 15).flatMap((p, i) => Array.from(p, (v, k) => ({y: k / 12, v, i})));
    const last = qs.at(-1), eur = v => d3.format(",.0f")(v) + " €";
    return [
      plot({
        width: 1150, height: 260, grid: true, marginLeft: 60, x: {label: "Roky"},
        y: {label: "Hodnota (€)", tickFormat: v => v >= 1e6 ? sk.format(",.1~f")(v / 1e6) + " mil." : v >= 1e4 ? sk.format(",~f")(v / 1e3) + " tis." : sk.format(",~f")(v)},
        marks: [
          Plot.areaY(qs, {x: "y", y1: "q05", y2: "q95", fill: blue, fillOpacity: 0.12}),
          Plot.areaY(qs, {x: "y", y1: "q25", y2: "q75", fill: blue, fillOpacity: 0.22}),
          Plot.line(sample, {x: "y", y: "v", z: "i", stroke: "#999", strokeOpacity: 0.35, strokeWidth: 0.8}),
          Plot.line(qs, {x: "y", y: "q50", stroke: blue, strokeWidth: 3}),
          Plot.ruleY([invested], {stroke: red, strokeDasharray: "5,4"})
        ]
      }),
      html`<div>
        ${stat("Vložené:", eur(invested))}${stat("Medián:", eur(last.q50))}
        ${stat("5. percentil:", eur(last.q05))}${stat("P(menej než vložené):", (100 * pLoss).toFixed(1) + " %")}
      </div>`
    ];
  });

  // ---------- agent populations ----------
  // the model of agents_fit.py: n share of fundamentalists, x = log(price / value), m fear, k nervousness, S phase of the economy; returns in %
  const AGT = typeof window !== "undefined" ? window.AGENTS : null;
  const binom100 = (p, u) => {
    const s = p > 0.5, q = s ? 1 - p : p, o = q / (1 - q);
    let k = 0, f = Math.pow(1 - q, 100), c = f, w = s ? 1 - u : u;
    while (w > c && k < 100) { f *= o * (100 - k) / (k + 1); k++; c += f; }
    return s ? 100 - k : k;
  };
  function agentPath(T, seed, o) {
    const v = {...AGT.v, ...(o.v || {})}, r = mulberry32(seed), p = new Float32Array(T + 1), nf = new Float32Array(T + 1);
    let [n, x, dx, m, k] = o.st || [0.85, 0, 0, 0, 0.8], S = o.phase ?? -1, c = 0, dev = 0;
    const mu = o.mu ? (o.mu + (o.se || 0) * randn(r)) / 252 : 0;
    nf[0] = n;
    for (let t = 1; t <= T; t++) {
      if (S >= 0 && t % 21 === 0) { let u = r(), j = 0; while (j < 3 && u > AGT.P[S][j]) { u -= AGT.P[S][j]; j++; } S = j; }
      const a = v.a0 + v.an * (2 * n - 1) + v.ap * x * x + v.c * m - v.ner * (k - 1);
      n = binom100(Math.min(1 - 1e-12, 1 / (1 + Math.exp(Math.max(-12, Math.min(12, -2 * a))))), r()) / 100;
      const dF = -v.phi * x * n, dC = (1 - n) * v.chi * dx / 100;
      dx = dF + dC + Math.sqrt((n * v.sf) ** 2 + ((1 - n) * v.sc) ** 2) * randn(r);
      let e = dx + v.sv * randn(r);
      if (o.k && t === o.day) { const J = 100 * Math.log(1 - o.k); dx += J; e += J; }
      x = (1 - v.kap) * x + dx / 100; m = 0.95 * m + 0.05 * e; k = 0.95 * k + 0.05 * Math.min(Math.abs(e), 20);
      const b = (o.s ?? 1) * ((o.k && t === o.day ? e - 100 * Math.log(1 - o.k) : e) + (S >= 0 ? AGT.drift[S] / 21 : 0)) + (o.k && t === o.day ? 100 * Math.log(1 - o.k) : 0) - (o.rho || 0) / 252 * dev;   // s and rho: long-run calibration (agents_calib.py)
      dev += b; c += mu + b; p[t] = c / 100; nf[t] = n;
    }
    return {p, nf};
  }
  const spyLog = () => { const s = window.SP500, i = s.d.findIndex(d => d >= "2000"); return s.c.SPY.slice(i).map(Math.log); };
  const agentMoments = p => { const r = Array.from({length: p.length - 1}, (_, i) => p[i + 1] - p[i]), b = r.map(Math.abs); return [100 * d3.deviation(r), exKurt(r), corrLag(b, 1), corrLag(b, 10), corrLag(b, 50)]; };
  let spyM = null;
  widgets["w-abm"] = () => mount("w-abm", {
    seed: range([1, 60], 1, 6, "História (seed)"), an: range([0, 1], 0.01, 0.3, "Stádovitosť α_n"), day: range([1, 1500], 1, 700, "Deň")
  }, ({seed, an, day}) => {
    const {p, nf} = agentPath(6700, seed, {v: {an}, mu: 9}), T = 1500, rows = d3.range(0, T + 1).map(t => ({t, c: 100 * Math.exp(p[t]), n: nf[t], r: t ? 100 * (p[t] - p[t - 1]) : 0}));
    const mark = Plot.ruleX([day], {stroke: red, strokeDasharray: "4,3"}), nF = Math.round(100 * nf[day]), dots = d3.range(100).map(i => ({x: i % 20, y: Math.floor(i / 20), f: i < nF}));
    const m = agentMoments(Array.from(p)), s = spyM || (spyM = agentMoments(spyLog())), L = ["Denná volatilita (%)", "Špicatosť", "Autokor. |r|, 1 deň", "10 dní", "50 dní"], opt = {width: 1150, marginLeft: 50, marginRight: 30, grid: true};
    return [
      plot({...opt, height: 110, x: {axis: null, domain: [0, T]}, y: {label: "Cena (začiatok 100)", ticks: 4}, marks: [Plot.ruleY([100], {stroke: "#999", strokeDasharray: "5,4"}), mark, Plot.line(rows, {x: "t", y: "c", stroke: blue, strokeWidth: 1.5})]}),
      plot({...opt, height: 85, x: {axis: null, domain: [0, T]}, y: {label: "Denný výnos (%)", ticks: 3}, marks: [Plot.ruleY([0]), mark, Plot.ruleX(rows, {x: "t", y1: 0, y2: "r", stroke: "#333", strokeOpacity: 0.7})]}),
      plot({...opt, height: 95, x: {label: "Deň", domain: [0, T]}, y: {label: "Podiel fundamentalistov", domain: [0, 1], ticks: 3}, marks: [Plot.areaY(rows, {x: "t", y: "n", fill: green, fillOpacity: 0.35}), mark]}),
      html`<div class="row" style="align-items:center">${plot({width: 420, height: 120, inset: 10, x: {axis: null}, y: {axis: null}, marks: [Plot.dot(dots, {x: "x", y: "y", r: 7, fill: d => d.f ? green : red})]})}
        <div><div style="font-size:18px"><b style="color:${green}">●</b> fundamentalisti <b>${nF}</b> &nbsp; <b style="color:${red}">●</b> chartisti <b>${100 - nF}</b> &nbsp; (deň ${day})</div>
        </div></div>`
    ];
  });
  // ---------- one path of each: Monte Carlo (normal daily returns), the agent market and the real S&P 500 since 2000 ----------
  const cmp3Med = {};                                                                  // medians over all 40 cases, computed once per model
  widgets["w-cmp3"] = () => mount("w-cmp3", {
    dist: Inputs.radio(["normálne", "t-rozdelenie"], {label: "Monte Carlo", value: "normálne"}), seed: range([1, 40], 1, 1, "Iný prípad")
  }, ({dist, seed}) => {
    const spy = spyLog(), T = spy.length - 1, rs = d3.range(T).map(t => spy[t + 1] - spy[t]), m = d3.mean(rs), sd = d3.deviation(rs);
    const mcPath = k => { const g = mulberry32(500 + k); let c = 0; return [0, ...rs.map(() => c += m + sd * randn(g))]; };
    const t4 = g => { const z = randn(g), q = d3.sum([0, 1, 2, 3], () => randn(g) ** 2); return z / Math.sqrt(q / 4) * Math.SQRT1_2; };   // Student t, 4 d. f., unit variance
    const mtPath = k => { const g = mulberry32(900 + k); let c = 0; return [0, ...rs.map(() => c += m + sd * t4(g))]; };
    const agPath = k => Array.from(agentPath(T, k, {phase: 0, mu: AGT.mu, s: AGT.s, rho: AGT.rho}).p);
    const tMC = dist === "t-rozdelenie", mcF = tMC ? mtPath : mcPath;
    const S = [[`Monte Carlo, ${dist}`, mcF(seed), tMC ? "#6b4fb3" : "#9aa5b3"], ["Agentový trh", agPath(seed), green], ["S&P 500 (SPY)", spy.map(v => v - spy[0]), blue]];
    const dd = p => { let hi = -Infinity, w = 0; for (const x of p) { hi = Math.max(hi, x); w = Math.min(w, x - hi); } return Math.exp(w) - 1; };
    const lo = d3.min(S, q => d3.min(q[1])), hi = d3.max(S, q => d3.max(q[1])), step = 3;
    const col = ([name, p, color]) => {
      const r = d3.range(1, p.length).map(t => ({t, r: 100 * (p[t] - p[t - 1])}));
      return html`<div class="c3"><div class="c3-h" style=${`border-color:${color}`}>${name}</div>
        ${plot({width: 370, height: 172, marginLeft: 44, marginRight: 8, marginTop: 8, marginBottom: 8, x: {axis: null}, y: {type: "log", domain: [100 * Math.exp(lo), 100 * Math.exp(hi)], label: null, ticks: 4},
          marks: [Plot.line(d3.range(0, p.length, step).map(t => ({t, v: 100 * Math.exp(p[t])})), {x: "t", y: "v", stroke: color, strokeWidth: 1.6})]})}
        ${plot({width: 370, height: 122, marginLeft: 44, marginRight: 8, marginTop: 6, marginBottom: 8, x: {axis: null}, y: {domain: [-15, 15], label: null, ticks: [-10, 0, 10]},
          marks: [Plot.ruleY([0], {stroke: "#ccd3dc"}), Plot.ruleX(r, {x: "t", y1: 0, y2: "r", stroke: color, strokeOpacity: 0.8, clip: true})]})}</div>`;
    };
    const mom = p => { const q = agentMoments(Array.from(p)), r = d3.range(1, p.length).map(t => p[t] - p[t - 1]); return [q[0], q[1], q[2], q[3], 100 * (Math.exp(d3.min(r)) - 1), 100 * dd(p)]; };
    const M = S.map(([, p]) => mom(p));
    const med = (key, f) => cmp3Med[key] || (cmp3Med[key] = (X => d3.range(6).map(j => d3.median(X, x => x[j])))(d3.range(1, 41).map(k => mom(f(k)))));
    const meds = [med(dist, mcF), med("agenti", agPath)];
    const L = ["Denná volatilita (%)", "Špicatosť", "Zhluky |r|, 1 deň", "Zhluky |r|, 10 dní", "Najhorší deň (%)", "Najhorší prepad (%)"];
    const f = (v, k) => (k === 0 ? sk.format(".2f") : k >= 4 ? sk.format(".0f") : sk.format(".2f"))(v).replace("-", "−");
    return [html`<div class="c3row">${S.map(col)}</div>`,
      html`<table class="pftab c3tab"><thead><tr><th>${T} obchodných dní</th>${L.map(l => html`<th>${l}</th>`)}</tr></thead>
        <tbody>${S.map(([n, , color], i) => html`<tr><td><span class="sw" style=${`background:${color}`}></span>${n}, ${i < 2 ? "prípad " + seed : "skutočnosť"}</td>${M[i].map((v, k) => html`<td>${f(v, k)}</td>`)}</tr>`)}
        ${[0, 1].map(i => html`<tr class="med"><td><span class="sw" style=${`background:${S[i][2]}`}></span>${S[i][0]}, medián 40 prípadov</td>${meds[i].map((v, k) => html`<td>${f(v, k)}</td>`)}</tr>`)}</tbody></table>`];
  });
  const AGS = {"dnešná nálada": {}, "krivka sa invertuje": {phase: 1}, "začína sa recesia": {phase: 2}, "panika na trhu": {st: [0.1, 0, -3, -0.8, 3]}, "krach": {crash: 1}}, agCache = new Map();
  // deepest fall until day T: depth, time from the top to the bottom and to the return to the top (Infinity: not until T)
  const deepest = (p, T) => {
    let top = 0, d = 0, a = 0, b = 0;
    for (let t = 1; t <= T; t++) { if (p[t] > p[top]) top = t; if (p[t] - p[top] < d) { d = p[t] - p[top]; a = top; b = t; } }
    let e = b; while (e <= T && p[e] < p[a]) e++;
    return {d: Math.exp(d) - 1, a, bot: (b - a) / 252, back: e > T ? Infinity : (e - a) / 252};
  };
  widgets["w-abmf"] = () => mount("w-abmf", {
    sc: Inputs.select(Object.keys(AGS), {label: "Začiatok"}), Y: Inputs.select([1, 5, 10, 30], {label: "Roky v grafe", value: 30}), g: range([4, 14], 0.1, +(100 * (Math.exp(AGT.mu / 100) - 1)).toFixed(1), "Dlhodobý rast (%)"), k: range([10, 60], 5, 30, "Krach (%)"), mon: range([1, 60], 1, 6, "Krach po (mes.)")
  }, ({sc, Y, g, k, mon}) => {
    const N = 200, T = 7560, A = AGS[sc], key = JSON.stringify([sc, g, A.crash ? [k, mon] : 0]);
    if (!agCache.has(key)) {
      if (agCache.size > 5) agCache.clear();
      const Q = d3.range(N).map(i => agentPath(T, 9000 + i, {st: A.st || AGT.st.map(s => s[i]), phase: A.phase ?? AGT.phase, mu: 100 * Math.log(1 + g / 100), se: AGT.se, s: AGT.s, rho: AGT.rho, ...(A.crash ? {k: k / 100, day: 21 * mon} : {})}).p);
      agCache.set(key, [Q, [1, 5, 10, 30].map(y => [y, Q.map(p => deepest(p, 252 * y))])]);
    }
    const [Q, H] = agCache.get(key), step = Y === 1 ? 2 : 5 * Y, ts = d3.range(0, 252 * Y + 1, step), pc = (v, d = 1) => sk.format(`.${d}f`)(100 * v).replace("-", "−"), med = a => Float64Array.from(a).sort()[a.length >> 1];
    const F = ts.map(t => { const c = Float64Array.from(Q, p => 100 * Math.exp(p[t])).sort(), q = z => d3.quantileSorted(c, z); return {y: t / 252, a: q(0.05), b: q(0.25), c: q(0.5), d: q(0.75), e: q(0.95), m: d3.mean(c)}; });
    const x = {label: "Roky", domain: [0, Y]}, log = Y >= 10, some = Q.slice(0, 5).flatMap((p, i) => ts.map(t => ({y: t / 252, v: 100 * Math.exp(p[t]), i})));
    const yr = v => Number.isFinite(v) ? sk.format(".1f")(v) : "neskôr", rows = H.map(([y, D]) => { const e = Q.map(p => p[252 * y]), s = Float64Array.from(e).sort(), q = z => Math.exp(d3.quantileSorted(s, z) / y) - 1; return [y, Math.pow(d3.mean(e, Math.exp), 1 / y) - 1, q(0.5), q(0.05), q(0.95), d3.mean(D, d => d.d), med(D.map(d => d.bot)), med(D.map(d => d.back)), e.filter(v => v < 0).length / N, 100 * Math.exp(d3.quantileSorted(s, 0.5))]; });
    // the average deepest fall of 30 years: every path shifted to its own top
    const D30 = H[3][1], fall = d3.range(0, 126 * 15, 10).map(t => { const c = D30.map((d, i) => d.a + t <= T ? Math.exp(Q[i][d.a + t] - Q[i][d.a]) - 1 : NaN).filter(v => v === v).sort(d3.ascending); return {y: t / 252, lo: 100 * d3.quantileSorted(c, 0.25), hi: 100 * d3.quantileSorted(c, 0.75), m: 100 * d3.mean(c)}; });
    const hist = Object.entries(AGT.falls).flatMap(([n, c]) => c.map((v, i) => ({y: i * 10 / 252, v, n})));
    return [
      html`<div class="row">${plot({width: 640, height: 205, grid: true, marginLeft: 56, x, y: {label: "Hodnota (dnes 100)", type: log ? "log" : "linear", tickFormat: log ? logLabel : undefined}, marks: [Plot.areaY(F, {x: "y", y1: "a", y2: "e", fill: blue, fillOpacity: 0.12}), Plot.areaY(F, {x: "y", y1: "b", y2: "d", fill: blue, fillOpacity: 0.22}), Plot.line(some, {x: "y", y: "v", z: "i", stroke: "#999", strokeOpacity: 0.5, strokeWidth: 0.8}), Plot.line(F, {x: "y", y: "c", stroke: blue, strokeWidth: 2.8}), Plot.line(F, {x: "y", y: "m", stroke: green, strokeWidth: 2, strokeDasharray: "6,3"})]})}${plot({width: 490, height: 175, grid: true, marginLeft: 46, x: {label: "Roky od vrcholu", domain: [0, 7.5]}, y: {label: "Najhlbší pád za 30 rokov (%)"}, color: {legend: true, domain: ["priemer simulácie", ...Object.keys(AGT.falls)], range: [blue, red, "#e08a00"]}, marks: [Plot.ruleY([0]), Plot.areaY(fall, {x: "y", y1: "lo", y2: "hi", fill: blue, fillOpacity: 0.15, clip: true}), Plot.line(fall, {x: "y", y: "m", stroke: () => "priemer simulácie", strokeWidth: 2.6, clip: true}), Plot.line(hist, {x: "y", y: "v", stroke: "n", strokeWidth: 1.4, clip: true})]})}</div>`,
      html`<table class="pftab"><thead><tr><th>Horizont</th><th>Priemerný výnos p. a.</th><th>Medián p. a.</th><th>5. až 95. percentil p. a.</th><th>Priemerné dno</th><th>Vrchol → dno</th><th>Vrchol → návrat</th><th>P(strata)</th><th>Zo 100 (medián)</th></tr></thead><tbody>${rows.map(r => html`<tr><td>${r[0]} r.</td><td>${pc(r[1])} %</td><td>${pc(r[2])} %</td><td>${pc(r[3])} až ${pc(r[4])} %</td><td>${pc(r[5], 0)} %</td><td>${yr(r[6])} r.</td><td>${yr(r[7])}${Number.isFinite(r[7]) ? " r." : ""}</td><td>${pc(r[8], 0)} %</td><td>${sk.format(",.0f")(r[9])}</td></tr>`)}</tbody></table>`
    ];
  });
  const FOLD = {"voľba aj skúška: všetky začiatky 1936–2025": "all", "voľba 1936–1975, skúška 1976–2025": "early", "voľba 1976–2025, skúška 1936–1975": "late"};
  widgets["w-abmt"] = () => mount("w-abmt", {f: wide(Inputs.select(Object.keys(FOLD), {label: "Kalibrácia"}), "auto")}, ({f}) => {
    const D = AGT.folds[FOLD[f]], M = [["Monte Carlo", "MC"], ["agenti", "new"]], n1 = v => sk.format(".1f")(v).replace("-", "−"), p0 = v => sk.format(".0f")(100 * v) + " %", w = {"-1": "priemer (od 1871, 30 r.)", 0: "od 1871"}[D.choice[2]] || `posledných ${D.choice[2]} r.`;
    return [html`<table class="pftab"><thead><tr><th>Roky (okná)</th><th>Metóda</th><th>Rast p. a.: odhad</th><th>skutočný</th><th>v pásme</th><th>Dno: odhad</th><th>skutočné</th><th>v pásme</th><th>Pod vrcholom: odhad</th><th>skutočne</th><th>v pásme</th></tr></thead><tbody>${[1, 5, 10, 30].flatMap(y => M.map(([m, k]) => { const t = D[k][y], a = t["rast"], b = t["dno"], c = t["pod vrcholom"]; return html`<tr><td>${k === "MC" ? `${y} r. (${t.n})` : ""}</td><td>${m}</td><td>${n1(a.odhad)} %</td><td>${n1(a.priemer)} %</td><td><b>${p0(a.v90)}</b></td><td>${n1(b.odhad)} %</td><td>${n1(b.priemer)} %</td><td><b>${p0(b.v90)}</b></td><td>${n1(c.odhad)} r.</td><td>${n1(c.priemer)} r.</td><td><b>${p0(c.v90)}</b></td></tr>`; }))}</tbody></table>`,
      html`<div>${stat("Mierka pohybov s:", String(D.choice[0]))}${stat("Návrat k trendu ρ:", D.choice[1] + " ročne")}${stat("Rast z:", w)}</div>`];
  });
  widgets["w-bond"] = () => mount("w-bond", {C: range([0, 10], 0.5, 4, "Kupón (%)"), T: range([1, 30], 1, 10, "Splatnosť (roky)"), y: range([0, 10], 0.1, 5, "Výnos y (%)")}, ({C, T, y}) => {
    const price = (n, z) => { let s = 0, q = 0; for (let t = 1; t <= n; t++) { const v = (C + (t === n ? 100 : 0)) / Math.pow(1 + z / 100, t); s += v; q += t * v; } return [s, q / s]; };
    const L = [...new Set([1, T, 30])], col = {1: green, 30: "#6b4fb3", [T]: red}, [P, D] = price(T, y), up = price(T, y + 1)[0] / P - 1;
    return [plot({width: 1150, height: 235, grid: true, x: {label: "Výnos do splatnosti y (%)"}, y: {label: "Cena (istina 100)"}, color: {legend: true, domain: L.map(n => `${n} r.`), range: L.map(n => col[n])}, marks: [Plot.line(L.flatMap(n => d3.range(0, 10.01, 0.2).map(z => ({z, p: price(n, z)[0], n: `${n} r.`}))), {x: "z", y: "p", stroke: "n", strokeWidth: 2.2}), Plot.ruleY([100], {stroke: "#999", strokeDasharray: "4,3"}), Plot.dot([{z: y, p: P}], {x: "z", y: "p", fill: red, r: 6})]}),
      html`<div>${stat("Cena:", P.toFixed(2))}${stat("Durácia:", D.toFixed(2) + " r.")}${stat("Pri y + 1 p. b. presne:", (100 * up).toFixed(2) + " %")}${stat("odhad z durácie:", (-D / (1 + y / 100)).toFixed(2) + " %")}</div>`];
  });

  // rent or mortgage: both households spend the same at the end of every month; the one that pays less invests the difference in the S&P 500 (dividends included)
  const RN = typeof window !== "undefined" ? window.RENT : null;
  // q(t): rent as % of the price of the day, per year
  function rentSim(D, q) {
    const T = D.p.length - 1, P0 = 200000, n = 360, ter = Math.pow(1 - 0.0007, 1 / 12), out = [];
    let debt = 0.8 * P0, A = 0.2 * P0, B = 0, pay = 0, i = 0;
    for (let t = 0; t <= T; t++) {
      const e = D.e[t], price = P0 * D.p[t] / 100;
      out.push({t, own: (price - debt + B) * e, rent: A * e, debt: debt * e, price: price * e, inv: B * e});
      if (t === T) break;
      if (t % 12 === 0 && t < n) { i = D.i[t] / 1200; pay = debt * i / (1 - Math.pow(1 + i, t - n)); }   // the rate of the year
      const inst = t < n ? pay : 0, rent = price * q(t) / 1200, g = D.s[t + 1] / D.s[t] * ter;
      debt = t < n ? debt * (1 + i) - inst : 0;
      A = A * g + Math.max(0, inst - rent); B = B * g + Math.max(0, rent - inst);
      Object.assign(out.at(-1), {m: inst * e, r: rent * e, i: D.i[t]});
    }
    return out;
  }
  widgets["w-rent"] = () => mount("w-rent", {
    c: Inputs.select(new Map(Object.entries(RN.c).map(([k, d]) => [d.n, k])), {label: "Krajina"})
  }, ({c}) => {
    const end = (d, q) => rentSim(d, q).at(-1), edge = d => { let a = 0.01, b = 25; for (let k = 0; k < 16; k++) { const m = (a + b) / 2, z = end(d, () => m); if (z.own > z.rent) b = m; else a = m; } return a; };
    const all = Object.entries(RN.c).map(([k, d]) => [k, d, rentSim(d, t => d.q[t])]), [, D, Q] = all.find(a => a[0] === c), date = t => new Date(RN.m[t] + "-01"), mil = v => sk.format(".2f")(v / 1e6), f1 = v => sk.format(".1f")(v), n0 = v => sk.format(",.0f")(v), est = [D.est.p, D.est.i].filter(Boolean).sort().at(-1);
    const x = {label: null, type: "utc", domain: [date(0), date(RN.m.length - 1)], ticks: 5}, shade = Plot.rectX(est ? [0] : [], {x1: () => date(0), x2: () => new Date(est + "-01"), fill: "#999", fillOpacity: 0.13});
    const chart = (w, h, label, K, f, g) => plot({width: w, height: h, grid: true, marginLeft: 52, marginRight: 8, x, y: {label, zero: true, ticks: 4}, color: {legend: true, domain: K, range: [blue, red]}, marks: [shade, Plot.line(Q.filter(q => f(q) !== undefined).flatMap(q => [{d: date(q.t), v: f(q), k: K[0]}, {d: date(q.t), v: g(q), k: K[1]}]), {x: "d", y: "v", stroke: "k", strokeWidth: 2.2})]});
    const word = w => html`<td style="color:${w ? blue : red};font-weight:700">${w ? "hypotéka" : "podnájom"}</td>`, years = [1996, 2001, 2006, 2011, 2016, 2021, 2025];
    return [html`<div class="rent-top"><button type="button" class="strat-btn" data-strat="hyp">Stratégia hypotéka <b>?</b></button><button type="button" class="strat-btn" data-strat="naj">Stratégia podnájom <b>?</b></button></div>`, html`<div class="rent-grid">${chart(540, 262, `${D.n}: majetok (tis. €)`, ["hypotéka: byt − dlh + S&P 500", "podnájom + S&P 500"], q => q.own / 1000, q => q.rent / 1000)}
      <table class="pftab"><thead><tr><th>${RN.m.at(-1).split("-").reverse().join("/")}</th><th>Hypotéka (mil. €)</th><th>Podnájom (mil. €)</th><th>Lepšie</th><th>Priem. nájom</th><th>Hranica</th></tr></thead><tbody>${all.map(([k, d, Z]) => { const z = Z.at(-1); return html`<tr style="${k === c ? "font-weight:700" : ""}"><td>${d.n}</td><td>${mil(z.own)}</td><td>${mil(z.rent)}</td>${word(z.own > z.rent)}<td>${f1(d3.mean(d.q))} %</td><td>${f1(edge(d))} %</td></tr>`; })}</tbody></table>${chart(540, 128, "Mesačne (€)", ["splátka", "nájom"], q => q.m, q => q.r)}
      <table class="pftab"><thead><tr><th>${D.n}</th>${years.map(y => html`<th>${y}</th>`)}</tr></thead><tbody>${[["Úrok (%)", q => f1(q.i)], ["Cena (tis. €)", q => n0(q.price / 1000)], ["Splátka (€)", q => n0(q.m)], ["Nájom (€)", q => n0(q.r)]].map(([n, f]) => html`<tr><td>${n}</td>${years.map(y => html`<td>${f(Q[12 * (y - 1996)])}</td>`)}</tr>`)}<tr><td>Lacnejšie</td>${years.map(y => { const q = Q[12 * (y - 1996)]; return word(q.m < q.r); })}</tr></tbody></table></div>`, html`<div class="rent-foot"><button type="button" class="strat-btn" data-strat="zau">Zaujímavosť: čo sa nezarátalo a mohlo by výsledok otočiť k podnájmu</button></div>`];
  });

  // ---------- real stock: returns and stylized facts ----------
  widgets["w-real"] = () => mount("w-real", {
    obd: Inputs.select(["celé obdobie", "2006–2012", "2013–2019", "2020–2026"], {label: "Obdobie"})
  }, ({obd}) => {
    if (!DATA) return html`<span class="stat">skutočné dáta nie sú v tomto súbore</span>`;
    const [a, b] = obd === "celé obdobie" ? [2006, 2026] : obd.split("–").map(Number);
    const bars = realBars(a, b), c = bars.map(d => d.c);
    const r = d3.range(1, c.length).map(i => Math.log(c[i] / c[i - 1]));
    const m = d3.mean(r), s = d3.deviation(r);
    const z = r.map(v => (v - m) / s), w = 0.25, bins = d3.range(-8, 8.01, w);
    const cnt = new Array(bins.length).fill(0);
    for (const v of z) { const k = Math.round((v + 8) / w); if (k >= 0 && k < bins.length) cnt[k]++; }
    const hist = bins.map((x, k) => ({x, d: cnt[k] / (z.length * w)})).filter(d => d.d > 0);
    const norm = bins.map(x => ({x, d: Math.exp(-x * x / 2) / Math.sqrt(2 * Math.PI)})).filter(d => d.d > 1e-5);
    const ab = r.map(Math.abs), T = r.length;
    const acf = d3.range(1, 21).flatMap(k => [{k, v: corrLag(r, k), s: "výnosy r"}, {k, v: corrLag(ab, k), s: "|r|"}]);
    let peak = -Infinity, dd = 0, ddAt = 0;
    c.forEach((v, i) => { peak = Math.max(peak, v); if (v / peak - 1 < dd) { dd = v / peak - 1; ddAt = i; } });
    const iMin = d3.minIndex(r), iMax = d3.maxIndex(r), years = (bars.at(-1).x - bars[0].x) / 3.156e10;
    const pct = v => sk.format(".1f")(100 * v) + " %", day = i => bars[i + 1].x.toISOString().slice(0, 10);
    return [
      html`<div class="row">${plot({
        width: 560, height: 250, grid: true, marginLeft: 56, x: {label: "Denný výnos v násobkoch σ", domain: [-8, 8]},
        y: {label: "Hustota", type: "log", domain: [1e-4, 1], tickFormat: d => Number.isInteger(Math.log10(d)) ? sk.format("~g")(d) : ""},
        marks: [Plot.rectY(hist, {x1: d => d.x - w / 2, x2: d => d.x + w / 2, y1: 1e-4, y2: "d", fill: blue, fillOpacity: 0.55}),
                Plot.line(norm, {x: "x", y: "d", stroke: red, strokeWidth: 2, clip: true})]
      })}${plot({
        width: 560, height: 250, grid: true, marginBottom: 40, x: {axis: null}, fx: {label: "Oneskorenie (dni)", axis: "bottom"}, y: {label: "Autokorelácia"},
        color: {legend: true, domain: ["výnosy r", "|r|"], range: ["#999", blue]},
        marks: [Plot.barY(acf, {fx: "k", x: "s", y: "v", fill: "s"}),
                Plot.ruleY([1.96 / Math.sqrt(T), -1.96 / Math.sqrt(T)], {stroke: red, strokeDasharray: "4,3"}), Plot.ruleY([0])]
      })}</div>`,
      html`<div>
        ${stat("Výnos p.a.:", pct(Math.pow(c.at(-1) / c[0], 1 / years) - 1))}${stat("Volatilita p.a.:", pct(s * Math.sqrt(252)))}
        ${stat("Špicatosť:", exKurt(r).toFixed(1))}${stat("Najhorší deň:", `${day(iMin)}, ${pct(Math.exp(r[iMin]) - 1)}`)}
        ${stat("Najlepší deň:", `${day(iMax)}, ${pct(Math.exp(r[iMax]) - 1)}`)}${stat("Max. prepad:", `${pct(dd)} (${bars[ddAt].x.toISOString().slice(0, 7)})`)}
      </div>`
    ];
  });

  // ---------- convolutional network on candlestick images (trained at build time) ----------
  const CNN = DATA && DATA.cnn;
  widgets["w-cnn-train"] = () => mount("w-cnn-train", {}, () => {
    if (!CNN) return html`<span class="stat">výsledky siete nie sú v tomto súbore</span>`;
    const rows = t => CNN[t].historia.flatMap(h => [{e: h.epocha, v: h.ucenie, s: "učenie"}, {e: h.epocha, v: h.validacia, s: "validácia (2018)"}]);
    const one = (t, title) => plot({
      width: 540, height: 230, grid: true, x: {label: "Epocha", ticks: 6}, y: {label: title, domain: t === "smer" ? [0.4, 0.7] : [0, 1]},
      color: {legend: true, domain: ["učenie", "validácia (2018)"], range: [blue, red]},
      marks: [Plot.line(rows(t), {x: "e", y: "v", stroke: "s", strokeWidth: 2.5}), Plot.dot(rows(t), {x: "e", y: "v", fill: "s"})]
    });
    return [html`<div class="row">${one("vzor", "Presnosť: vzory")}${one("smer", "Presnosť: smer o 5 dní")}</div>`,
            html`<div>${stat("Obrázkov na učenie:", sk.format(",")(CNN.n.ucenie))}${stat("validácia:", sk.format(",")(CNN.n.validacia))}${stat("test:", sk.format(",")(CNN.n.test))}${stat("akcií:", CNN.n.akcie)}</div>`];
  });
  // ---------- the four candlestick patterns: a sketch of each and where they occur on the real stock ----------
  const VZ = ["žiadny", "doji", "kladivo", "býčie pohltenie", "medvedie pohltenie"], VZC = ["#9aa5b3", "#6b4fb3", "#c77700", green, red];
  const vzorJS = (p, d) => {                                      // the same rules as vzor() in prebuild.py
    const [po, , , pc] = p, [o, h, l, c] = d, telo = Math.abs(c - o), roz = h - l;
    if (roz <= 0) return 0;
    if (pc < po && c > o && o <= pc && c >= po && telo > Math.abs(pc - po)) return 3;
    if (pc > po && c < o && o >= pc && c <= po && telo > Math.abs(pc - po)) return 4;
    if (telo <= 0.1 * roz) return 1;
    if (Math.min(o, c) - l >= 2 * telo && h - Math.max(o, c) <= 0.5 * telo) return 2;
    return 0;
  };
  const vzCandles = (rows, o) => [Plot.ruleX(rows, {x: "i", y1: "l", y2: "h", stroke: "#3a4a5c", strokeWidth: 1.2}),
    Plot.ruleX(rows, {x: "i", y1: "o", y2: "c", stroke: q => q.c >= q.o ? green : red, strokeWidth: o.w || 7})];
  widgets["w-cnn-vz"] = () => mount("w-cnn-vz", {}, () => {
    const SK = [["doji", [[10, 12, 8, 10.1]]], ["kladivo", [[10.6, 11.1, 7.6, 11]]], ["býčie pohltenie", [[11, 11.3, 9.3, 9.5], [9.3, 11.7, 9.1, 11.5]]], ["medvedie pohltenie", [[9.5, 11.2, 9.3, 11], [11.2, 11.4, 9, 9.2]]]];
    const sketch = ([n, cs], k) => html`<div class="vz-card" style=${`border-top-color:${VZC[k + 1]}`}><b>${n}</b>${plot({width: 230, height: 150, marginLeft: 20, marginRight: 20, marginTop: 10, marginBottom: 10,
      x: {axis: null, domain: [-0.8, 2.8]}, y: {axis: null, domain: [7.3, 12.2]}, marks: vzCandles(cs.map(([o, h, l, c], i) => ({i: i + (cs.length === 1 ? 1 : 0.5), o, h, l, c})), {w: 26})})}</div>`;
    if (!DATA) return html`<div class="vz-row">${SK.map(sketch)}</div>`;
    const px = DATA.px, N = px.d.length, T = 90, rows = d3.range(N - T, N).map(i => ({i: i - (N - T), d: px.d[i], o: px.o[i], h: px.h[i], l: px.l[i], c: px.c[i]}));
    const hits = rows.slice(1).map((q, k) => ({...q, v: vzorJS([rows[k].o, rows[k].h, rows[k].l, rows[k].c], [q.o, q.h, q.l, q.c])})).filter(q => q.v > 0);
    const pad = (d3.max(rows, q => q.h) - d3.min(rows, q => q.l)) * 0.06;
    return [html`<div class="vz-row">${SK.map(sketch)}</div>`,
      plot({width: 1150, height: 250, marginLeft: 50, grid: true, x: {label: `${REAL}: posledných ${T} obchodných dní (${rows[0].d} – ${rows[T - 1].d})`, ticks: 0},
        y: {label: "Cena ($)"}, color: {legend: true, domain: VZ.slice(1), range: VZC.slice(1)},
        marks: [...vzCandles(rows, {w: 5}), Plot.dot(hits, {x: "i", y: q => q.h + pad, fill: q => VZ[q.v], r: 6, stroke: "#fff"})]}),
      kpis(VZ.slice(1).map((n, k) => ({l: n, v: String(hits.filter(q => q.v === k + 1).length), s: `za ${T} dní`, c: VZC[k + 1]})))];
  });
  widgets["w-cnn-pat"] = () => mount("w-cnn-pat", {}, () => {
    if (!CNN) return html`<span class="stat">výsledky siete nie sú v tomto súbore</span>`;
    const V = CNN.vzory, M = CNN.vzor.matica;
    const cells = M.flatMap((row, i) => row.map((n, j) => ({t: V[i], p: V[j], n, f: n / Math.max(1, d3.sum(row))})));
    const recall = V.map((v, i) => ({v, r: M[i][i] / Math.max(1, d3.sum(M[i]))}));
    return [
      plot({
        width: 900, height: 290, padding: 0.04, marginLeft: 140, marginBottom: 50, style: {fontSize: "13px"},
        x: {label: "Predpoveď siete", domain: V, type: "band"}, y: {label: "Pravidlo (skutočnosť)", domain: V, type: "band"},
        color: {scheme: "Blues", domain: [0, 1], legend: true, label: "podiel riadku", tickFormat: sk.format(".1f")},
        marks: [Plot.cell(cells, {x: "p", y: "t", fill: "f"}),
                Plot.text(cells, {x: "p", y: "t", text: d => sk.format(",")(d.n), fill: d => d.f > 0.55 ? "white" : "#1b2533", fontSize: 13})]
      }),
      html`<div>${stat("Presnosť na teste 2019–2026:", (100 * CNN.vzor.presnost).toFixed(1) + " %")}${recall.slice(1).map(d => stat(d.v + ":", (100 * d.r).toFixed(0) + " %"))}</div>`
    ];
  });
  widgets["w-cnn-dir"] = () => mount("w-cnn-dir", {}, () => {
    if (!CNN) return html`<span class="stat">výsledky siete nie sú v tomto súbore</span>`;
    const yrs = CNN.smer.roky.map(y => ({rok: String(y.rok), net: y.presnost, base: Math.max(y.vzdy_rast, 1 - y.vzdy_rast)}));
    return [
      plot({
        width: 1000, height: 280, grid: true, x: {label: "Rok testu", type: "band", padding: 0.2},
        y: {label: "Podiel správnych odpovedí", domain: [0.45, 0.65]},
        color: {legend: true, domain: ["presnosť siete", "tipovať vždy väčšinu"], range: [blue, "#bbb"]},
        marks: [Plot.ruleY([0.5], {stroke: red, strokeDasharray: "4,3"}),
                Plot.ruleX(yrs, {x: "rok", y1: "net", y2: "base", stroke: "#c4ccd6", strokeWidth: 3}),
                Plot.dot(yrs, {x: "rok", y: "base", fill: () => "tipovať vždy väčšinu", r: 8}),
                Plot.dot(yrs, {x: "rok", y: "net", fill: () => "presnosť siete", r: 8})]
      }),
      html`<div>${stat("Presnosť siete:", (100 * CNN.smer.presnost).toFixed(1) + " %")}${stat("Podiel rastov v teste:", (100 * CNN.smer.vzdy_rast).toFixed(1) + " %")}${stat("AUC:", CNN.smer.auc.toFixed(3))}</div>`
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

  // ---------- trading rules: where they work, examples, cross-sectional momentum ----------
  const SCAN = cache.scan || null;
  const RULES = Object.keys(STRATS);
  const METRICS = {
    "Sharpe: pravidlo − kúp a drž": v => v.s[2] - v.b[2],
    "Max. prepad: o koľko menší (p. b.)": v => 100 * (v.s[3] - v.b[3]),
    "Výnos p.a.: pravidlo − kúp a drž (p. b.)": v => 100 * (v.s[0] - v.b[0])
  };
  widgets["w-scan"] = () => mount("w-scan", {
    per: Inputs.select(SCAN ? Object.keys(SCAN) : [], {label: "Obdobie"}),
    met: wide(Inputs.select(Object.keys(METRICS), {label: "Porovnanie"}), "span")
  }, ({per, met}) => {
    if (!SCAN) return html`<span class="stat">prehľad pravidiel nie je v tomto súbore</span>`;
    const f = METRICS[met], tab = SCAN[per], ticks = Object.keys(tab);
    const cells = ticks.flatMap(t => RULES.map(r => ({t, r, v: f(tab[t][r])})));
    const lim = d3.max(cells, d => Math.abs(d.v)) || 1;
    const wins = RULES.map(r => ({r, n: ticks.filter(t => f(tab[t][r]) > 0).length}));
    const short = r => r.replace(": návrat k priemeru", "").replace(": návrat", "").replace("Cielená volatilita", "Cielená vol.");
    return [
      plot({
        width: 1150, height: 296, padding: 0.03, marginLeft: 72, marginBottom: 42, style: {fontSize: "11px"},
        x: {label: "Pravidlo", type: "band", domain: RULES, tickFormat: short}, y: {label: "Akcia", type: "band", domain: ticks},
        color: {type: "diverging", scheme: "RdYlGn", domain: [-lim, lim], legend: true, label: met, tickFormat: sk.format(".1f")},
        marks: [Plot.cell(cells, {x: "r", y: "t", fill: "v"}),
                Plot.text(cells, {x: "r", y: "t", text: d => sk.format(met.startsWith("Sharpe") ? "+.2f" : "+.0f")(d.v), fontSize: 11,
                                  fill: d => Math.abs(d.v) > 0.62 * lim ? "white" : "#1b2533"})]
      }),
      html`<div class="wins">Lepšie ako kúp a drž (z ${ticks.length}): ${wins.map(w => html`<span>${short(w.r)} <b>${w.n}</b></span>`)}</div>`
    ];
  });

  const EXAMPLES = {
    "JPM 2007–2012 · RSI 14: návrat (kríza bánk)": ["JPM", "RSI 14: návrat", 2007, 2012],
    "INTC 2020–2026 · SMA 50/200 (dlhý pokles)": ["INTC", "SMA 50/200", 2020, 2026],
    "PFE 2020–2026 · Momentum 12–1": ["PFE", "Momentum 12–1", 2020, 2026],
    "CAT 2007–2012 · Cena nad SMA 200": ["CAT", "Cena nad SMA 200", 2007, 2012],
    "XOM 2013–2019 · RSI 14: návrat (bočný trh)": ["XOM", "RSI 14: návrat", 2013, 2019],
    "MSFT 2007–2012 · Bollinger (bočný trh)": ["MSFT", "Bollinger: návrat k priemeru", 2007, 2012],
    "AAPL 2007–2026 · SMA 50/200 (rastúca akcia: prehrá)": ["AAPL", "SMA 50/200", 2007, 2026],
    "vlastný výber": null
  };
  widgets["w-strat"] = () => mount("w-strat", {
    ex: wide(Inputs.select(Object.keys(EXAMPLES), {label: "Príklad"}), "span"),
    t: Inputs.select(DATA && DATA.all ? Object.keys(DATA.all.c) : [], {label: "Akcia (vlastný)"}),
    r: wide(Inputs.select(RULES, {label: "Pravidlo (vlastný)", format: s => s.replace(" k priemeru", "").replace("Cielená volatilita", "Cielená vol.")}), "auto"),
    y0: range([2007, 2025], 1, 2007, "Od roku (vlastný)"),
    y1: range([2008, 2026], 1, 2026, "Do roku (vlastný)")
  }, ({ex, t, r, y0, y1}) => {
    if (!DATA || !DATA.all) return html`<span class="stat">skutočné dáta nie sú v tomto súbore</span>`;
    if (EXAMPLES[ex]) [t, r, y0, y1] = EXAMPLES[ex];
    const c = DATA.all.c[t], dates = DATA.all.d, pos = STRATS[r](c), [a, b] = yearIndex(dates, y0, Math.max(y0, y1));
    const bt = backtest(c, pos, a, b, ib01Returns(dates)), ps = perf(bt.rs, IB01_RATE), pb = perf(bt.rb, IB01_RATE);
    let e = 1, h = 1, pe = 1, ph = 1;
    const rows = bt.rs.map((rs, k) => {
      e *= 1 + rs; h *= 1 + bt.rb[k]; pe = Math.max(pe, e); ph = Math.max(ph, h);
      return {x: new Date(dates[a + 1 + k]), e: 100 * e, h: 100 * h, de: e / pe - 1, dh: h / ph - 1, p: pos[a + k]};
    });
    const pct = v => sk.format("+.1f")(100 * v) + " %";
    return [
      pickPlot("w-strat", ["Kúp a drž", r], ["#333", red], on => ({
        width: 1150, height: 150, grid: true, marginLeft: 52, marginRight: 20, x: {axis: null}, y: {label: "Hodnota 100 vložených (log)", type: "log"},
        color: {legend: true, domain: ["Kúp a drž", r], range: ["#333", red]},
        marks: [Plot.line(on("Kúp a drž") ? rows : [], {x: "x", y: "h", stroke: () => "Kúp a drž"}),
                Plot.line(on(r) ? rows : [], {x: "x", y: "e", stroke: () => r, strokeWidth: 2})]
      })),
      plot({
        width: 1150, height: 30, x: {axis: null}, y: {axis: null}, marginTop: 4, marginBottom: 4, marginLeft: 52, marginRight: 20,
        marks: [Plot.tickX(rows.filter(d => d.p > 0), {x: "x", stroke: blue, strokeOpacity: 0.35}),
                Plot.text(["dni v\nakcii"], {frameAnchor: "left", textAnchor: "end", dx: -8, fontSize: 11, lineHeight: 1.05, fill: "#4f5b6b"})]
      }),
      plot({
        width: 1150, height: 108, grid: true, marginLeft: 52, marginRight: 20, x: {label: "Dátum", ticks: 8}, y: {label: "Prepad (%)", tickFormat: v => sk.format(".0f")(100 * v) + " %"},
        marks: [Plot.areaY(rows, {x: "x", y: "dh", fill: "#333", fillOpacity: 0.15}), Plot.line(rows, {x: "x", y: "de", stroke: red, strokeWidth: 1.5}), Plot.ruleY([0])]
      }),
      html`<div>${stat(`${t}, ${y0}–${y1}:`, r)}${stat("Výnos:", `${pct(ps.cagr)} vs ${pct(pb.cagr)}`)}${stat("Sharpe:", `${ps.sharpe.toFixed(2)} vs ${pb.sharpe.toFixed(2)}`)}${stat("Prepad:", `${pct(ps.mdd)} vs ${pct(pb.mdd)}`)}${stat("V akcii:", sk.format(".0f")(100 * bt.expo) + " % dní")}</div>`
    ];
  });

  widgets["w-xsmom"] = () => mount("w-xsmom", {
    k: range([1, 9], 1, 5, "Počet najlepších k"),
    lb: wide(Inputs.select(["12 mesiacov (bez posledného)", "6 mesiacov", "3 mesiace"], {label: "Výnos za", format: s => s.replace("mesiacov (bez", "mes. (bez")}), "auto"),
    od: range([2007, 2024], 1, 2007, "Od roku")
  }, ({k, lb, od}) => {
    if (!DATA || !DATA.all) return html`<span class="stat">skutočné dáta nie sú v tomto súbore</span>`;
    const C = Object.values(DATA.all.c), names = Object.keys(DATA.all.c), dates = DATA.all.d;
    const [L, skip] = lb.startsWith("12") ? [252, 21] : lb.startsWith("6") ? [126, 0] : [63, 0];
    const first = Math.max(L, dates.findIndex(d => +d.slice(0, 4) >= od));
    const N = C.length, rows = [], rM = [], rW = [], picks = {};
    let wM = new Array(N).fill(0), wW = new Array(N).fill(0), eM = 1, eW = 1, pkM = 1, pkW = 1, ddM = 0, ddW = 0, hold = [];
    // both portfolios: new weights every 21 days, cost 0.1 % of purchases and sales, weights drift in between
    const day = (w, next, i) => { const fee = next ? 0.001 * d3.sum(next, (x, j) => Math.abs(x - w[j])) : 0, g = (next || w).map((x, j) => x * C[j][i + 1] / C[j][i]), s = d3.sum(g); return [(1 - fee) * s - 1, g.map(x => x / s)]; };
    for (let i = first; i < dates.length - 1; i++) {
      let nM = null, nW = null, rm, rw;
      if ((i - first) % 21 === 0) {
        hold = d3.sort(C.map((c, j) => ({j, s: c[i - skip] / c[i - L] - 1})), d => -d.s).slice(0, k).map(d => d.j);
        nM = C.map((_, j) => hold.includes(j) ? 1 / k : 0); nW = C.map(() => 1 / N);
        hold.forEach(j => { picks[names[j]] = (picks[names[j]] || 0) + 1; });
      }
      [rm, wM] = day(wM, nM, i); [rw, wW] = day(wW, nW, i);
      eM *= 1 + rm; eW *= 1 + rw; rM.push(rm); rW.push(rw);
      pkM = Math.max(pkM, eM); pkW = Math.max(pkW, eW); ddM = Math.min(ddM, eM / pkM - 1); ddW = Math.min(ddW, eW / pkW - 1);
      rows.push({x: new Date(dates[i + 1]), m: 100 * eM, w: 100 * eW});
    }
    const pm = perf(rM, IB01_RATE), pw = perf(rW, IB01_RATE), pct = v => sk.format("+.1f")(100 * v) + " %";
    const top = d3.sort(Object.entries(picks), d => -d[1]).slice(0, 5).map(d => d[0]).join(", ");
    return [
      pickPlot("w-xsmom", ["1/N všetkých 18", `${k} najlepších (momentum)`], ["#333", red], on => ({
        width: 1150, height: 225, grid: true, x: {label: "Dátum"}, y: {label: "Hodnota 100 vložených (log)", type: "log"},
        color: {legend: true, domain: [`${k} najlepších (momentum)`, "1/N všetkých 18"], range: [red, "#333"]},
        marks: [Plot.line(on("1/N všetkých 18") ? rows : [], {x: "x", y: "w", stroke: () => "1/N všetkých 18"}),
                Plot.line(on(`${k} najlepších (momentum)`) ? rows : [], {x: "x", y: "m", stroke: () => `${k} najlepších (momentum)`, strokeWidth: 2})]
      })),
      html`<div>${stat("Výnos p.a.:", `${pct(pm.cagr)} vs ${pct(pw.cagr)}`)}${stat("Sharpe:", `${pm.sharpe.toFixed(2)} vs ${pw.sharpe.toFixed(2)}`)}${stat("Max. prepad:", `${pct(pm.mdd)} vs ${pct(pw.mdd)}`)}${stat("Najčastejšie vybrané:", top)}</div>`
    ];
  });

  // ---------- portfolio methods on 18 stocks (data precomputed at build) ----------
  const PF = cache.pf || null, PFW = cache.pfWin || null;
  const PF_COLORS = {"1/N": "#333", "Min. rozptyl": blue, "Min. rozptyl + zmrštenie": "#6a4fb3", "Max Sharpe": red,
                     "Inverzná volatilita": "#e09a00", "Risk parity": green, "HRP": "#0a9bd6"};
  widgets["w-hrp"] = () => mount("w-hrp", {
    per: Inputs.select(PFW ? Object.keys(PFW) : [], {label: "Obdobie", value: "2020–2026"}),
    ord: wide(Inputs.select(["podľa zhlukov (HRP)", "pôvodné"], {label: "Poradie v mape"}), "auto")
  }, ({per, ord}) => {
    if (!PFW) return html`<span class="stat">dáta nie sú v tomto súbore</span>`;
    const W = PFW[per], names = W.names, order = ord.startsWith("podľa") ? W.order : d3.range(names.length);
    const pos = new Map(W.order.map((i, k) => [i, k])), segs = [];
    const walk = node => {
      if (node.leaf !== undefined) return {x: pos.get(node.leaf), y: 0};
      const a = walk(node.l), b = walk(node.r);
      segs.push({x1: a.x, y1: a.y, x2: a.x, y2: node.h}, {x1: b.x, y1: b.y, x2: b.x, y2: node.h}, {x1: a.x, y1: node.h, x2: b.x, y2: node.h});
      return {x: (a.x + b.x) / 2, y: node.h};
    };
    walk(W.tree);
    const cells = order.flatMap(i => order.map(j => ({a: names[i], b: names[j], v: W.corr[i][j]})));
    const lab = order.map(i => names[i]);
    const top = d3.sort(names.map((n, i) => ({n, w: W.w["HRP"][i]})), d => -d.w).slice(0, 4);
    return [
      html`<div class="row">${plot({
        width: 470, height: 292, marginLeft: 44, marginBottom: 64, x: {domain: [-0.5, names.length - 0.5], ticks: d3.range(names.length), tickFormat: k => names[W.order[k]], tickRotate: -60, label: "Akcia"},
        y: {label: "Vzdialenosť zhlukov", grid: true},
        marks: [Plot.link(segs, {x1: "x1", y1: "y1", x2: "x2", y2: "y2", stroke: blue, strokeWidth: 1.6})]
      })}${plot({
        width: 620, height: 292, padding: 0, marginLeft: 72, marginBottom: 64, style: {fontSize: "11px"},
        x: {domain: lab, type: "band", tickRotate: -60, label: "Akcia"}, y: {domain: lab, type: "band", label: "Akcia"},
        color: {scheme: "RdBu", domain: [-1, 1], reverse: true, legend: true, label: "korelácia", tickFormat: sk.format(".1f")},
        marks: [Plot.cell(cells, {x: "b", y: "a", fill: "v"})]
      })}</div>`,
      html`<div>${stat("Najväčšie váhy HRP:", top.map(d => `${d.n} ${sk.format(".0f")(100 * d.w)} %`).join(", "))}</div>`
    ];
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

  // ---------- rebalancing of two stocks to 60/40: quarterly, at a threshold, never ----------
  // weights are checked at the daily close and traded at that close; cost of a trade = cost × sum |Δw|, as in pfBacktest
  function rebalance(all, A, B, from, rule, band = 5, cost = 0.001, target = 0.6, start = 10000) {
    const a = all.c[A], b = all.c[B], dates = all.d, i0 = dates.findIndex(d => +d.slice(0, 4) >= from);
    const quarter = d => Math.floor((+d.slice(5, 7) - 1) / 3);
    let v = start * (1 - cost), w = target, fees = start * cost, turn = 0, trades = 0;
    const rows = [{d: dates[i0], w, v}];
    for (let i = i0 + 1; i < dates.length; i++) {
      const ga = a[i] / a[i - 1], gb = b[i] / b[i - 1], g = w * ga + (1 - w) * gb;
      v *= g; w = w * ga / g;
      const last = i + 1 < dates.length && quarter(dates[i]) !== quarter(dates[i + 1]);   // last trading day of a quarter
      if (rule === "q" ? last : rule === "band" ? Math.abs(w - target) * 100 > band : false) {
        const tv = 2 * Math.abs(w - target);
        turn += tv; trades++; fees += cost * tv * v; v *= 1 - cost * tv; w = target;
      }
      rows.push({d: dates[i], w, v});
    }
    const p = perf(rows.slice(1).map((r, i) => r.v / rows[i].v - 1));
    return {rows, v, fees, trades, turnover: turn / ((rows.length - 1) / 252), vol: p.vol, mdd: p.mdd};
  }
  widgets["w-rebal"] = () => {
    const names = DATA && DATA.all ? Object.keys(DATA.all.c) : [];
    mount("w-rebal", {
      A: wide(Inputs.select(names, {label: "Akcia A (60 %)", value: "MSFT"}), "auto"),
      B: wide(Inputs.select(names, {label: "Akcia B (40 %)", value: "KO"}), "auto"),
      from: wide(Inputs.select([2007, 2009, 2013, 2020], {label: "Od roku", value: 2009, format: String}), "auto"),
      band: wide(range([2, 20], 1, 10, "Hranica ± p. b."), "auto")
    }, ({A, B, from, band}) => {
      if (!names.length) return html`<span class="stat">skutočné dáta nie sú v tomto súbore</span>`;
      if (A === B) return html`<span class="stat">zvoľte dve rôzne akcie</span>`;
      const V = [["Štvrťročne", blue, rebalance(DATA.all, A, B, from, "q")],
                 [`Hranica ±${band} p. b.`, green, rebalance(DATA.all, A, B, from, "band", band)],
                 ["Kúp a drž", red, rebalance(DATA.all, A, B, from, "hold")]];
      const n = V[0][2].rows.length;
      const pts = V.flatMap(([k, , r]) => r.rows.filter((_, i) => i % 5 === 0 || i === n - 1).map(x => ({x: new Date(x.d), w: 100 * x.w, k})));
      const eur = v => sk.format(",.0f")(v), pct = sk.format(".1f");
      return html`<div class="row">${pickPlot("w-rebal", V.map(x => x[0]), V.map(x => x[1]), on => ({
        width: 560, height: 184, grid: true, x: {label: "Dátum", ticks: 6}, y: {label: `Váha akcie A: ${A} (%)`, ticks: 5},
        color: {domain: V.map(x => x[0]), range: V.map(x => x[1]), legend: true},
        marks: [Plot.ruleY([60], {stroke: "#8a94a3", strokeDasharray: "4,4"}), Plot.line(pts.filter(q => on(q.k)), {x: "x", y: "w", stroke: "k", strokeWidth: 1.8})]
      }))}<table class="pftab"><thead><tr><th>10 000 € na začiatku</th><th>Koniec po nákladoch</th><th>Obrat za rok</th><th>Dni s obchodom</th><th>Náklady spolu</th><th>Koniec: váha A (%)</th><th>Volat. (%)</th><th>Prepad (%)</th></tr></thead><tbody>
        ${V.map(([k, c, r]) => html`<tr><td><span class="sw" style=${`background:${c}`}></span>${k}</td><td>${eur(r.v)} €</td><td>${sk.format(".2f")(r.turnover)}×</td><td>${r.trades}</td><td>${eur(r.fees)} €</td><td>${pct(100 * r.rows[n - 1].w)}</td><td>${pct(100 * r.vol)}</td><td>${pct(100 * r.mdd).replace("-", "−")}</td></tr>`)}
      </tbody></table></div>`;
    });
  };

  // ---------- S&P 500: nine sector funds and a government bond with a fixed rate, all rebalancing methods ----------
  const SP = typeof window !== "undefined" ? window.SP500 : null;
  const SPN = ["XLK", "XLF", "XLE", "XLV", "XLP", "XLY", "XLI", "XLB", "XLU"], BOND = "IB01";
  const SPL = {XLK: "Technológie", XLF: "Financie", XLE: "Energetika", XLV: "Zdravotníctvo", XLP: "Základná spotreba", XLY: "Zbytná spotreba",
               XLI: "Priemysel", XLB: "Materiály", XLU: "Verejné služby", [BOND]: "IB01"};
  const SPC = ["rgb(0,85,150)", "#e09c00", "#6b4fb3", "#1f9e74", "#0a9bd6", "rgb(250,0,75)", "#8c5a2b", "#7a8799", "#b8c400", "#d9dee6"];
  // [name, color, schedule (none | Y | Q | M | band | Qband), source of the stock weights, what it does]
  const SPM = [
    ["Kúp a drž", "rgb(250,0,75)", "none", "1/N", "Nakúpi podľa cieľa a už neobchoduje; váhy menia ceny."],
    ["Ročne", "#c58af0", "Y", "1/N", "Na konci roka vráti pevné cieľové váhy."],
    ["Štvrťročne", "#6b4fb3", "Q", "1/N", "Na konci štvrťroka vráti pevné cieľové váhy."],
    ["Mesačne (pevný pomer)", "#333333", "M", "1/N", "Na konci mesiaca vráti pevné cieľové váhy."],
    ["Hranica", "#1f9e74", "band", "1/N", "Obchoduje v deň, keď sa niektorá váha odchýli o viac než hranica."],
    ["Kvartál + hranica", "#7cc9a8", "Qband", "1/N", "Hranicu kontroluje len na konci štvrťroka."],
    ["Inverzná volatilita", "#e09c00", "M", "Inverzná volatilita", "Váha úmerná 1/volatilita za 250 dní: pokojný sektor dostane viac."],
    ["Risk parity", "#f2c14e", "M", "Risk parity", "Každý sektor prispieva k riziku rovnako (kovariancie za 250 dní)."],
    ["HRP", "#9c6b00", "M", "HRP", "Zhlukuje podobné sektory a riziko delí po vetvách stromu."],
    ["Min. rozptyl", "rgb(0,85,150)", "M", "Min. rozptyl", "Váhy s najmenším rozptylom portfólia za 250 dní."],
    ["Max Sharpe", "#4d9de0", "M", "Max Sharpe", "Váhy s najvyšším pomerom výnosu a rizika za 250 dní."],
    ["Momentum", "#b3003c", "M", "Momentum", "Najviac do sektorov s najvyšším 12-mesačným výnosom (bez posledného mesiaca)."],
    ["Protitrend", "#0a9bd6", "M", "Protitrend", "Najviac do sektorov s najnižším 12-mesačným výnosom (bez posledného mesiaca)."],
    ["Cielená volatilita", "#146c4f", "M", "Cielená volatilita", "Pri 60-dňovej volatilite nad 12 % presunie časť akcií do IB01."],
    ["Trend SMA 200", "#8c5a2b", "M", "Trend SMA 200", "Sektor pod 200-dňovým priemerom nahradí IB01."]];
  const NN = "Neurónová sieť";
  const spFrom = (data, m) => m[3].startsWith("N") && data.nn ? data.nn.start : 0;     // the network trades from 2006-12-29 on
  const SP_SOURCES = [...new Set(SPM.map(m => m[3]))];
  // weights of the nine funds from the closes of the days t-249..t; a sum below 1 leaves the rest to the bond
  function spTarget(src, C, t) {
    const n = C.length, ret = (c, i) => c[i] / c[i - 1] - 1, eq = C.map(() => 1 / n);
    if (src === "1/N") return eq;
    if (PF_METHODS[src]) { const {mu, S} = meanCov(d3.range(t - 248, t + 1).map(i => C.map(c => ret(c, i)))); return PF_METHODS[src](mu, S); }
    if (src === "Momentum" || src === "Protitrend") {
      const m = C.map(c => c[t - 21] / c[t - 249]), o = d3.sort(d3.range(n), k => src === "Momentum" ? -m[k] : m[k]), w = new Array(n).fill(0);
      o.forEach((k, r) => { w[k] = 2 * (n - 1 - r) / (n * (n - 1)); });
      return w;
    }
    if (src === "Cielená volatilita") {
      const vol = d3.deviation(d3.range(t - 59, t + 1), i => d3.mean(C, c => ret(c, i))) * Math.sqrt(252);
      return eq.map(x => x * Math.min(1, 0.12 / vol));
    }
    return C.map(c => c[t] > d3.mean(c.slice(t - 199, t + 1)) ? 1 / n : 0);     // Trend SMA 200
  }
  // starts and trades at the close of the last trading day of a month; weights come from data up to the day before (data.w)
  function spRun(data, method, i0, i1, {bond = 0.2, rate = IB01_RATE, band = 0.05, start = 100000, cost = 0.001, log = false} = {}) {
    const [, , sched, src] = method, C = SPN.map(k => data.c[k]), n = C.length, d = data.d, T = data.t;
    const full = i => { const s = (src === "1/N" ? C.map(() => 1 / n) : data.w[src][i]).map(x => (1 - bond) * x); return [...s, 1 - d3.sum(s)]; };
    const base = full(i0), h = new Float64Array(n + 1), vs = [], trades = [], ws = [];
    let v = start * (1 - cost), fees = start * cost, turn = 0, peak = start, mdd = 0;
    for (let j = 0; j <= n; j++) h[j] = v * base[j];
    vs.push(v);
    const yq = x => x.slice(0, 4) + Math.floor((+x.slice(5, 7) - 1) / 3);
    if (log) { trades.push({i: i0, before: null, w: base, v}); ws.push({i: i0, w: base}); }
    for (let i = i0 + 1; i <= i1; i++) {
      v = 0;
      for (let j = 0; j < n; j++) { h[j] *= C[j][i] / C[j][i - 1]; v += h[j]; }
      h[n] *= Math.exp(Math.log(1 + rate) * (T[i] - T[i - 1]) / 365); v += h[n];
      const mEnd = i < i1 && d[i].slice(0, 7) !== d[i + 1].slice(0, 7);
      let go = false;
      if (sched === "M") go = mEnd;
      else if (sched === "Y") go = mEnd && d[i].slice(0, 4) !== d[i + 1].slice(0, 4);
      else if (sched === "Q") go = mEnd && yq(d[i]) !== yq(d[i + 1]);
      else if (sched !== "none") {
        let dev = 0;
        for (let j = 0; j <= n; j++) dev = Math.max(dev, Math.abs(h[j] / v - base[j]));
        go = dev > band && (sched === "band" ? i < i1 : mEnd && yq(d[i]) !== yq(d[i + 1]));
      }
      if (go) {
        const w = sched === "M" ? full(i) : base, before = log ? Array.from(h) : null;
        let tv = 0;
        for (let j = 0; j <= n; j++) tv += Math.abs(w[j] - h[j] / v);
        fees += cost * tv * v; turn += tv; v *= 1 - cost * tv;
        for (let j = 0; j <= n; j++) h[j] = v * w[j];
        if (log) trades.push({i, before, w, v});
      }
      if (log && mEnd) ws.push({i, w: Array.from(h, x => x / v)});
      if (v > peak) peak = v;
      mdd = Math.min(mdd, v / peak - 1);
      vs.push(v);
    }
    return {v, fees, mdd, vs, trades, ws, turnover: turn / ((i1 - i0) / 252)};
  }
  const cvar5 = rs => { const x = d3.sort(rs), k = Math.ceil(0.05 * x.length); return -d3.mean(x.slice(0, k)); };
  const dayReturns = r => r.vs.slice(1).map((v, i) => v / r.vs[i] - 1);
  const spTimes = data => { if (!data.t) data.t = data.d.map(x => Date.parse(x) / 864e5); return data; };
  const spIndex = (data, y0, y1) => [d3.bisectLeft(data.d, y0 + "-01-01") - 1, d3.bisectRight(data.d, y1 + "-12-31") - 1];
  // 5-year windows (1260 trading days) that start at the ends of quarters from 1999-12-31 on: share with a higher end than buy and hold
  function spWindows(data, o) {
    const d = data.d, starts = d3.range(0, d.length - 1260).filter(i => d[i] >= "1999-12-31" && d[i].slice(0, 7) !== d[i + 1].slice(0, 7) && +d[i].slice(5, 7) % 3 === 0);
    const res = SPM.map(m => starts.map(i => i < spFrom(data, m) ? null : spRun(data, m, i, i + 1260, o)));
    const part = r => r.map((x, i) => x ? [x, res[0][i]] : null).filter(Boolean);
    return {n: starts.length, d: starts.map(i => d[i]), diff: res.map(r => r.map((x, i) => x ? 100 * (x.v / res[0][i].v - 1) : null)),
            win: res.map(r => d3.mean(part(r), ([x, y]) => x.v > y.v)), dd: res.map(r => d3.mean(part(r), ([x, y]) => x.mdd > y.mdd))};
  }
  const spInputs = () => ({
    start: wide(Inputs.number([1000, 10000000], {label: "Vklad (€)", value: 100000, step: 1000}), "auto"),
    bond: wide(range([0, 80], 5, 20, "Podiel IB01 (%)"), "auto"),
    rate: wide(range([0, 6], 0.1, 4.3, "IB01 (% p. a.)"), "auto"),
    band: wide(range([1, 15], 1, 5, "Hranica ± p. b."), "auto")
  });
  const spOpt = ({start, bond, rate, band}) => ({start: start > 0 ? start : 100000, bond: bond / 100, rate: rate / 100, band: band / 100});
  const spEur = v => sk.format(",.0f")(v).replace("-", "−") + "\u00a0€", spP = v => sk.format(".1f")(100 * v).replace("-", "−");

  widgets["w-sphow"] = () => {
    let runKey = null, r = null, last = null;
    const pos = wide(range([0, 100], 0.1, 50, "Obchod (%)"), "auto");
    const step = k => { const n = last.trades.length; if (n < 2) return; const cur = Math.round(pos.value / 100 * (n - 1)); pos.value = Math.min(100, Math.max(0, 100 * (cur + k) / (n - 1))); pos.dispatchEvent(new Event("input", {bubbles: true})); };
    mount("w-sphow", {
      m: wide(Inputs.select(SPM.map(x => x[0]), {label: "Metodika", value: "Momentum"}), "auto"),
      pos, ...spInputs()
    }, ({m, pos, ...o}) => {
      if (!SP) return html`<span class="stat">dáta S&P 500 nie sú v tomto súbore</span>`;
      spTimes(SP);
      const M = SPM.find(x => x[0] === m), [j0, i1] = spIndex(SP, "2000", "2026"), i0 = Math.max(j0, spFrom(SP, M)), k = m + JSON.stringify(o);
      if (k !== runKey) { r = spRun(SP, M, i0, i1, {...spOpt(o), log: true}); runKey = k; last = r; }
      const q = Math.round(pos / 100 * (r.trades.length - 1)), t = r.trades[q], v0 = t.before ? d3.sum(t.before) : null, all = [...SPN, BOND];
      const bars = all.flatMap((a, j) => [...(t.before ? [{a: SPL[a], y: 100 * t.before[j] / v0, k: "pred"}] : []), {a: SPL[a], y: 100 * t.w[j], k: "po"}]);
      const btn = (txt, f) => { const b = html`<button type="button">${txt}</button>`; b.onclick = f; return b; };
      return html`<div class="rule"><b>${m}:</b> ${M[4]} <span class="nav">${btn("◀", () => step(-1))} <b>${dateLabel(new Date(SP.d[t.i]))}</b> (${q + 1} / ${r.trades.length}) ${btn("▶", () => step(1))}</span></div>
        <div class="row">${plot({
          width: 500, height: 262, marginLeft: 132, marginBottom: 36, x: {label: "Váha (%)", grid: true, ticks: 6}, fy: {label: null, domain: all.map(a => SPL[a]), padding: 0.18}, y: {axis: null, domain: ["pred", "po"]},
          color: {domain: ["pred", "po"], range: ["#b5bfcc", "rgb(0,85,150)"], legend: true}, marginRight: 14, fyAxis: "left",
          marks: [Plot.axisFy({anchor: "left", label: null, tickSize: 0}), Plot.barX(bars, {x: "y", y: "k", fy: "a", fill: "k"}), Plot.ruleX([0])]
        })}<table class="pftab"><thead><tr><th>Aktívum</th><th>Pred (€)</th><th>Pred (%)</th><th>Cieľ (%)</th><th>Po (€)</th><th>Obchod</th></tr></thead><tbody>
        ${all.map((a, j) => { const b = t.before ? t.before[j] : 0, x = t.v * t.w[j], dx = x - b;
          return html`<tr><td><span class="sw" style=${`background:${SPC[j]}`}></span>${SPL[a]}</td><td>${t.before ? spEur(b) : "–"}</td><td>${t.before ? spP(b / v0) : "–"}</td><td>${spP(t.w[j])}</td><td>${spEur(x)}</td><td class=${dx > 0.5 ? "buy" : dx < -0.5 ? "sell" : ""}>${Math.abs(dx) < 0.5 ? "–" : (dx > 0 ? "kúpiť " : "predať ") + spEur(Math.abs(dx))}</td></tr>`; })}
        <tr class="sel"><td>Spolu</td><td>${t.before ? spEur(v0) : "–"}</td><td></td><td>100,0</td><td>${spEur(t.v)}</td><td>${t.before ? "náklad " + spEur(v0 - t.v) : "nákup"}</td></tr></tbody></table></div>
        ${plot({
          width: 960, height: 116, marginBottom: 36, x: {label: "Dátum", ticks: 10}, y: {label: "Váhy v čase (%)", domain: [0, 100], ticks: 3},
          color: {domain: all, range: SPC},
          marks: [Plot.areaY(r.ws.flatMap(({i, w}) => w.map((y, j) => ({x: new Date(SP.d[i]), y: 100 * y, n: all[j]}))), {x: "x", y: "y", fill: "n", order: all, curve: "step-after"}),
                  Plot.ruleX([new Date(SP.d[t.i])], {stroke: "#fff", strokeWidth: 5}), Plot.ruleX([new Date(SP.d[t.i])], {stroke: "#111", strokeWidth: 2})]
        })}`;
    });
  };

  widgets["w-spcmp"] = () => {
    let key = null, W = null;
    mount("w-spcmp", {
      ...spInputs(),
      per: wide(Inputs.select(["2000–2026", "2007–2026", "2000–2009", "2007–2009", "2010–2019", "2020–2026"], {label: "Obdobie"}), "auto"),
      sel: wide(Inputs.select(SPM.map(x => x[0]), {label: "Zvýrazniť", value: "Mesačne (pevný pomer)"}), "auto")
    }, ({per, sel, ...o}) => {
      if (!SP) return html`<span class="stat">dáta S&P 500 nie sú v tomto súbore</span>`;
      spTimes(SP);
      const [i0, i1] = spIndex(SP, ...per.split("–")), opt = spOpt(o), d = SP.d;
      const spy = {vs: d3.range(i0, i1 + 1).map(i => opt.start * 0.999 * SP.c.SPY[i] / SP.c.SPY[i0])};
      spy.v = spy.vs.at(-1); spy.turnover = 0; spy.fees = opt.start * 0.001;
      let pk = opt.start; spy.mdd = d3.min(spy.vs, v => { pk = Math.max(pk, v); return v / pk - 1; });
      const V = [["S&P 500 (SPY)", "#9aa5b3", spy], ...SPM.filter(m => i0 >= spFrom(SP, m)).map(m => [m[0], m[1], spRun(SP, m, i0, i1, opt)])];
      const k = JSON.stringify([opt.bond, opt.rate, opt.band]);
      if (k !== key) { W = spWindows(SP, opt); key = k; }
      const s = SPM.findIndex(m => m[0] === sel), f = sk.format(".1f"), pc = v => sk.format(".0f")(100 * v) + "\u00a0%";
      const val = pickPlot("w-spcmp", V.map(x => x[0]), V.map(x => x[1]), on => ({
        width: 470, height: 250, grid: true, marginLeft: 46, x: {label: "Dátum", ticks: 5}, y: {label: "Hodnota (tis. €, log)", type: "log"},
        marks: [Plot.line(V.flatMap(([n, c, r]) => r.vs.map((v, i) => i % 8 === 0 || i === i1 - i0 ? {x: new Date(d[i0 + i]), y: v / 1000, n, c} : null).filter(q => q && on(q.n))),
          {x: "x", y: "y", z: "n", stroke: "c", strokeWidth: q => q.n === sel || q.n === "Kúp a drž" ? 2.8 : 0.9, strokeOpacity: q => q.n === sel || q.n === "Kúp a drž" || q.n === "S&P 500 (SPY)" ? 1 : 0.55})]
      }));
      const win = plot({
        width: 470, height: 172, grid: true, marginLeft: 46, x: {label: "Začiatok 5-ročného okna", ticks: 6}, y: {label: `${sel} oproti kúp a drž (%)`, ticks: 5},
        marks: [Plot.rectY(W.diff[s].map((y, i) => ({x: new Date(W.d[i]), y})).filter(q => q.y !== null), {x1: "x", x2: q => new Date(+q.x + 91 * 864e5), y1: 0, y2: "y", fill: q => q.y > 0 ? green : red}), Plot.ruleY([0], {stroke: "#4f5b6b"})]
      });
      const R = V.map(([n, c, r], q) => ({n, c, r, q, p: perf(dayReturns(r), opt.rate), cv: cvar5(dayReturns(r))}));
      const best = {v: d3.max(R, x => x.r.v), s: d3.max(R, x => x.p.sharpe), m: d3.max(R, x => x.r.mdd), vol: d3.min(R, x => x.p.vol)};
      const B = (ok, t) => ok ? html`<b class="top">${t}</b>` : t;
      return html`<div class="row"><div>${val}${win}</div><table class="pftab"><thead><tr><th>${per}</th><th>Koniec</th><th>p. a. (%)</th><th>Volat. (%)</th><th>CVaR (%)</th><th>Prepad (%)</th><th>Sharpe nad IB01</th><th>Obrat/rok</th><th>Náklady</th><th>Okná: vyšší koniec</th><th>Okná: menší prepad</th></tr></thead><tbody>
        ${R.map(({n, c, r, q, p, cv}) => html`<tr class=${n === sel ? "sel" : ""}><td><span class="sw" style=${`background:${c}`}></span>${n}</td><td>${B(r.v === best.v, spEur(r.v))}</td><td>${f(100 * p.cagr)}</td><td>${B(p.vol === best.vol, f(100 * p.vol))}</td><td>${sk.format(".2f")(100 * cv)}</td><td>${B(r.mdd === best.m, spP(r.mdd))}</td><td>${B(p.sharpe === best.s, sk.format(".2f")(p.sharpe))}</td><td>${sk.format(".2f")(r.turnover)}×</td><td>${spEur(r.fees)}</td><td>${q < 2 ? "–" : pc(W.win[q - 1])}</td><td>${q < 2 ? "–" : pc(W.dd[q - 1])}</td></tr>`)}
      </tbody></table></div>`;
    });
  };

  // ---------- procedures of published papers, trained P/E limits, the inverted yield curve ----------
  const ART = typeof window !== "undefined" ? window.ARTICLES : null;
  const ARTC = {"MLP": "#f2cf8a", "CNN": "#c9a27e", "TCN": "#d8cb5c", "LSTM": "#7cc9a8", "GRU": "#eb8be6", "Transformer": "#b6a5e0",
                "MLP + P/E a krivka": "#e09c00", "CNN + P/E a krivka": "#8c5a2b", "TCN + P/E a krivka": "#8f7f00", "LSTM + P/E a krivka": "#1f9e74", "GRU + P/E a krivka": "#d100c9",
                "Transformer + P/E a krivka": "#6b4fb3", "1/10 mesačne": "#222222", "Kúp a drž S&P 500 (SPY)": "rgb(250,0,75)", "P/E a EPS (index)": "rgb(0,85,150)"};
  // the candlestick weight network (sviecky_vahy/cnn_sviecky_vahy.py): one more row, the same periods; trained on stocks, tested on sector ETFs
  const CSV = typeof window !== "undefined" ? window.CNNSV : null;
  if (ART && CSV) {
    ARTC[CSV.name] = "#0a9bd6";
    for (const B of Object.values(ART.modes)) {
      B.lines[CSV.name] = CSV.line; B.top[CSV.name] = CSV.top;
      for (const p of Object.keys(B.stats)) { B.stats[p][CSV.name] = CSV.stats[p]; B.seeds[p][CSV.name] = CSV.seeds[p].map(x => ({...x})); }
    }
  }
  widgets["w-art"] = () => mount("w-art", {
    mode: wide(Inputs.select(ART ? Object.keys(ART.modes) : [], {label: "Učenie"}), "auto"),
    per: wide(Inputs.select(["2000–2026", "2000–2009", "2010–2019", "2020–2026"], {label: "Obdobie"}), "auto"),
    sel: wide(Inputs.select(Object.keys(ARTC), {label: "Zvýrazniť", value: "TCN + P/E a krivka"}), "auto")
  }, ({mode, per, sel}) => {
    if (!ART) return html`<span class="stat">výsledky nie sú v tomto súbore</span>`;
    const B = ART.modes[mode], S = B.stats[per], names = Object.keys(ARTC).filter(n => S[n]), [y0, y1] = per.split("–"), f = sk.format(".1f"), m = v => v.replace("-", "−");
    const from = y0 === "2000" ? 0 : ART.d.findIndex(x => x.slice(0, 4) >= y0) - 1, to = d3.bisectRight(ART.d, y1 + "-12-31") - 1;
    const pre = Object.fromEntries(ART.folds.map(q => [q.arch + (q.set === "výnosy" ? "" : " + P/E a krivka"), q]));
    const val = pickPlot("w-art", names, names.map(k => ARTC[k]), on => ({
      width: 520, height: 246, grid: true, marginLeft: 46, x: {label: "Dátum", ticks: 7}, y: {label: "Hodnota 100 vložených po nákladoch (log)", type: "log"},
      marks: [Plot.line(names.filter(on).flatMap(k => d3.range(from, to + 1).map(i => ({x: new Date(ART.d[i]), y: 100 * B.lines[k][i] / B.lines[k][from], k}))), {x: "x", y: "y", z: "k", stroke: q => ARTC[q.k],
        strokeWidth: q => q.k === sel ? 3.4 : /mesačne|SPY/.test(q.k) ? 2.4 : 0.9})]
    }));
    const dots = plot({
      width: 300, height: 246, grid: true, marginLeft: 42, inset: 8, x: {label: "Volatilita (%)", ticks: 5}, y: {label: "Výnos p. a. (%)", ticks: 6},
      marks: [Plot.dot(names.filter(k => B.seeds[per][k]).flatMap(k => B.seeds[per][k].map(x => ({...x, k}))), {x: q => 100 * q.vol, y: q => 100 * q.cagr, stroke: q => ARTC[q.k], r: q => q.k === sel ? 4 : 2, strokeOpacity: 0.7}),
              Plot.dot(names.map(k => ({...S[k], k})), {x: q => 100 * q.vol, y: q => 100 * q.cagr, fill: q => ARTC[q.k], r: q => q.k === sel ? 8 : 5, symbol: q => B.seeds[per][q.k] ? "circle" : "square"})]
    });
    const fd = ART.folds.flatMap(q => q.folds.map((v, i) => ({k: q.arch + (q.set === "výnosy" ? "" : " +P/E"), d: ["60.", "70.", "80.", "90."][i], v: 100 * v})));
    const folds = plot({
      width: 300, height: 246, marginLeft: 108, marginBottom: 40, padding: 0.05, style: {fontSize: "11px"}, x: {label: "Pred 2000: náskok nad 1/10 (p. b.)", type: "band", domain: ["60.", "70.", "80.", "90."]}, y: {label: null, type: "band", domain: [...new Set(fd.map(q => q.k))]},
      color: {type: "diverging", scheme: "RdYlGn", domain: [-5, 5], clamp: true}, marks: [Plot.cell(fd, {x: "d", y: "k", fill: "v"}), Plot.text(fd, {x: "d", y: "k", text: q => sk.format("+.1f")(q.v), fontSize: 10})]
    });
    return html`<div class="row">${folds}${val}${dots}</div><div class="row"><table class="pftab"><thead><tr><th>${per}, po nákladoch</th><th>Koniec zo 100</th><th>Výnos p. a. (%)</th><th>Volat. (%)</th><th>Max. prepad (%)</th><th>Sharpe nad IB01</th><th>Obrat za rok</th><th>5 seedov: koniec zo 100</th><th>Najväčšia váha Ø</th><th>Pred 2000</th></tr></thead><tbody>
      ${names.map(k => { const s = S[k], l = B.seeds[per][k], p = pre[k]; return html`<tr class=${k === sel ? "sel" : ""}><td><span class="sw" style=${`background:${ARTC[k]}`}></span>${k}</td><td>${sk.format(".0f")(100 * s.end)}</td><td>${m(f(100 * s.cagr))}</td><td>${f(100 * s.vol)}</td><td>${m(f(100 * s.mdd))}</td><td>${m(sk.format(".2f")(s.sharpe))}</td><td>${sk.format(".1f")(s.turn)}×</td><td>${l ? sk.format(".0f")(100 * d3.min(l, x => x.end)) + " až " + sk.format(".0f")(100 * d3.max(l, x => x.end)) : "–"}</td><td>${B.top[k] === undefined ? "–" : sk.format(".0f")(100 * B.top[k]) + "\u00a0%"}</td><td>${p ? m(sk.format("+.1f")(100 * (p.val - p.base))) + "\u00a0p. b." : "–"}</td></tr>`; })}
    </tbody></table></div>`;
  });

  // ---------- E/P groups of all US firms: the 20/20 rule and what was trained ----------
  const EPD = typeof window !== "undefined" ? window.EPD : null, INV = typeof window !== "undefined" ? window.INV : null;
  const EPC = {"Trh (všetky firmy)": "rgb(250,0,75)", "Rovnako v každej z 10 skupín": "#222222", "Kúp 20 % najlacnejších, predaj 20 % najdrahších": "#1f9e74", "Len 20 % najlacnejších": "#7cc9a8",
               "20 % najdrahších": "#9aa5b3", "Natrénované hranice": "rgb(0,85,150)", "Natrénované: len najlacnejšie": "#0a9bd6", "Natrénovaná sieť (lineárna)": "#e09c00", "Natrénovaná sieť (MLP)": "#d100c9"};
  const EPG = ["strata", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10"], n1 = sk.format(".1f"), n2 = sk.format(".2f"), n0 = sk.format(".0f"), mn = t => t.replace("-", "−"), mdate = k => new Date(k + "-28");
  const epTable = (P, names, sel) => html`<table class="pftab"><thead><tr><th>${P[0]}</th><th>Koniec zo 100</th><th>Výnos p. a. (%)</th><th>Volat. (%)</th><th>Max. prepad (%)</th><th>Sharpe</th><th>Obrat za rok</th></tr></thead><tbody>
    ${names.map(k => { const s = P[1].stats[k]; return html`<tr class=${sel.includes(k) ? "sel" : ""}><td><span class="sw" style=${`background:${EPC[k]}`}></span>${k}</td><td>${sk.format(",.0f")(100 * s.end)}</td><td>${mn(n1(100 * s.cagr))}</td><td>${n1(100 * s.vol)}</td><td>${mn(n1(100 * s.mdd))}</td><td>${mn(n2(s.sharpe))}</td><td>${n2(s.turn)}×</td></tr>`; })}</tbody></table>`;
  const epLines = (P, names, w, h) => pickPlot("ep" + names.length, names, names.map(k => EPC[k]), on => ({
    width: w, height: h, grid: true, marginLeft: 50, x: {label: "Dátum", ticks: 7}, y: {label: "Hodnota 100 vložených po nákladoch (log)", type: "log"}, color: {domain: names, range: names.map(k => EPC[k])},
    marks: [Plot.line(names.filter(on).flatMap(k => P.lines[k].map((v, i) => ({x: mdate(P.m[i]), y: 100 * v, k}))), {x: "x", y: "y", stroke: "k", strokeWidth: 2})]
  }));
  widgets["w-ep"] = () => mount("w-ep", {
    per: wide(Inputs.select(EPD ? Object.keys(EPD.periods) : [], {label: "Obdobie", value: "2000–2026 (po vývoji)"}), "auto")
  }, ({per}) => {
    if (!EPD) return html`<span class="stat">dáta nie sú v tomto súbore</span>`;
    const P = EPD.periods[per], names = ["Trh (všetky firmy)", "Rovnako v každej z 10 skupín", "Kúp 20 % najlacnejších, predaj 20 % najdrahších", "Len 20 % najlacnejších", "20 % najdrahších"];
    const bars = Object.entries(EPD.dec).flatMap(([p, v]) => v.map((y, i) => ({p, g: EPG[i], y: 100 * y})));
    const dec = plot({
      width: 570, height: 262, marginLeft: 46, marginBottom: 42, x: {label: "Skupina firiem: 1 = najdrahšie (vysoké P/E), 10 = najlacnejšie", type: "band", domain: EPG, padding: 0.18}, y: {label: "Rast p. a. (%)", grid: true, domain: [0, 18], ticks: 6},
      color: {domain: Object.keys(EPD.dec), range: ["#b5bfcc", "#1f9e74"], legend: true},
      marks: [Plot.barY(bars.filter(q => q.p.startsWith("1951")), {x: "g", y: "y", fill: "p", insetRight: 16}), Plot.barY(bars.filter(q => q.p.startsWith("2000")), {x: "g", y: "y", fill: "p", insetLeft: 16}), Plot.ruleY([0])]
    });
    return html`<div class="row">${dec}${epLines(P, names, 570, 290)}</div><div class="row">${epTable([per, P], names, [names[2]])}</div>`;
  });
  widgets["w-eptr"] = () => mount("w-eptr", {
    per: wide(Inputs.select(EPD ? Object.keys(EPD.periods) : [], {label: "Obdobie", value: "2000–2026 (po vývoji)"}), "auto"),
    b: wide(Inputs.select(["3", "2", "1", "None"], {label: "Váha lacných oproti stredným", format: v => v === "None" ? "len najlacnejšie" : v + "×"}), "auto")
  }, ({per, b}) => {
    if (!EPD) return html`<span class="stat">dáta nie sú v tomto súbore</span>`;
    const P = EPD.periods[per], names = Object.keys(EPC).filter(k => !k.startsWith("20 %") && k !== "Len 20 % najlacnejších"), M = EPD.maps[b], best = EPD.best[b === "None" ? "len najlacnejšie" : "kúp, drž, predaj"];
    const cells = p => M.x.flatMap((x, i) => M.y.map((y, j) => ({x, y, v: M[p][i][j] === null ? null : 100 * M[p][i][j]}))).filter(q => q.v !== null);
    const map = (p, t) => plot({
      width: 250, height: 232, marginLeft: 46, marginBottom: 40, title: t, padding: 0.04, x: {label: "Predaj drahých (%)", type: "band"}, y: {label: "Kúp lacných (%)", type: "band", reverse: true}, color: {type: "diverging", scheme: "RdYlGn", domain: [-5, 5], clamp: true},
      marks: [Plot.cell(cells(p), {x: "y", y: "x", fill: "v"}), Plot.text(cells(p), {x: "y", y: "x", text: q => sk.format("+.1f")(q.v), fontSize: 10}),
              Plot.cell(cells(p).filter(q => String(best[0]) === (b === "None" ? "null" : b) && q.x === best[1] && q.y === best[2]), {x: "y", y: "x", fill: "none", stroke: "#111", strokeWidth: 3})]
    });
    const W = EPD.w, rows = W.m.flatMap((k, i) => W.v[i].map((y, j) => ({x: mdate(k), y: 100 * y, g: j < 11 ? EPG[j] : "IB01"})));
    const area = plot({
      width: 290, height: 262, marginLeft: 40, x: {label: "Váhy MLP: 10 = najlacnejšie", ticks: 4}, y: {label: "%", domain: [0, 100], ticks: 5}, color: {domain: [...EPG, "IB01"], range: ["#7a8799", ...d3.range(10).map(i => d3.interpolateRdYlGn(0.05 + i * 0.1)), "#0a9bd6"]},
      marks: [Plot.areaY(rows, {x: "x", y: "y", fill: "g", order: [...EPG, "IB01"], curve: "step-after"})]
    });
    return html`<div class="row">${map("train", "Učenie 1951–99: náskok nad trhom")}${map("test", "2000–26: tie isté hranice")}${area}${epLines(P, names, 320, 262)}</div>
      <div class="row">${epTable([per, P], names, ["Natrénované hranice"])}</div>
      <div class="note">10 seedov MLP od 2000: ${n0(100 * d3.min(EPD.seeds["16"]))} až ${n0(100 * d3.max(EPD.seeds["16"]))} zo 100 · zhoda máp učenie–test: korelácia ${n2(EPD.corr)}</div>`;
  });

  // ---------- inverted yield curve: does it predict a fall, and what to do with it ----------
  widgets["w-inv"] = () => mount("w-inv", {}, () => {
    if (!INV) return html`<span class="stat">dáta nie sú v tomto súbore</span>`;
    const I = INV, x = I.m.map(mdate), dom = d3.extent(x);
    const rec = []; I.rec.forEach((r, i) => { if (r) rec.push({a: x[i], b: new Date(+x[i] + 31 * 864e5)}); });
    const pts = x.map((d, i) => ({d, v: I.spread[i], dd: 100 * I.dd[i]})), c = {width: 1150, marginLeft: 46, marginRight: 20};
    const c1 = plot({...c, height: 132, marginBottom: 6, x: {axis: null, domain: dom}, y: {label: "Krivka 10 r. − 3 mes. (p. b.); červená = inverzia, sivá = recesia", grid: true, ticks: 4},
      marks: [Plot.rect(rec, {x1: "a", x2: "b", fill: "#8a94a3", fillOpacity: 0.28}), Plot.areaY(pts, {x: "d", y1: 0, y2: q => Math.min(q.v, 0), fill: red}), Plot.line(pts, {x: "d", y: "v", stroke: blue, strokeWidth: 1.2}), Plot.ruleY([0])]});
    const c2 = plot({...c, height: 118, x: {label: "Dátum", domain: dom, ticks: 12}, y: {label: "Prepad akcií USA (%)", grid: true, ticks: 4},
      marks: [Plot.rect(rec, {x1: "a", x2: "b", fill: "#8a94a3", fillOpacity: 0.28}), Plot.areaY(pts, {x: "d", y: "dd", fill: "#333", fillOpacity: 0.45}), Plot.ruleX(I.ev.map(e => mdate(e.m)), {stroke: red, strokeDasharray: "4,3"})]});
    const R = Object.entries(I.rate), K = ["recesia do 12 m.", "pád ≥ 20 % do 24 m.", "akcie horšie než IB01 za 12 m."], bars = R.flatMap(([k, v]) => [["rec", 0], ["fall", 1], ["bad", 2]].map(([y, i]) => ({k, t: K[i], y: 100 * v[y], i})));
    const lab = {"normálna krivka": "normálna", "inverzia práve teraz": "inverzia teraz", "do 18 mes. po inverzii (už nie je)": "do 18 mes. po nej"}, pal = ["#8a94a3", red, "#e09c00"];
    const c3 = plot({width: 420, height: 218, marginLeft: 46, marginBottom: 40, x: {label: "Stav krivky od 1953", type: "band", padding: 0.12, domain: R.map(q => q[0]), tickFormat: k => lab[k]}, y: {label: "Nastalo (% mesiacov)", grid: true, domain: [0, 85]}, color: {domain: K, range: pal, legend: true},
      marks: [0, 1, 2].flatMap(i => [Plot.barY(bars.filter(q => q.i === i), {x: "k", y: "y", fill: "t", insetLeft: 35 * i + 1, insetRight: 35 * (2 - i) + 1}), Plot.text(bars.filter(q => q.i === i), {x: "k", y: "y", text: q => n0(q.y), dy: -7, dx: 35 * (i - 1), fontSize: 11})])});
    const ys = [...new Set(I.auc.map(r => r.y))], rows = I.auc.filter(r => r.y === ys[0]);
    return html`${c1}${c2}<div class="row">${c3}<table class="pftab"><thead><tr><th rowspan="2">Model učený len na minulosti (AUC)</th>${ys.map(y => html`<th colspan="2">${y}</th>`)}</tr><tr>${ys.flatMap(() => [html`<th>1970–99</th>`, html`<th>2000–26</th>`])}</tr></thead><tbody>
      ${rows.map(r => html`<tr><td>${r.x}, ${r.k}</td>${ys.flatMap(y => { const q = I.auc.find(a => a.y === y && a.x === r.x && a.k === r.k); return q.v.map((u, i) => html`<td class=${u > q.lim[i] ? "buy" : ""} title=${`95 % náhodných posunov je pod ${n2(q.lim[i])}`}>${n2(u)}</td>`); })}</tr>`)}</tbody></table></div>`;
  });
  widgets["w-invr"] = () => {
    const pal = ["#222222", "rgb(250,0,75)", "#e09c00", "#1f9e74", "rgb(0,85,150)", "#d100c9", "#8c5a2b"];
    mount("w-invr", {
      per: wide(Inputs.select(INV ? Object.keys(INV.periods) : [], {label: "Obdobie", value: "2000–2026"}), "auto"),
      goal: wide(Inputs.select(INV ? Object.keys(INV.par) : [], {label: "Učí sa na", value: "rast po nákladoch"}), "auto"),
      rule: wide(Inputs.select(INV ? Object.keys(INV.maps) : [], {label: "Mapa", value: "Inverzia do K mesiacov A trh pod priemerom"}), "auto")
    }, ({per, goal, rule}) => {
      if (!INV) return html`<span class="stat">dáta nie sú v tomto súbore</span>`;
      const P = {...INV.periods[per].goal[goal], m: INV.periods[per].m}, names = Object.keys(P.stats), M = INV.maps[rule], par = INV.par[goal];
      const cells = p => M.th.flatMap((a, i) => M.k.map((k, j) => ({a: sk.format("+.2f")(a), k, v: 100 * M[p][i][j]})));
      const map = (p, t) => plot({width: 300, height: 226, marginLeft: 56, marginBottom: 40, title: t, padding: 0.04, x: {label: "K (mesiacov)", type: "band"}, y: {label: "Hranica krivky (p. b.)", type: "band", domain: [...M.th].reverse().map(a => sk.format("+.2f")(a))}, color: {type: "diverging", scheme: "RdYlGn", domain: [-3, 3], clamp: true},
        marks: [Plot.cell(cells(p), {x: "k", y: "a", fill: "v"}), Plot.text(cells(p), {x: "k", y: "a", text: q => sk.format("+.1f")(q.v), fontSize: 10})]});
      const val = pickPlot("w-invr", names, pal, on => ({width: 520, height: 250, grid: true, marginLeft: 50, x: {label: "Dátum", ticks: 6}, y: {label: "Hodnota 100 vložených po nákladoch (log)", type: "log"}, color: {domain: names, range: pal},
        marks: [Plot.line(names.filter(on).flatMap(k => P.lines[k].map((v, i) => ({x: mdate(P.m[i]), y: 100 * v, k}))), {x: "x", y: "y", stroke: "k", strokeWidth: 1.9})]}));
      const last = k => { if (!par[k]) return "–"; const a = Math.max(...Object.keys(par[k]).map(Number)), [th, m] = par[k][a]; return k.startsWith("Trend") ? `K = ${m}` : `${sk.format("+.2f")(th)} · K = ${m}`; };
      return html`<div class="row">${map("train", "Do 1999: náskok (p. b. p. a.)")}${map("test", "2000–26: tie isté hranice")}${val}</div><div class="row"><table class="pftab"><thead><tr><th>${per}</th><th>Koniec zo 100</th><th>Výnos p. a. (%)</th><th>Volat. (%)</th><th>Max. prepad (%)</th><th>Sharpe</th><th>V akciách (%)</th><th>Obrat</th><th>Náhoda (%)</th><th>Naučené v 2026</th></tr></thead><tbody>
        ${names.map((k, i) => { const s = P.stats[k]; return html`<tr class=${i === 0 ? "sel" : ""}><td><span class="sw" style=${`background:${pal[i]}`}></span>${k}</td><td>${sk.format(",.0f")(100 * s.end)}</td><td>${mn(n1(100 * s.cagr))}</td><td>${n1(100 * s.vol)}</td><td>${mn(n1(100 * s.mdd))}</td><td>${mn(n2(s.sharpe))}</td><td>${n0(100 * s.in)}</td><td>${n1(s.turn)}</td><td class=${i && s.luck < 0.05 ? "buy" : ""}>${i ? n1(100 * s.luck) : "–"}</td><td>${last(k)}</td></tr>`; })}</tbody></table></div>`;
    });
  };

  // ---------- tables: a click on a column sorts by it (again: the other direction); the choice survives a redraw ----------
  const cellKey = td => {
    const t = td.textContent.trim().replace(/[  ]/g, " ");
    if (t === "" || t === "–") return null;
    let m = t.match(/^(\d{2})\/(\d{4})$/);
    if (m) return +m[2] * 12 + +m[1];
    const sign = /^predať/.test(t) ? -1 : 1;
    m = t.replace(/^(kúpiť|predať|náklad)\s+/, "").match(/^[+−-]?\d[\d ]*(?:,\d+)?/);
    return m ? sign * parseFloat(m[0].replace(/ /g, "").replace("−", "-").replace(",", ".")) : t;
  };
  const headColumns = table => {                                            // th -> column index; th spanning columns are not sortable
    const grid = [], out = new Map(), rows = [...table.tHead.rows];
    rows.forEach((r, y) => { let x = 0; for (const th of r.cells) { grid[y] = grid[y] || []; while (grid[y][x]) x++; for (let a = 0; a < th.rowSpan; a++) for (let b = 0; b < th.colSpan; b++) { (grid[y + a] = grid[y + a] || [])[x + b] = th; } if (th.colSpan === 1) out.set(th, x); x += th.colSpan; } });
    return out;
  };
  const sortTable = (table, col, dir) => {
    const body = table.tBodies[0], fixed = r => r.cells[0].colSpan > 1 || r.classList.contains("last") || r.cells[0].textContent.trim() === "Spolu" || !r.cells[col];
    const rows = [...body.rows], mv = rows.filter(r => !fixed(r)).map((r, i) => ({r, i, k: cellKey(r.cells[col])}));
    const num = mv.filter(q => typeof q.k === "number").length >= mv.filter(q => q.k !== null).length / 2;
    mv.sort((a, b) => {
      const A = num && typeof a.k !== "number" ? null : a.k, B = num && typeof b.k !== "number" ? null : b.k;
      if (A === null || B === null) return (A === null) - (B === null) || a.i - b.i;
      return dir * (num ? A - B : String(A).localeCompare(String(B), "sk")) || a.i - b.i;
    });
    body.append(...mv.map(q => q.r), ...rows.filter(fixed));
    for (const [th, x] of headColumns(table)) { th.classList.toggle("asc", x === col && dir > 0); th.classList.toggle("desc", x === col && dir < 0); }
  };
  const sortable = table => table.tHead && table.tBodies[0] && table.tBodies[0].rows.length > 1 && (table.classList.contains("pftab") || [...table.tBodies[0].rows].some(r => [...r.cells].slice(1).some(c => /\d/.test(c.textContent) && typeof cellKey(c) === "number")));
  const markSortable = root => { for (const t of root.querySelectorAll("table")) if (sortable(t)) { t.classList.add("sortable"); for (const th of headColumns(t).keys()) th.title = "Kliknutím zoradiť"; } };
  if (typeof document !== "undefined") {
    document.addEventListener("click", e => {
      const th = e.target.closest && e.target.closest(".reveal .slides table.sortable thead th"), table = th && th.closest("table");
      if (!table || !headColumns(table).has(th)) return;
      const col = headColumns(table).get(th), was = th.classList.contains("desc") ? -1 : th.classList.contains("asc") ? 1 : 0;
      const first = [...table.tBodies[0].rows].map(r => r.cells[col] && cellKey(r.cells[col])).find(v => v !== null && v !== undefined);
      const dir = was ? -was : typeof first === "number" ? -1 : 1;
      sortTable(table, col, dir);
      const w = table.closest(".widget");
      if (w) (w._sort = w._sort || {})[[...w.querySelectorAll("table")].indexOf(table)] = [col, dir];
    });
    new MutationObserver(l => { for (const w of new Set(l.map(q => q.target.closest && q.target.closest(".widget")).filter(Boolean))) {
      markSortable(w);
      const ts = [...w.querySelectorAll("table")];
      for (const [i, [c, d]] of Object.entries(w._sort || {})) { const t = ts[i]; if (t && !t.querySelector("th.asc, th.desc") && t.tHead) sortTable(t, c, d); }
    } }).observe(document.documentElement, {childList: true, subtree: true});
    const tabs = () => { markSortable(document);
      for (const box of document.querySelectorAll("details.code-drawer")) {
        const panes = [...box.querySelectorAll(":scope .code-tab")]; if (!panes.length || box.querySelector(".tab-bar")) continue;
        const bar = document.createElement("div"); bar.className = "tab-bar";
        const show = k => { panes.forEach((p, i) => p.classList.toggle("on", i === k)); [...bar.children].forEach((b, i) => b.classList.toggle("on", i === k)); };
        panes.forEach((p, i) => { const b = document.createElement("button"); b.type = "button"; b.textContent = p.dataset.name; b.onclick = () => show(i); bar.append(b); });
        const cp = document.createElement("button"); cp.type = "button"; cp.className = "copy-all"; cp.textContent = "Kopírovať celý kód";
        cp.onclick = () => { const t = panes.map(p => p.querySelector("pre code").textContent.replace(/\s+$/, "")).join("\n\n\n") + "\n"; box._all = t;
          const done = () => { cp.textContent = "Skopírované"; setTimeout(() => { cp.textContent = "Kopírovať celý kód"; }, 1500); };
          const old = () => { const a = document.createElement("textarea"); a.value = t; document.body.append(a); a.select(); document.execCommand("copy"); a.remove(); done(); };
          if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(t).then(done, old); else old(); };
        const what = box.querySelector(".drawer-what");
        bar.append(cp); panes[0].before(bar); if (what) bar.after(what); box.classList.add("has-tabs"); show(0);
        const fit = () => { if (!box.open) return; const sm = box.querySelector("summary"); bar.style.right = `${sm.offsetWidth + 30}px`;   // room for the closing button
          const h = 12 + bar.offsetHeight; box.style.setProperty("--what-top", `${h + 7}px`); box.style.setProperty("--code-top", `${h + 7 + Math.max(40, what ? what.offsetHeight + 5 : 0)}px`); };
        box.addEventListener("toggle", fit); fit();
      } };
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", tabs); else tabs();
  }

  // ---------- the reproduction package: one plain text in the page, shown file by file ----------
  widgets["w-repro"] = () => {
    const host = document.getElementById("w-repro"), src = document.getElementById("reprodukcia");
    if (!host || !src) return;
    const all = src.textContent.replace(/^ {4}/gm, "").replace(/^\n/, ""), files = [["Návod a učenie sietí", all.slice(0, all.indexOf("\n=====SUBOR: ") + 1)]];
    for (const m of all.matchAll(/^=====SUBOR: (.+?)=====\n([\s\S]*?)^=====KONIEC=====$/gm)) files.push([m[1], m[2]]);
    window.REPRO = {all, files};
    const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x) e.textContent = x; return e; };
    const bar = el("div", "repro-bar"), sel = el("select"), pre = el("pre", "repro-text"), one = el("button", "", "Kopírovať súbor"), cp = el("button", "", "Kopírovať všetko"), dl = el("button", "", "Stiahnuť reprodukcia.txt");
    const short = f => f.replace(/^projects\/prezentacie\.submission\/[^/]+\//, "programy/").replace(/^projects\/prezentacie\/.*\//, "prezentácia/");
    files.forEach(([f, x], i) => { const o = el("option", "", `${short(f)} (${Math.max(1, Math.round(x.length / 1024))} kB)`); o.value = i; sel.append(o); });
    const show = () => { pre.textContent = files[+sel.value][1]; pre.scrollTop = 0; };
    const copy = (b, t) => { const was = b.textContent, done = () => { b.textContent = "Skopírované"; setTimeout(() => { b.textContent = was; }, 1500); };
      const old = () => { const a = el("textarea"); a.value = t; document.body.append(a); a.select(); document.execCommand("copy"); a.remove(); done(); };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(t).then(done, old); else old(); };
    sel.onchange = show; one.onclick = () => copy(one, files[+sel.value][1]); cp.onclick = () => copy(cp, all);
    dl.onclick = () => { const a = el("a"), u = URL.createObjectURL(new Blob([all], {type: "text/plain;charset=utf-8"})); a.href = u; a.download = "reprodukcia.txt"; a.click(); setTimeout(() => URL.revokeObjectURL(u), 5000); };
    for (const b of [one, cp, dl]) b.type = "button";
    for (const n of ["wheel", "touchstart", "touchmove"]) pre.addEventListener(n, e => e.stopPropagation());
    bar.append(sel, one, cp, dl); host.replaceChildren(bar, pre); show();
  };

  // ---------- other ways to invest: currencies and crypto, options, leverage (models with chosen parameters) ----------
  const normCdf = x => { const t = 1 / (1 + 0.2316419 * Math.abs(x)), d = Math.exp(-x * x / 2) / Math.sqrt(2 * Math.PI), p = d * t * (0.31938153 + t * (-0.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429)))); return x >= 0 ? 1 - p : p; };
  const gbm = (seed, n, mu, s) => { const r = mulberry32(seed), v = [100]; for (let i = 1; i <= n; i++) v.push(v[i - 1] * Math.exp((mu - s * s / 2) / 252 + s / Math.sqrt(252) * randn(r))); return v; };
  const worst = v => { let p = 0, m = 0; for (const x of v) { p = Math.max(p, x); m = Math.min(m, x / p - 1); } return m; };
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
  widgets["w-option"] = () => mount("w-option", {
    typ: wide(Inputs.select(["kúpa call", "kúpa put", "predaj call", "predaj put"], {label: "Pozícia"}), "auto"), K: range([60, 140], 5, 105, "Strike K"), s: range([5, 80], 5, 30, "σ (%)"), T: range([0.1, 2], 0.1, 0.5, "Čas T (roky)")
  }, ({typ, K, s, T}) => {
    const r = 0.043, v = s / 100, price = (S, tau) => { const d1 = (Math.log(S / K) + (r + v * v / 2) * tau) / (v * Math.sqrt(tau)), c = S * normCdf(d1) - K * Math.exp(-r * tau) * normCdf(d1 - v * Math.sqrt(tau)); return typ.endsWith("call") ? c : c - S + K * Math.exp(-r * tau); };
    const prem = price(100, T), sg = typ.startsWith("kúpa") ? 1 : -1, pay = S => sg * ((typ.endsWith("call") ? Math.max(S - K, 0) : Math.max(K - S, 0)) - prem);
    const rows = d3.range(40, 181, 1).flatMap(S => [{S, y: pay(S), k: "pri splatnosti"}, {S, y: sg * (price(S, T) - prem), k: "dnes (Black–Scholes)"}, {S, y: sg * (typ.endsWith("call") ? 1 : -1) * (S - 100), k: "akcia bez opcie"}]);
    const be = typ.endsWith("call") ? K + prem : K - prem;
    return [plot({width: 1150, height: 270, grid: true, x: {label: "Cena akcie S (dnes 100)"}, y: {label: "Zisk alebo strata"}, color: {domain: ["pri splatnosti", "dnes (Black–Scholes)", "akcia bez opcie"], range: [red, blue, "#b5bec9"], legend: true},
      marks: [Plot.ruleY([0]), Plot.ruleX([K], {strokeDasharray: "4,3"}), Plot.line(rows, {x: "S", y: "y", stroke: "k", strokeWidth: 2}), Plot.dot([{x: be, y: 0}], {x: "x", y: "y", fill: "#111", r: 5})]}),
      html`<div>${stat("Prémia:", prem.toFixed(2))}${stat("Bod zvratu:", be.toFixed(1))}${stat("Najväčší zisk:", sg < 0 ? prem.toFixed(2) : typ.endsWith("call") ? "neobmedzený" : (K - prem).toFixed(1))}${stat("Najväčšia strata:", sg > 0 ? prem.toFixed(2) : typ.endsWith("call") ? "neobmedzená" : (K - prem).toFixed(1))}</div>`];
  });
  widgets["w-lev"] = () => mount("w-lev", {
    L: range([0, 6], 0.5, 2, "Páka L"), mu: range([0, 15], 1, 8, "Oč. výnos μ (%)"), s: range([5, 50], 1, 18, "σ (%)"), seed: range([1, 200], 1, 3, "Seed")
  }, ({L, mu, s, seed}) => {
    const rf = 0.043, m = mu / 100, v = s / 100, g = l => rf + l * (m - rf) - l * l * v * v / 2, best = (m - rf) / (v * v), names = ["Bez páky (L = 1)", `S pákou L = ${L}`], col = ["#333", red];
    const path = l => { const r = mulberry32(seed), o = [100]; for (let i = 1; i <= 2520; i++) o.push(Math.max(1e-3, o[i - 1] * (1 + l * (m / 252 + v / Math.sqrt(252) * randn(r)) - (l - 1) * rf / 252))); return o; };
    const P = [path(1), path(L)];
    const line = pickPlot("w-lev", names, col, on => ({width: 700, height: 250, grid: true, x: {label: "Roky"}, y: {label: "Hodnota 100 vložených (log)", type: "log"}, color: {domain: names, range: col, legend: true},
      marks: [Plot.line(P.flatMap((p, q) => on(names[q]) ? p.filter((_, i) => i % 10 === 0).map((y, i) => ({x: i / 25.2, y, k: names[q]})) : []), {x: "x", y: "y", stroke: "k", strokeWidth: 1.8})]}));
    const cur = plot({width: 440, height: 250, grid: true, x: {label: "Páka L"}, y: {label: "Rast g(L) (% p. a.)"}, marks: [Plot.ruleY([0]), Plot.ruleX([best], {strokeDasharray: "4,3", stroke: green}), Plot.line(d3.range(0, 6.05, 0.1).map(l => ({l, g: 100 * g(l)})), {x: "l", y: "g", stroke: blue, strokeWidth: 2}), Plot.dot([{l: L, g: 100 * g(L)}], {x: "l", y: "g", fill: red, r: 7})]});
    return html`<div class="row">${line}${cur}</div><div>${stat("Kellyho páka L*:", best.toFixed(2))}${stat("Rast pri L:", `${(100 * g(L)).toFixed(1)} % p. a.`)}${stat("Max. prepad:", `${(100 * worst(P[0])).toFixed(0)} % → ${(100 * worst(P[1])).toFixed(0)} %`)}${stat("Vynulovanie pri poklese:", L > 1 ? `${(100 / L).toFixed(0)} %` : "–")}</div>`;
  });

  // ---------- risk measures of one stock, number of stocks, fund costs ----------
  widgets["w-risk"] = () => mount("w-risk", {
    t: Inputs.select(DATA && DATA.all ? Object.keys(DATA.all.c) : [], {label: "Akcia", value: "AAPL"}), a: range([90, 99], 1, 95, "Hladina (%)")
  }, ({t, a}) => {
    if (!DATA || !DATA.all) return html`<span class="stat">skutočné dáta nie sú v tomto súbore</span>`;
    const c = DATA.all.c[t], r = d3.range(1, c.length).map(i => c[i] / c[i - 1] - 1), v = -d3.quantile(r, 1 - a / 100), cv = -d3.mean(r.filter(x => x <= -v)); let p = 0;
    const dd = c.map((x, i) => { p = Math.max(p, x); return {x: new Date(DATA.all.d[i]), y: 100 * (x / p - 1)}; });
    const h = plot({width: 560, height: 250, grid: true, x: {label: "Denný výnos (%)", domain: [-12, 12]}, y: {label: "Počet dní"}, marks: [Plot.rectY(r.filter(x => Math.abs(x) < 0.12), Plot.binX({y: "count"}, {x: x => 100 * x, fill: x => x <= -v ? red : "#8fb3d6", thresholds: 80})), Plot.ruleX([-100 * v], {stroke: red, strokeWidth: 2}), Plot.ruleX([-100 * cv], {stroke: "#111", strokeDasharray: "4,3", strokeWidth: 2})]});
    const e = plot({width: 560, height: 250, grid: true, x: {label: "Dátum"}, y: {label: "Prepad DD (%)"}, marks: [Plot.areaY(dd, {x: "x", y: "y", fill: red, fillOpacity: 0.35})]});
    const m = -d3.min(dd, q => q.y) / 100, down = Math.sqrt(d3.mean(r, x => Math.min(x, 0) ** 2) * 252), cagr = Math.pow(c.at(-1) / c[0], 252 / r.length) - 1;
    return html`<div class="row">${h}${e}</div><div>${stat(`VaR ${a} % (červená):`, (100 * v).toFixed(2) + " %")}${stat(`CVaR ${a} % (čiarkovaná):`, (100 * cv).toFixed(2) + " %")}${stat("Max. prepad:", (100 * m).toFixed(1) + " %")}${stat("Na dohnanie:", "+" + (100 / (1 - m) - 100).toFixed(0) + " %")}${stat("Sortino a Calmar:", `${sk.format(".2f")(d3.mean(r) * 252 / down)} a ${sk.format(".2f")(cagr / m)}`)}</div>`;
  });
  widgets["w-divn"] = () => mount("w-divn", {s: range([10, 60], 5, 30, "σ akcie (%)"), rho: range([0, 0.9], 0.05, 0.3, "Korelácia ρ"), N: range([1, 100], 1, 20, "Počet akcií N")}, ({s, rho, N}) => {
    const f = (n, q) => s * Math.sqrt(1 / n + (1 - 1 / n) * q), K = [...new Set([0.3, 0.6, rho])].sort(), col = ["#8fb3d6", blue, "#6b4fb3", red];
    const rows = K.flatMap(q => d3.range(1, 101).map(n => ({n, y: f(n, q), k: `ρ = ${q}`})));
    return [plot({width: 1150, height: 270, grid: true, x: {label: "Počet akcií N", type: "log"}, y: {label: "Volatilita portfólia (%)", zero: true}, color: {legend: true, domain: K.map(q => `ρ = ${q}`), range: K.map((q, i) => q === rho ? red : col[i % 3])}, marks: [Plot.line(rows, {x: "n", y: "y", stroke: "k", strokeWidth: 2}), Plot.ruleY([s * Math.sqrt(rho)], {stroke: red, strokeDasharray: "4,3"}), Plot.dot([{n: N, y: f(N, rho)}], {x: "n", y: "y", fill: red, r: 6})]}),
      html`<div>${stat("σ portfólia:", f(N, rho).toFixed(1) + " %")}${stat("Dolná hranica σ√ρ:", (s * Math.sqrt(rho)).toFixed(1) + " %")}${stat("Odstránené riziko:", (100 - 100 * f(N, rho) / s).toFixed(0) + " %")}</div>`];
  });
  widgets["w-ter"] = () => mount("w-ter", {r: range([0, 12], 0.5, 7, "Výnos (% p. a.)"), a: range([0, 1], 0.01, 0.07, "TER A (%)"), b: range([0, 3], 0.05, 1.5, "TER B (%)"), T: range([5, 40], 1, 30, "Roky")}, ({r, a, b, T}) => {
    const f = (c, t) => 100 * Math.pow((1 + r / 100) * (1 - c / 100), t), K = [["bez nákladu", 0, "#9aa5b3"], [`TER ${a} %`, a, blue], [`TER ${b} %`, b, red]];
    return [plot({width: 1150, height: 150, grid: true, x: {label: "Roky"}, y: {label: "Hodnota 100"}, color: {legend: true, domain: K.map(k => k[0]), range: K.map(k => k[2])}, marks: [Plot.line(K.flatMap(([k, c]) => d3.range(0, T + 1).map(t => ({t, y: f(c, t), k}))), {x: "t", y: "y", stroke: "k", strokeWidth: 2})]}),
      html`<div>${K.slice(1).map(([k, c]) => stat(`${k}:`, `${f(c, T).toFixed(0)} (−${(100 - 100 * f(c, T) / f(0, T)).toFixed(0)} %)`))}</div>`];
  });

  widgets["w-roe"] = () => mount("w-roe", {g: range([20, 250], 5, 120, "EBIT dobrý rok"), b: range([-50, 120], 5, 20, "EBIT zlý rok"), i: range([1, 12], 0.5, 5, "Úrok i (%)"), d: range([0, 90], 1, 40, "Podiel dlhu (%)")}, ({g, b, i, d}) => {
    const roe = (e, q) => { const D = 10 * q, x = e - i / 100 * D; return 100 * (x > 0 ? 0.8 * x : x) / (1000 - D); }, K = [["dobrý rok", g, green], ["zlý rok", b, red]];
    return [plot({width: 1150, height: 270, grid: true, x: {label: "Podiel dlhu na financovaní (%)"}, y: {label: "ROE (%)"}, color: {legend: true, domain: K.map(q => q[0]), range: K.map(q => q[2])}, marks: [Plot.ruleY([0]), Plot.ruleX([d], {strokeDasharray: "4,3"}), Plot.line(K.flatMap(([k, e]) => d3.range(0, 91).map(q => ({q, y: roe(e, q), k}))), {x: "q", y: "y", stroke: "k", strokeWidth: 2.2, clip: true}), Plot.dot(K, {x: () => d, y: q => roe(q[1], d), fill: q => q[2], r: 6})]}),
      html`<div>${K.map(([k, e]) => stat(`ROE ${k}:`, roe(e, d).toFixed(1) + " %"))}${stat("D/E:", (d / (100 - d)).toFixed(2))}${K.map(([k, e]) => stat(`Krytie ${k}:`, d ? (e / (i / 100 * 10 * d)).toFixed(2) + "×" : "–"))}</div>`];
  });
  widgets["w-pfcmp"] = () => mount("w-pfcmp", {
    look: Inputs.select(PF ? Object.keys(PF) : [], {label: "Okno odhadu", value: "3 roky"}),
    m: wide(Inputs.select(Object.keys(PF_COLORS), {label: "Váhy v čase", value: "HRP"}), "auto")
  }, ({look, m}) => {
    if (!PF) return html`<span class="stat">dáta nie sú v tomto súbore</span>`;
    const P = PF[look], names = DATA && DATA.all ? Object.keys(DATA.all.c) : [];
    const rows = Object.entries(P).flatMap(([k, v]) => v.curve.map(([d, e]) => ({x: new Date(d), e: 100 * e, k})));
    const wrows = P[m].wh.flatMap(({d, w}) => w.map((v, i) => ({x: new Date(d), v, n: names[i] || i})));
    const pct = v => sk.format(".1f")(100 * v);
    const effN = v => d3.mean(v.wh.map(x => x.w).filter(w => w.every(x => x !== null)), w => {
      const s = d3.sum(w); return 1 / d3.sum(w, x => (x / s) ** 2);         // weights are rounded: renormalise
    });
    return [
      html`<div class="row">${pickPlot("w-pfcmp", Object.keys(PF_COLORS), Object.values(PF_COLORS), on => ({
        width: 640, height: 250, grid: true, x: {label: "Dátum"}, y: {label: "Hodnota 100 vložených (log)", type: "log"},
        color: {domain: Object.keys(PF_COLORS), range: Object.values(PF_COLORS)},
        marks: [Plot.line(rows.filter(q => on(q.k)), {x: "x", y: "e", stroke: "k", strokeWidth: d => d.k === m ? 2.6 : 1.2})]
      }))}<table class="pftab"><thead><tr><th>Metóda</th><th>Výnos</th><th>Volat.</th><th>Sharpe</th><th>Prepad</th><th>Obrat</th><th>Ef. počet</th></tr></thead><tbody>
        ${Object.entries(P).map(([k, v]) => html`<tr class=${k === m ? "sel" : ""}><td><span class="sw" style=${`background:${PF_COLORS[k]}`}></span>${k}</td><td>${pct(v.perf[0])}</td><td>${pct(v.perf[1])}</td><td>${sk.format(".2f")(v.perf[2])}</td><td>${pct(v.perf[3])}</td><td>${sk.format(".2f")(v.turnover)}×</td><td>${sk.format(".1f")(effN(v))}</td></tr>`)}
      </tbody></table></div>`,
      plot({
        width: 1150, height: 128, marginRight: 100, x: {label: "Dátum"}, y: {label: `Váhy (podiel): ${m}`, domain: [0, 1]},
        color: {scheme: "tableau10"},
        marks: [Plot.areaY(wrows, {x: "x", y: "v", fill: "n", curve: "step-after", order: "appearance"})]
      })
    ];
  });

  // Labels of a scatter (x "a", y "b", with rules at 0): greedy choice among eight places around the point, so that
  // no label covers another label or a point; positions are estimated with Plot's default margins plus inset 20.
  const LABEL_POS = [{pos: "n", dx: 0, dy: -12, anchor: "middle"}, {pos: "s", dx: 0, dy: 13, anchor: "middle"},
                     {pos: "e", dx: 8, dy: 0, anchor: "start"}, {pos: "w", dx: -8, dy: 0, anchor: "end"},
                     {pos: "ne", dx: 5, dy: -11, anchor: "start"}, {pos: "nw", dx: -5, dy: -11, anchor: "end"},
                     {pos: "se", dx: 5, dy: 12, anchor: "start"}, {pos: "sw", dx: -5, dy: 12, anchor: "end"}];
  function placeLabels(pts, width, height, m = {l: 60, r: 40, t: 40, b: 62}) {
    const [x0, x1] = d3.extent(pts, p => p.a), [y0, y1] = d3.extent([0, ...pts.map(p => p.b)]);
    const X = a => m.l + (a - x0) / (x1 - x0 || 1) * (width - m.l - m.r);
    const Y = b => height - m.b - (b - y0) / (y1 - y0 || 1) * (height - m.t - m.b);
    const boxes = pts.map(p => ({l: X(p.a) - 5, r: X(p.a) + 5, t: Y(p.b) - 5, b: Y(p.b) + 5}));
    boxes.push({l: 0, r: width, t: Y(0) - 1, b: Y(0) + 1});             // the zero line
    const free = q => q.l >= 0 && q.r <= width && q.t >= 0 && q.b <= height - 42 &&
      !boxes.some(o => q.l < o.r && o.l < q.r && q.t < o.b && o.t < q.b);
    const crowd = p => pts.filter(o => Math.hypot(X(o.a) - X(p.a), Y(o.b) - Y(p.b)) < 30).length;
    for (const p of d3.sort(pts, p => -crowd(p))) {                      // crowded points choose first
      const w = 7.4 * p.name.length, x = X(p.a), y = Y(p.b);
      const cand = LABEL_POS.map(c => {
        const l = c.anchor === "middle" ? x + c.dx - w / 2 : c.anchor === "start" ? x + c.dx : x + c.dx - w;
        return {pos: c.pos, q: {l, r: l + w, t: y + c.dy - 6, b: y + c.dy + 6}};
      });
      const pick = cand.find(k => free(k.q)) || cand[0];
      p.pos = pick.pos; boxes.push(pick.q);
    }
  }

  widgets["w-pca"] = () => mount("w-pca", {
    per: Inputs.select(PFW ? Object.keys(PFW) : [], {label: "Obdobie", value: "2020–2026"})
  }, ({per}) => {
    if (!PFW) return html`<span class="stat">dáta nie sú v tomto súbore</span>`;
    const W = PFW[per], P = W.pca, n = W.names.length, tot = d3.sum(P.ev);
    const scree = P.ev.map((v, k) => ({k: k + 1, v: v / tot}));
    const pts = W.names.map((name, i) => ({name, a: P.v1[i], b: P.v2[i]}));
    placeLabels(pts, 640, 320);
    return [
      html`<div class="row">${plot({
        width: 470, height: 320, grid: true, x: {label: "Komponent", type: "band"}, y: {label: "Podiel rozptylu", tickFormat: v => sk.format(".0f")(100 * v) + " %"},
        marks: [Plot.barY(scree, {x: "k", y: "v", fill: d => d.k === 1 ? red : blue}), Plot.ruleY([1 / n], {stroke: "#999", strokeDasharray: "4,3"})]
      })}${plot({
        width: 640, height: 320, grid: true, inset: 20, x: {label: "Komponent 1 („trh“)"}, y: {label: "Komponent 2"},
        marks: [Plot.ruleY([0]), Plot.dot(pts, {x: "a", y: "b", fill: blue, r: 5}),
                ...LABEL_POS.map(c => Plot.text(pts.filter(p => p.pos === c.pos), {x: "a", y: "b", text: "name", dx: c.dx, dy: c.dy, textAnchor: c.anchor, fontSize: 12,
                                                                                    fill: "#1b2533", stroke: "white", strokeWidth: 3, paintOrder: "stroke"}))]
      })}</div>`,
      html`<div>${stat("Prvý komponent vysvetľuje:", sk.format(".0f")(100 * P.ev[0] / tot) + " % rozptylu")}${stat("Prvé tri:", sk.format(".0f")(100 * d3.sum(P.ev.slice(0, 3)) / tot) + " %")}</div>`
    ];
  });

  // ---------- calibration by simulated moments ----------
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

  // ---------- build a portfolio: four assets, search over random portfolios; goal, horizon, loss tolerance, cap ----------
  widgets["w-build"] = () => mount("w-build", {
    method: wide(Inputs.select(["Podľa profilu (H, strata)", "1/N", "Minimálny rozptyl", "Max Sharpe", "Minimálny CVaR 95 %", "Averzia k riziku"], {label: "Cieľ (metóda)"}), "auto"),
    H: range([1, 30], 1, 5, "Horizont H (roky)"),
    loss: range([5, 60], 5, 20, "Max. strata (%)"),
    cap: range([0.25, 1], 0.05, 1, "Max. váha akcie"),
    lam: range([1, 100], 1, 10, "λ (cieľ averzia)"),
    rf: range([0, 5], 0.25, 2, "Bezriziková r_f (%)")
  }, ({method, H, loss, cap, lam, rf}) => {
    const build = getBuild();
    const ok = build.filter(p => Math.max(...p.w) <= cap + 1e-9);
    const sharpeOf = p => (p.mu - rf / 100) / p.sd;
    // bad scenario: 5th percentile of the value after H years, minus 1 (log-normal model of the portfolio)
    const badCase = p => Math.exp(H * (p.mu - p.sd * p.sd / 2) - 1.6449 * p.sd * Math.sqrt(H)) - 1;
    const fits = p => badCase(p) >= -loss / 100;
    const profile = method.startsWith("Podľa");
    const feasible = ok.filter(fits);
    const pick = {
      "Podľa profilu (H, strata)": () => feasible.length ? d3.greatest(feasible, p => p.mu) : d3.least(ok, p => p.sd),
      "1/N": () => build[0],
      "Minimálny rozptyl": () => d3.least(ok, p => p.sd),
      "Max Sharpe": () => d3.greatest(ok, sharpeOf),
      "Minimálny CVaR 95 %": () => d3.least(ok, p => p.cvar),
      "Averzia k riziku": () => d3.greatest(ok, p => p.mu - lam / 2 * p.sd * p.sd)
    }[method]();
    const cloud = ok.filter((_, i) => i % 4 === 0).map(p => ({sd: 100 * p.sd, mu: 100 * p.mu, s: sharpeOf(p), f: !profile || fits(p)}));
    const sel = [{sd: 100 * pick.sd, mu: 100 * pick.mu}], eq = [{sd: 100 * build[0].sd, mu: 100 * build[0].mu}];
    const bars = ["A", "B", "C", "D"].map((a, i) => ({a, w: pick.w[i]}));
    const pct = v => sk.format(".1f")(100 * v) + " %";
    return [
      html`<div class="row">${plot({
        width: 760, height: 205, grid: true, marginTop: 34,
        x: {label: "Volatilita (% p.a.)", domain: [9, 30]}, y: {label: "Výnos (% p.a.)", domain: [4.5, 13]},
        color: {scheme: "Blues", legend: true, label: "Sharpe", tickFormat: sk.format(".2f")},
        marks: [
          Plot.dot(cloud.filter(d => !d.f), {x: "sd", y: "mu", fill: "#c9d1db", r: 1.6, fillOpacity: 0.7}),
          Plot.dot(cloud.filter(d => d.f), {x: "sd", y: "mu", fill: "s", r: 1.6, fillOpacity: 0.6}),
          Plot.dot(eq, {x: "sd", y: "mu", stroke: "#111", r: 6, strokeWidth: 2}),
          Plot.text(eq, {x: "sd", y: "mu", text: () => "1/N", dx: 11, textAnchor: "start", fontSize: 14, fontWeight: 600,
                         fill: "#111", stroke: "white", strokeWidth: 4, paintOrder: "stroke"}),
          Plot.dot(sel, {x: "sd", y: "mu", fill: red, stroke: "white", r: 8})
        ]
      })}${plot({
        width: 340, height: 205, y: {label: "Váha (podiel)", domain: [0, 1]}, x: {label: "Akcia", type: "band"},
        marks: [
          Plot.barY(bars, {x: "a", y: "w", fill: blue}),
          Plot.text(bars, {x: "a", y: "w", text: d => sk.format(".2f")(d.w), dy: -10, fontSize: 14}),
          Plot.ruleY([0])
        ]
      })}</div>`,
      html`<div>
        ${stat("Výnos:", pct(pick.mu))}${stat("Volatilita:", pct(pick.sd))}${stat("Sharpe:", sharpeOf(pick).toFixed(2))}
        ${stat(`Zlý scenár po ${H} r.:`, pct(badCase(pick)))}${stat("Denné CVaR 95 %:", pct(pick.cvar))}
        ${profile && !feasible.length ? html`<span class="stat">limit nesplní žiadne portfólio: minimálny rozptyl</span>` : ""}
      </div>`
    ];
  });

  // ---------- story of a model company: dilution of ownership over financing rounds ----------
  const CAP_HOLDERS = ["Zakladatelia", "Anjel", "Fond (VC)", "IPO investori"];
  function capTable(newPct, growth, founders = 1e6, price0 = 0.10) {
    const stages = ["Založenie", "Anjel", "Fond (VC)", "IPO"], hold = {Zakladatelia: founders}, out = [];
    stages.forEach((st, k) => {
      if (k > 0) hold[CAP_HOLDERS[k]] = d3.sum(Object.values(hold)) * newPct[k - 1] / 100;
      const tot = d3.sum(Object.values(hold)), price = price0 * growth ** k;
      out.push({stage: st, shares: {...hold}, total: tot, price, foundersValue: founders * price, firmValue: tot * price});
    });
    return out;
  }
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

  // ---------- index weighting on a model market of 30 invented firms ----------
  const SECTORS = ["Technológie", "Zdravotníctvo", "Financie", "Spotrebné tovary", "Energetika"];
  const SECT_COL = [blue, green, "#6a4fb3", "#e09a00", red];
  const MKT = {m: 0.07, sm: 0.15, ss: 0.07};   // market drift and volatility, sector volatility (model)
  function modelMarket(seed, years) {
    const r = mulberry32(1000 + seed), rr = mulberry32(5000 + seed), firms = [];
    const capMu = [4.0, 3.5, 3.4, 3.3, 3.2], idio = [0.32, 0.24, 0.22, 0.16, 0.24];
    const divLo = [0, 1, 2, 2, 3], divHi = [1, 3, 4, 3.5, 6];
    SECTORS.forEach((_, s) => {
      for (let k = 0; k < 6; k++) {
        const cap0 = Math.exp(capMu[s] + 0.8 * randn(r));
        firms.push({name: "TZFSE"[s] + (k + 1), s, cap: cap0, div: (divLo[s] + (divHi[s] - divLo[s]) * r()) / 100, idio: idio[s]});
      }
    });
    for (let y = 0; y < years; y++) {
      const m = MKT.m + MKT.sm * randn(rr), sf = SECTORS.map(() => MKT.ss * randn(rr));
      for (const f of firms)
        f.cap *= Math.exp(m + sf[f.s] + f.idio * randn(rr) - 0.5 * (MKT.sm ** 2 + MKT.ss ** 2 + f.idio ** 2));
    }
    return firms;
  }
  function indexWeights(firms, rule) {
    if (rule.startsWith("rovnaké")) return firms.map(() => 1 / firms.length);
    const pick = rule.startsWith("dividendový") ? new Set(d3.sort(d3.range(firms.length), i => -firms[i].div).slice(0, 10)) : null;
    const base = firms.map((f, i) => !pick || pick.has(i) ? f.cap : 0), tot = d3.sum(base);
    return base.map(v => v / tot);
  }
  function indexVol(firms, w) {
    let v = 0;
    for (let i = 0; i < firms.length; i++) for (let j = 0; j < firms.length; j++)
      v += w[i] * w[j] * (MKT.sm ** 2 + (firms[i].s === firms[j].s ? MKT.ss ** 2 : 0) + (i === j ? firms[i].idio ** 2 : 0));
    return Math.sqrt(v);
  }
  widgets["w-index"] = () => mount("w-index", {
    rule: wide(Inputs.select(["kapitalizačné váhy", "rovnaké váhy", "dividendový výber (10 firiem)"], {label: "Váženie"}), "auto"),
    years: range([0, 20], 1, 10, "Roky vývoja cien"),
    seed: range([1, 30], 1, 3, "Seed (história)")
  }, ({rule, years, seed}) => {
    const firms = modelMarket(seed, years), w = indexWeights(firms, rule), w0 = indexWeights(modelMarket(seed, 0), rule);
    const rows = d3.sort(firms.map((f, i) => ({name: f.name, s: SECTORS[f.s], w: w[i]})).filter(d => d.w > 0), d => -d.w);
    const sect = SECTORS.map((s, k) => ({s, w: d3.sum(firms, (f, i) => f.s === k ? w[i] : 0)}));
    const topS = d3.greatest(sect, d => d.w), iMax = d3.maxIndex(w);
    const pct = v => sk.format(".1f")(100 * v) + " %";
    return [
      plot({
        width: 1100, height: 218, marginLeft: 50, marginBottom: 42,
        x: {label: "Firma", domain: rows.map(d => d.name)}, y: {label: "Váha v indexe (%)", tickFormat: v => sk.format(".0f")(100 * v)},
        color: {legend: true, domain: SECTORS, range: SECT_COL},
        marks: [Plot.barY(rows, {x: "name", y: "w", fill: "s"}), Plot.ruleY([0])]
      }),
      html`<div>${stat("Top 5 firiem:", pct(d3.sum(d3.sort(w, v => -v).slice(0, 5))))}${stat("Efektívny počet firiem:", sk.format(".1f")(1 / d3.sum(w, v => v * v)))}${stat("Najväčšie odvetvie:", `${topS.s} ${pct(topS.w)}`)}${stat("Najväčšia firma:", `${firms[iMax].name} ${pct(w[iMax])}, na začiatku ${pct(w0[iMax])}`)}${stat("Volatilita (model):", pct(indexVol(firms, w)))}</div>`
    ];
  });

  // ---------- portfolio of the four synthetic stocks: weights, cap per stock, horizon, costs ----------
  const MIX = (() => {
    const muD = [0.0002, 0.0004, 0.0005, 0.0003], vol = [0.008, 0.012, 0.018, 0.010];
    const kor = [[1, 0.3, 0.2, 0.1], [0.3, 1, 0.4, 0.2], [0.2, 0.4, 1, 0.3], [0.1, 0.2, 0.3, 1]];
    const sd = vol.map(v => v * Math.sqrt(252));
    return {mu: muD.map(m => 252 * m), S: kor.map((row, i) => row.map((c, j) => c * sd[i] * sd[j]))};
  })();
  function capWeights(raw, cap) {
    const s0 = d3.sum(raw);
    let w = s0 > 0 ? raw.map(x => x / s0) : raw.map(() => 1 / raw.length);
    for (let it = 0; it < w.length; it++) {
      const over = w.map(x => x > cap + 1e-12);
      if (!over.some(Boolean)) break;
      const excess = d3.sum(w, (x, i) => over[i] ? x - cap : 0);
      w = w.map((x, i) => over[i] ? cap : x);
      const free = w.map((x, i) => !over[i] && x < cap - 1e-12), fs = d3.sum(w, (x, i) => free[i] ? x : 0);
      const nf = d3.sum(free, f => +f);
      w = w.map((x, i) => free[i] ? x + excess * (fs > 0 ? x / fs : 1 / nf) : x);
    }
    return w;
  }
  function mixStats(w, years, cost) {
    const m = d3.sum(w, (x, i) => x * MIX.mu[i]) - cost;
    let v = 0; for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) v += w[i] * MIX.S[i][j] * w[j];
    const s = Math.sqrt(v), z = 1.6448536;
    const band = d3.range(0, years + 1).map(t => {
      const c = Math.log(100) + (m - s * s / 2) * t, d = s * Math.sqrt(t);
      return {t, p05: Math.exp(c - z * d), p50: Math.exp(c), p95: Math.exp(c + z * d)};
    });
    return {m, s, maxW: d3.max(w), effN: 1 / d3.sum(w, x => x * x), band};
  }
  widgets["w-mix"] = () => mount("w-mix", {
    wa: range([0, 100], 5, 10, "Váha A"),
    wb: range([0, 100], 5, 20, "Váha B"),
    wc: range([0, 100], 5, 50, "Váha C"),
    wd: range([0, 100], 5, 20, "Váha D"),
    cap: range([0.25, 1], 0.05, 0.4, "Limit jednej akcie"),
    years: range([1, 30], 1, 10, "Horizont (roky)"),
    cost: range([0, 2], 0.1, 0.5, "Náklady (% ročne)")
  }, ({wa, wb, wc, wd, cap, years, cost}) => {
    const w = capWeights([wa, wb, wc, wd], cap), P = mixStats(w, years, cost / 100), B = mixStats([0.25, 0.25, 0.25, 0.25], years, cost / 100);
    const bars = ["A", "B", "C", "D"].flatMap((a, i) => [{a, k: "portfólio", w: w[i]}, {a, k: "1/N", w: 0.25}]);
    const pct = v => sk.format(".1f")(100 * v) + " %", eur = v => sk.format(",.0f")(v) + " €";
    return [
      html`<div class="row">${plot({
        width: 340, height: 196, marginBottom: 44, fx: {label: "Akcia", domain: ["A", "B", "C", "D"]}, x: {axis: null, domain: ["portfólio", "1/N"]},
        y: {label: "Váha (podiel)", domain: [0, 1]}, color: {legend: true, domain: ["portfólio", "1/N"], range: [blue, "#bbb"]},
        marks: [Plot.barY(bars, {fx: "a", x: "k", y: "w", fill: "k"}),
                Plot.ruleY([cap], {stroke: red, strokeDasharray: "4,3"})]
      })}${plot({
        width: 760, height: 190, grid: true, x: {label: "Roky"}, y: {label: "Hodnota 100 € (model)"},
        marks: [Plot.areaY(P.band, {x: "t", y1: "p05", y2: "p95", fill: blue, fillOpacity: 0.15}),
                Plot.line(P.band, {x: "t", y: "p50", stroke: blue, strokeWidth: 2.5}),
                Plot.line(B.band, {x: "t", y: "p50", stroke: "#333", strokeDasharray: "5,4"}),
                Plot.line(B.band, {x: "t", y: "p05", stroke: "#999", strokeDasharray: "2,3"})]
      })}</div>`,
      html`<div>${stat("Výnos po nákladoch / volatilita:", `${pct(P.m)} / ${pct(P.s)}`)}${stat("Najväčšia váha:", pct(P.maxW))}${stat("Efektívny počet:", sk.format(".1f")(P.effN))}${stat(`Po ${years} r. 5. percentil / medián:`, `${eur(P.band.at(-1).p05)} / ${eur(P.band.at(-1).p50)}`)}${stat("1/N: 5. percentil / medián:", `${eur(B.band.at(-1).p05)} / ${eur(B.band.at(-1).p50)}`)}</div>`
    ];
  });

  // Light widgets at once; the heavy ones only when their slide is first shown.
  function start() {
    const lazy = new Set(["w-cmp3", "w-msm", "w-build", "w-sphow", "w-spcmp", "w-spnn"]);
    for (const [id, make] of Object.entries(widgets)) {
      if (lazy.has(id)) continue;
      try { make(); } catch (e) { console.error(id, e); }
    }
    const done = new Set();
    const tryLazy = () => {
      for (const id of lazy) {
        const root = document.getElementById(id);
        const slide = root?.closest("section");
        if (done.has(id) || !slide || !slide.classList.contains("present")) continue;
        done.add(id);
        const wait = document.createElement("div");
        wait.className = "stat";
        wait.textContent = "Počítam…";
        root.replaceChildren(wait);
        setTimeout(() => {
          root.replaceChildren();
          try { widgets[id](); } catch (e) { console.error(id, e); }
        }, 30);
      }
    };
    // keep the takeaway box clear of the code button: the button width becomes --drawer-w on its slide
    const fitDrawer = slide => {
      const sm = slide && slide.querySelector(":scope > details.code-drawer > summary");
      if (sm && sm.offsetWidth) slide.style.setProperty("--drawer-w", `${sm.offsetWidth + 24}px`);
    };
    if (window.Reveal) {
      Reveal.on("ready", e => { tryLazy(); fitDrawer(e.currentSlide); });
      Reveal.on("slidechanged", e => { tryLazy(); fitDrawer(e.currentSlide); });
    }
    setTimeout(tryLazy, 500);
  }
  if (typeof module !== "undefined" && module.exports) {    // Node: export the core for the precompute
    module.exports = {msmGrid, buildData, encodeBuild, scanAll, STRATS, ib01Returns, backtest, perf, pfScan, pfWindows, PF_METHODS, meanCov, rebalance, SPM, SPN, NN, SP_SOURCES, spTarget, spRun, spTimes, spIndex, spWindows};
    return;
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
