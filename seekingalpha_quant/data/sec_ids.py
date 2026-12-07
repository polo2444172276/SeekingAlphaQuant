"""SEC identity data: ticker -> CIK and filer type / domicile.

Vendors' CIKs are often stale (ticker recycled, new holding company): EODHD had 104
mismatches out of ~4.8k US names in 2026-12 (PCB pointed to a dead Tennessee bank).
Use SEC's own ticker file as the source of truth.
"""
import json
import os
import time
from pathlib import Path

import requests

UA = {"User-Agent": "SeekingAlphaQuant research bot admin@example.com"}  # www.sec.gov wants a contact-style UA
_S = requests.Session()
_S.headers.update(UA)
_S.verify = os.environ.get("REQUESTS_CA_BUNDLE", "/root/.ccr/ca-bundle.crt")
US_STATES = set("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH "
                "NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY PR".split())


def ticker_map(cache_dir):
    """{symbol (Yahoo style, BRK-B): cik} from SEC company_tickers.json, cached for a day."""
    p = Path(cache_dir) / "sec_company_tickers.json"
    if not p.exists() or time.time() - p.stat().st_mtime > 86400:
        p.parent.mkdir(parents=True, exist_ok=True)
        r = _S.get("https://www.sec.gov/files/company_tickers.json", timeout=60)
        r.raise_for_status()
        r.json()   # refuse to cache an HTML error page
        p.write_text(r.text)
    return {v["ticker"].replace(".", "-"): int(v["cik_str"]) for v in json.loads(p.read_text()).values()}


def filer_info(cik, cache_dir):
    """{'annual_form': '10-K'|'20-F'|'40-F'|None, 'inc': state, 'hq': state, 'us': bool, 'name': ...}."""
    p = Path(cache_dir) / "submissions" / f"CIK{int(cik):010d}.json"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        r = _S.get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json", timeout=60)
        time.sleep(0.12)
        if r.status_code != 200:
            return None
        p.write_text(r.text)
    d = json.loads(p.read_text())
    forms = d.get("filings", {}).get("recent", {}).get("form", [])
    annual = next((f for f in forms if f in ("10-K", "10-K405", "20-F", "40-F", "10-KSB")), None)
    inc = d.get("stateOfIncorporation") or None
    hq = ((d.get("addresses") or {}).get("business") or {}).get("stateOrCountry")
    us_place = inc in US_STATES or hq in US_STATES
    # banks that file annual reports with their bank regulator (FDIC/OCC) have no 10-K at SEC
    us = us_place and annual not in ("20-F", "40-F")
    return {"annual_form": annual, "inc": inc, "hq": hq, "us": bool(us), "name": d.get("name")}
