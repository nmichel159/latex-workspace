"""Runs the complete code of every drawer (as "Kopírovať všetko" gives it) in its own process, offline: Yahoo and French are answered from
the local files. python run_all.py <main.qmd> [title start]; prints failures and writes the outputs to nn2000/raw/drawers/."""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import code_tabs as C

OUT = os.path.join(HERE, "nn2000", "raw", "drawers")
DATA = os.path.join(HERE, "..", "..", "..", "outputs", "prezentacie", "predmety", "projekt-datovej-analyzy-2", "investovanie", "cache")
STUB = '''
def stiahni(ticker, start="2006-01-01", end="2026-10-31"):
    import json as _j, pandas as _p, os as _o
    if ticker == "IB01.L":
        x = _p.Series(_j.load(open("raw/ib01.json"))); x.index = _p.to_datetime(x.index)
        return _p.DataFrame({"close": x})
    f = r"%s/data/" + ticker + ".csv"
    if _o.path.exists(f):
        d = _p.read_csv(f, index_col=0, parse_dates=True)
        d.columns = [c.lower() for c in d.columns]
        return d[["open", "high", "low", "close"]]
    J = _j.loads(open(r"%s", encoding="utf-8").read().strip()[len("window.SP500 = "):-1])
    return _p.DataFrame({"close": J["c"][ticker]}, index=_p.to_datetime(J["d"]))
''' % (DATA.replace("\\", "/"), os.path.join(HERE, "..", "..", "prezentacie", "predmety", "projekt-datovej-analyzy-2", "investovanie", "data-sp500.js").replace("\\", "/"))


def code_of(s):
    m = re.search(r'<details class="code-drawer">.*?</details>', s, re.S)
    return None if not m else "\n\n\n".join(x.strip("\n") for x in re.findall(r"^```\{\.python\}\n(.*?)^```", m[0], re.S | re.M))


def run(a):
    k, title, c = a
    c = re.sub(r"^def stiahni\(.*?(?=^\S)", STUB.strip() + "\n\n\n", c, flags=re.S | re.M)
    c = re.sub(r'urllib\.request\.urlopen\(urllib\.request\.Request\(url, headers=\{"User-Agent": "Mozilla/5\.0"\}\)\)\.read\(\)', 'open("raw/ff_factors_daily.zip", "rb").read()', c)
    c = re.sub(r"^    select\(\) .*$", "    pass", c, flags=re.M)                # the 23-minute training of the former networks is not repeated
    c = c.replace("range(SIETI)", "range(2)").replace("otestuj(nacitaj(), \"TCN\", \"články\")", "otestuj(nacitaj(), \"TCN\", \"články\", 1)")
    f = os.path.join(OUT, f"{k:03d}.py")
    open(f, "w", encoding="utf-8").write(c)
    e = dict(os.environ, PYTHONUTF8="1", OMP_NUM_THREADS="2", PYTHONWARNINGS="ignore", PYTHONPATH=OUT)
    try:
        r = subprocess.run([sys.executable, f], cwd=os.path.join(HERE, "nn2000"), capture_output=True, text=True, encoding="utf-8", timeout=520, env=e)
        o, code = r.stdout + r.stderr, r.returncode
    except subprocess.TimeoutExpired:
        o, code = "TIMEOUT", 1
    open(f[:-3] + ".txt", "w", encoding="utf-8").write(f"# {title}\n{o}")
    return k, title, code, o


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    t = open(sys.argv[1], encoding="utf-8").read().replace("\r\n", "\n")
    jobs = [(k, title, code_of(t[a:b])) for k, (title, a, b) in enumerate(C.slides(t), 2) if code_of(t[a:b])]
    if len(sys.argv) > 2:
        jobs = [j for j in jobs if any(j[1].startswith(x) for x in sys.argv[2:])]
    bad = 0
    with ThreadPoolExecutor(10) as ex:
        for k, title, code, o in ex.map(run, jobs):
            if code:
                bad += 1
                print("FAILED", k, title, "\n   ", "\n    ".join(o.strip().splitlines()[-4:]), flush=True)
            elif len(sys.argv) > 2:
                print(k, title, "\n", o[-1500:])
    print(len(jobs), "drawers run,", bad, "failed")
