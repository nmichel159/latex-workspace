"""Downloads the raw data of the architecture comparison into raw/ (kept out of git):
Ken French Data Library (CRSP, daily value-weighted industry portfolios and factors), Shiller's S&P data, SEC company facts."""
import json
import os
import sys
import time
import urllib.request

RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw")
UA = {"User-Agent": "Mozilla/5.0 (research script)"}
FF = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
JOBS = {
    "ff_ind10_daily.zip": [FF + "10_Industry_Portfolios_daily_CSV.zip"],
    "ff_factors_daily.zip": [FF + "F-F_Research_Data_Factors_daily_CSV.zip"],
    "shiller.xls": ["https://img1.wsimg.com/blobby/go/e5e77e0b-59d1-44d9-ab25-4763ac982e53/downloads/249997aa-1eef-4237-93ec-2d319f7881ab/ie_data.xls",
                    "http://www.econ.yale.edu/~shiller/data/ie_data.xls"],
    "sec_tickers.json": ["https://www.sec.gov/files/company_tickers.json"],
    "sec_AAPL.json": ["https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json"],
}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()


if __name__ == "__main__":
    os.makedirs(RAW, exist_ok=True)
    for name, urls in JOBS.items():
        p = os.path.join(RAW, name)
        for u in urls:
            if os.path.exists(p):
                break
            try:
                b = get(u)
                open(p, "wb").write(b)
                print(name, len(b), u)
            except Exception as e:
                print(name, "FAILED", u, e)
            time.sleep(0.5)
