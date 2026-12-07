"""Cash paid for acquisitions per fiscal year, from SEC XBRL (data.sec.gov companyconcept).

EODHD's standardized cash-flow statement folds acquisitions into other investing lines, so
criterion 8 of the Buffett screen takes them from the filings instead. For each CIK the first
us-gaap tag that exists is used:
  PaymentsToAcquireBusinessesNetOfCashAcquired, PaymentsToAcquireBusinessesGross,
  PaymentsToAcquireBusinessesAndInterestInAffiliates
Only 10-K full-year facts are kept, keyed by period end date. A CIK with none of the tags gets
{"tag": null}: either it made no acquisitions or it reports under IFRS (20-F filers); the
screen then falls back to the goodwill proxy.

Usage: python scripts/sec_acquisitions.py EODHD_CACHE_DIR OUT_JSON
"""
import concurrent.futures as cf
import glob
import gzip
import json
import os
import sys
import threading
import time

import requests

TAGS = ["PaymentsToAcquireBusinessesNetOfCashAcquired", "PaymentsToAcquireBusinessesGross",
        "PaymentsToAcquireBusinessesAndInterestInAffiliates"]
UA = os.environ.get("SEC_USER_AGENT", "SeekingAlphaQuant research script research@example.com")
S = requests.Session()
S.headers["User-Agent"] = UA
S.verify = os.environ.get("REQUESTS_CA_BUNDLE", "/root/.ccr/ca-bundle.crt")
_lock, _last = threading.Lock(), [0.0]


def get(url):
    for attempt in range(5):
        with _lock:  # SEC allows 10 requests/s
            wait = _last[0] + 0.12 - time.time()
            if wait > 0:
                time.sleep(wait)
            _last[0] = time.time()
        try:
            r = S.get(url, timeout=30)
        except requests.RequestException:
            time.sleep(2 * (attempt + 1))
            continue
        if r.status_code == 404:
            return None
        if r.status_code in (429, 503):
            time.sleep(5 * (attempt + 1))
            continue
        if r.status_code == 200:
            return r.json()
    return None


def fetch(cik):
    for tag in TAGS:
        d = get(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik}/us-gaap/{tag}.json")
        if not d:
            continue
        by_end = {}
        for x in d.get("units", {}).get("USD", []):
            if x.get("form", "").startswith("10-K") and x.get("fp") == "FY" and x.get("start"):
                # keep full-year spans only (330-400 days); latest filing wins
                days = (time.mktime(time.strptime(x["end"], "%Y-%m-%d")) -
                        time.mktime(time.strptime(x["start"], "%Y-%m-%d"))) / 86400
                if 330 <= days <= 400:
                    by_end[x["end"]] = x["val"]
        if by_end:
            return {"tag": tag, "by_end": by_end}
    return {"tag": None, "by_end": {}}


def main():
    cache_dir, out = sys.argv[1], sys.argv[2]
    done = json.load(open(out)) if os.path.exists(out) else {}
    ciks = set()
    for p in glob.glob(os.path.join(cache_dir, "*.json.gz")):
        g = json.loads(gzip.decompress(open(p, "rb").read()))["General"]
        if g.get("CIK"):
            ciks.add(str(g["CIK"]).zfill(10))
    todo = sorted(ciks - set(done))
    print(f"{len(ciks)} CIKs, {len(todo)} to fetch", flush=True)
    with cf.ThreadPoolExecutor(8) as pool:
        futs = {pool.submit(fetch, c): c for c in todo}
        for i, f in enumerate(cf.as_completed(futs), 1):
            done[futs[f]] = f.result()
            if i % 250 == 0:
                json.dump(done, open(out, "w"))
                print(f"{i}/{len(todo)}", flush=True)
    json.dump(done, open(out, "w"))
    print("with tag:", sum(1 for v in done.values() if v["tag"]), "of", len(done))


if __name__ == "__main__":
    main()
