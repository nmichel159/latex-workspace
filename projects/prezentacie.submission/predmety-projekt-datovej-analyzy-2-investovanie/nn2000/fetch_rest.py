"""The raw files that fetch.py does not download: FRED series and the E/P portfolios of K. French. Existing files are kept.
python fetch_rest.py            downloads what is missing into raw/
python fetch_rest.py compare    downloads to memory only and compares with the files in raw/"""
import os
import sys
import urllib.request

RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw")
FF = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
JOBS = {f"fred_{n}.csv": f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={n}" for n in ("GS10", "TB3MS", "BAA", "AAA", "USREC")}
JOBS["Portfolios_Formed_on_E-P.zip"] = FF + "Portfolios_Formed_on_E-P_CSV.zip"


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8"}), timeout=20).read()


if __name__ == "__main__":
    os.makedirs(RAW, exist_ok=True)
    for name, url in JOBS.items():
        p = os.path.join(RAW, name)
        try:
            if sys.argv[1:] == ["compare"]:
                a, b = open(p, "rb").read(), get(url)
                print(name, "identical" if a.replace(b"\r\n", b"\n") == b.replace(b"\r\n", b"\n") else f"differs: {len(a)} and {len(b)} bytes")
            elif not os.path.exists(p):
                b = get(url)
                open(p, "wb").write(b)
                print(name, len(b))
        except Exception as e:
            print(name, "FAILED", e)
