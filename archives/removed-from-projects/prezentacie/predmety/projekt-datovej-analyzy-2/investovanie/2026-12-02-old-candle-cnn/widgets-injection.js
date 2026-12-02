// widgets.js, before the w-art widget: injected the old candle network (trained on stocks, tested on sector ETFs) from data-cnnsv.js
  const CSV = typeof window !== "undefined" ? window.CNNSV : null;
  if (ART && CSV) {
    ARTC[CSV.name] = "#0a9bd6";
    for (const B of Object.values(ART.modes)) {
      B.lines[CSV.name] = CSV.line; B.top[CSV.name] = CSV.top;
      for (const p of Object.keys(B.stats)) { B.stats[p][CSV.name] = CSV.stats[p]; B.seeds[p][CSV.name] = CSV.seeds[p].map(x => ({...x})); }
    }
  }
// main.qmd line 26: <script src="data-cnnsv.js"></script>
