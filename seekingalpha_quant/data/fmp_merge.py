"""Patch EODHD yearly statements with FMP where FMP is known to be more reliable.

Checked against SEC XBRL (2026-12, Omega Flex, CompX, Cass, Gencor, Ennis):
  * goodwill / intangible assets: EODHD's intangibleAssets often already includes goodwill
  * stock-based compensation: EODHD sometimes holds negative or unrelated numbers
  * FMP sometimes has an empty latest-year cash-flow statement (all zeros): then keep EODHD
FMP responses come from the cache written by scripts/crosscheck_fmp.py (DIR/fmp/*.json).
"""
import datetime as dt
import json
from pathlib import Path


def _load(fmp_dir, kind, sym):
    p = Path(fmp_dir) / f"{kind}_limit=15_symbol={sym.replace('.', '-')}.json"
    if not p.exists():
        return None
    d = json.loads(p.read_text())
    return {x["date"]: x for x in d} if isinstance(d, list) else None


def _match(dates, d, days=10):
    d0 = dt.date.fromisoformat(d[:10])
    best = min(dates, key=lambda x: abs((dt.date.fromisoformat(x[:10]) - d0).days), default=None)
    return best if best and abs((dt.date.fromisoformat(best[:10]) - d0).days) <= days else None


def merge(d, fmp_dir, sym):
    """Return (d, n_years_patched). d is modified in place."""
    bal = _load(fmp_dir, "balance-sheet-statement", sym)
    cas = _load(fmp_dir, "cash-flow-statement", sym)
    n = 0
    if bal:
        for date, b in d["yearly"]["Balance_Sheet"].items():
            m = _match(bal, date)
            if m and bal[m].get("goodwill") is not None:
                b["goodWill"] = bal[m].get("goodwill") or 0
                b["intangibleAssets"] = bal[m].get("intangibleAssets") or 0
                n += 1
    if cas:
        for date, c in d["yearly"]["Cash_Flow"].items():
            m = _match(cas, date)
            if m and (cas[m].get("operatingCashFlow") or cas[m].get("freeCashFlow")):   # not an empty year
                c["stockBasedCompensation"] = cas[m].get("stockBasedCompensation") or 0
    return d, n
