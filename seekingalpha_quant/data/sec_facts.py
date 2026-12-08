"""SEC XBRL companyfacts (data.sec.gov): one call per company gives every us-gaap fact it filed.

annual(facts, tags) -> {fiscal period end 'YYYY-MM-DD': value} from 10-K filings, the first tag
in `tags` that has data for that year wins; duration facts must span ~1 year. For one period,
the most recently filed value wins (restatements).
"""
import datetime as dt
import json
import os
import time
from pathlib import Path

import requests

_S = requests.Session()
_S.headers["User-Agent"] = "SeekingAlphaQuant research bot admin@example.com"
_S.verify = os.environ.get("REQUESTS_CA_BUNDLE", "/root/.ccr/ca-bundle.crt")


def companyfacts(cik, cache_dir):
    p = Path(cache_dir) / f"{int(cik)}.json"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        for i in range(4):
            r = _S.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010d}.json", timeout=90)
            time.sleep(0.12)
            if r.status_code == 200:
                p.write_text(r.text)
                break
            if r.status_code == 404:
                p.write_text("{}")
                break
            time.sleep(2 ** i)
    try:
        return json.loads(p.read_text()).get("facts", {}).get("us-gaap", {})
    except (OSError, json.JSONDecodeError):
        return {}


def _days(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


def annual(facts, tags, instant=False, unit="USD"):
    out = {}
    for tag in tags:
        best = {}
        for x in facts.get(tag, {}).get("units", {}).get(unit, []):
            if not str(x.get("form", "")).startswith("10-K"):
                continue
            if not instant and (not x.get("start") or not 330 <= _days(x["start"], x["end"]) <= 400):
                continue
            if instant and x.get("start"):
                continue
            e = x["end"]
            if e not in best or x.get("filed", "") > best[e][1]:
                best[e] = (x["val"], x.get("filed", ""))
        for e, (v, _) in best.items():
            # same fiscal year can carry a slightly different end date across tags: key by year-month
            if not any(k[:7] == e[:7] for k in out):
                out[e] = float(v)
    return dict(sorted(out.items(), reverse=True))


def by_year(series):
    """{'YYYY-MM-DD': v} -> {fiscal year label (end year; Jan-Mar ends count as prior year): v}."""
    out = {}
    for e, v in series.items():
        y = int(e[:4]) - (1 if int(e[5:7]) <= 3 else 0)
        out.setdefault(y, v)
    return out


def concept(cik, tag, cache_dir):
    """One us-gaap tag for one company (companyconcept: small, unlike companyfacts), in the
    same {tag: {"units": ...}} shape annual() reads. Missing tag -> {}."""
    p = Path(cache_dir) / f"{int(cik)}_{tag}.json"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        for i in range(4):
            r = _S.get(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{int(cik):010d}/us-gaap/{tag}.json", timeout=60)
            time.sleep(0.12)
            if r.status_code in (200, 404):
                p.write_text(r.text if r.status_code == 200 else "{}")
                break
            time.sleep(2 ** i)
    try:
        d = json.loads(p.read_text())
    except (OSError, json.JSONDecodeError):
        return {}
    return {tag: {"units": d["units"]}} if d.get("units") else {}
