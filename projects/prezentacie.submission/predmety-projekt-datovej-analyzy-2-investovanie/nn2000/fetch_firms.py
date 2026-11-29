"""SEC company facts (EPS with filing dates) and Yahoo prices with splits for the 18 stocks of the lecture -> raw/firms.json."""
import json
import os
import time
from datetime import datetime, timezone

from fetch import RAW, get

T = ["AAPL", "MSFT", "AMZN", "GOOGL", "JPM", "XOM", "JNJ", "PG", "KO", "WMT", "INTC", "CSCO", "PFE", "IBM", "DIS", "MCD", "CAT", "HD"]
EXTRA = {"GOOGL": [1288776], "DIS": [1001039], "XOM": [34088]}               # predecessors that filed under another number
TAGS = ["EarningsPerShareDiluted", "EarningsPerShareBasicAndDiluted"]

cik = {v["ticker"]: v["cik_str"] for v in json.load(open(os.path.join(RAW, "sec_tickers.json"))).values()}
out = {}
for t in T:
    facts = []
    for c in sorted({cik[t], *EXTRA.get(t, [])}):
        p = os.path.join(RAW, f"sec_{c}.json")
        if not os.path.exists(p):
            open(p, "wb").write(get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json"))
            time.sleep(0.3)
        g = json.load(open(p, encoding="utf-8"))["facts"].get("us-gaap", {})
        for tag in TAGS:
            for x in g.get(tag, {}).get("units", {}).get("USD/shares", []):
                if x["form"] in ("10-K", "10-Q", "10-K/A", "10-Q/A") and "start" in x:
                    facts.append([x["start"], x["end"], x["filed"], x["form"], x["val"], x["accn"], tag])
    p1, p2 = (int(datetime(*d, tzinfo=timezone.utc).timestamp()) for d in ((2006, 1, 1), (2026, 10, 31)))
    r = json.loads(get(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1={p1}&period2={p2}&interval=1d&events=split%2Cdiv"))["chart"]["result"][0]
    day = lambda s: datetime.fromtimestamp(s, timezone.utc).strftime("%Y-%m-%d")
    sp = sorted((day(x["date"]), x["numerator"] / x["denominator"]) for x in r.get("events", {}).get("splits", {}).values())
    out[t] = {"facts": facts, "d": [day(s) for s in r["timestamp"]], "close": r["indicators"]["quote"][0]["close"],
              "adj": r["indicators"]["adjclose"][0]["adjclose"], "splits": sp}
    f = sorted(x[2] for x in facts)
    print(t, len(facts), f[0] if f else None, f[-1] if f else None, "splits", sp)
    time.sleep(0.3)
json.dump(out, open(os.path.join(RAW, "firms.json"), "w"))
