"""FDIC bank data (api.fdic.gov, public, no key): what bank statements in vendor data hide.

A listed bank is a holding company; its insured banks file quarterly Call Reports with the
FDIC. We match the holding company by name (FDIC abbreviates: BANCORP -> BCORP, FINANCIAL ->
FINL) and state, pull every quarter since 2000 for all banks it held, and compute:

  crisis_max_nco      worst annual net charge-off rate 2008-2011 (loans written off / loans)
  crisis_min_roa      worst annual ROA 2008-2011
  max_nco             worst annual net charge-off rate over all years on file
  noncurrent          loans 90+ days late or not accruing / loans, latest quarter
  cre_to_capital      construction + multifamily + non-owner-occupied commercial property loans
                      / (tier 1 capital + loan-loss allowance), latest quarter. Regulators look
                      closer above 300% (and construction above 100%).
  construction_to_capital
  uninsured_share     uninsured deposits / deposits (runs start here: SVB was ~90%)
  unrealized_to_equity  (fair - amortised cost) of AFS + HTM securities / equity
  brokered_share      brokered deposits / deposits (hot money)
  efficiency          non-interest expense / revenue (lower is better)
  fdic_first_year     first year on file (< 2008 means it went through the financial crisis)
  nonint_dep_share    non-interest-bearing deposits / deposits (cheap, sticky operating accounts)
  deposit_cost        deposit interest expense (last full year) / average deposits
  loan_cagr_3y        loan growth per year over the last 3 years (fast growth = loosened standards)
  cre_growth_3y       total growth of CRE loans over the last 3 years (regulators look at > 50%
                      together with CRE > 300% of capital)
"""
import difflib
import json
import re
import time
from pathlib import Path

import requests

API = "https://api.fdic.gov/banks"
_S = requests.Session()
_S.verify = "/root/.ccr/ca-bundle.crt"

FIELDS = ["CERT", "REPDTE", "RSSDHCR", "ASSET", "EQ", "DEP", "DEPUNINS", "BRO", "LNLSGR", "NTLNLS",
          "NCLNLSR", "NETINC", "RBCT1", "LNATRES", "LNRECONS", "LNREMULT", "LNRENROT", "SCAA", "SCAF",
          "SCHA", "SCHF", "EEFFR", "DEPNI", "EDEP"]

ABBR = {"BANCORPORATION": "BCORP", "BANCORP": "BCORP", "FINANCIAL": "FINL", "NATIONAL": "NATL",
        "COMMUNITY": "CMTY", "COUNTY": "CNTY", "BANK": "BK", "SERVICES": "SVC", "SVCS": "SVC",
        "TRUST": "TR", "BANKSHARES": "BKSHRS", "BANCSHARES": "BSHRS", "CORPORATION": "CORP",
        "SAINT": "ST", "MOUNTAIN": "MTN", "AMERICA": "AMER", "AMERICAN": "AMER", "CAPITAL": "CAP",
        "SAVINGS": "SVGS", "FEDERAL": "FED", "COMPANIES": "COS", "INSTITUTION": "INST",
        "INTERSTATE": "INTRST", "BUSINESS": "BUS", "FLORIDA": "FL", "BANKING": "BKG"}
DROP = {"INC", "CORP", "CO", "COMPANY", "THE", "LTD", "LLC", "HOLDING", "HOLDINGS", "GROUP", "MHC", "NA",
        "N", "A", "OF", "AND", "COS", "L", "C"}


# holding companies the name matcher misses (no holding company on file, renamed, odd FDIC names)
OVERRIDES = {"TOWN": ("cert", 35095), "NBN": ("cert", 19690), "PEBK": ("hc", "2818245"),
             "TFSL": ("hc", "3828036"), "HFBL": ("hc", "4253121"), "KFFB": ("hc", "3824476"),
             "FGBI": ("cert", 14028), "OBMT": ("hc", "4126609"), "BYFC": ("cert", 34352)}


def norm(name):
    n = (name or "").upper()
    n = re.sub(r"/[A-Z]{2}/|/[A-Z]{2}$|\\[A-Z]{2}\\", " ", n)   # SEC state tags: /KY/, \DE\ (not CULLEN/FROST)
    n = re.sub(r"[^A-Z0-9 ]", " ", n.replace("&", " AND "))
    toks = [ABBR.get(t, t) for t in n.split()]
    return " ".join(t for t in toks if t not in DROP)


def _get(path, params, tries=4):
    for i in range(tries):
        try:
            r = _S.get(f"{API}/{path}", params=params, timeout=90)
            if r.status_code == 200:
                return r.json()
        except requests.RequestException:
            pass
        time.sleep(2 ** i)
    raise RuntimeError(f"FDIC {path} failed: {params}")


def institutions(cache_dir):
    """Active FDIC institutions (cached for a week)."""
    p = Path(cache_dir) / "institutions_active.json"
    if not p.exists() or time.time() - p.stat().st_mtime > 7 * 86400:
        p.parent.mkdir(parents=True, exist_ok=True)
        rows, off = [], 0
        while True:
            d = _get("institutions", {"filters": "ACTIVE:1", "limit": 10000, "offset": off,
                                      "fields": "CERT,NAME,NAMEHCR,RSSDHCR,STALP,CITY,ASSET"})
            rows += [x["data"] for x in d["data"]]
            if len(d["data"]) < 10000:
                break
            off += 10000
        p.write_text(json.dumps(rows))
    return json.loads(p.read_text())


class Matcher:
    def __init__(self, inst):
        self.hc, self.bank = {}, {}
        for x in inst:
            if x.get("RSSDHCR") and x.get("NAMEHCR"):
                self.hc.setdefault(norm(x["NAMEHCR"]), []).append(x)
            self.bank.setdefault(norm(x["NAME"]), []).append(x)

    def match(self, names, state=None):
        """('hc', rssdhcr) or ('cert', cert) or None. names: SEC name first, then vendor name.
        Exact normalized name first (holding company, then bank); state only breaks ties.
        Fallback: near-identical name (ratio >= 0.9, spaces ignored) in the same state."""
        def pick(kind, cands):
            if kind == "hc":
                ids = {c["RSSDHCR"] for c in cands}
                if len(ids) > 1 and state:
                    ids = {c["RSSDHCR"] for c in cands if c.get("STALP") == state} or ids
                return ("hc", ids.pop()) if len(ids) == 1 else None
            best = max(cands, key=lambda c: c.get("ASSET") or 0)
            if best.get("RSSDHCR") and best["RSSDHCR"] != "0" and best.get("NAMEHCR"):
                return ("hc", best["RSSDHCR"])
            return ("cert", best["CERT"])
        keys = [k for k in (norm(n) for n in names) if k]
        for k in keys:
            for kind, table in (("hc", self.hc), ("cert", self.bank)):
                if table.get(k):
                    r = pick(kind, table[k])
                    if r:
                        return r
        if not state:
            return None
        for k in keys:
            ks = k.replace(" ", "")
            for kind, table in (("hc", self.hc), ("cert", self.bank)):
                best, br = None, 0.9
                for tk, cands in table.items():
                    loc = [c for c in cands if c.get("STALP") == state]
                    if loc:
                        r = difflib.SequenceMatcher(None, ks, tk.replace(" ", "")).ratio()
                        if r >= br:
                            best, br = (kind, loc), r
                if best:
                    r = pick(*best)
                    if r:
                        return r
        return None


def history(key, cache_dir):
    """Quarterly rows since 2000 for all banks of a holding company (or one bank)."""
    kind, ident = key
    p = Path(cache_dir) / "financials" / f"{kind}_{ident}.json"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        flt = f"RSSDHCR:{ident}" if kind == "hc" else f"CERT:{ident}"
        rows, off = [], 0
        while True:
            d = _get("financials", {"filters": f"{flt} AND REPDTE:[20000101 TO 99991231]",
                                    "fields": ",".join(FIELDS), "limit": 10000, "offset": off,
                                    "sort_by": "REPDTE", "sort_order": "ASC"})
            rows += [x["data"] for x in d["data"]]
            if len(d["data"]) < 10000:
                break
            off += 10000
        p.write_text(json.dumps(rows))
    return json.loads(p.read_text())


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def metrics(rows):
    """Metrics for one holding company from history() rows; None if no rows."""
    if not rows:
        return None
    byq = {}
    for r in rows:
        byq.setdefault(r["REPDTE"], []).append(r)
    qs = sorted(byq)
    last = byq[qs[-1]]
    S = lambda rs, k: sum(_f(r.get(k)) for r in rs)
    # weighted ratios: by loans for noncurrent, by revenue proxy (assets) for efficiency
    loans = S(last, "LNLSGR")
    out = {"fdic_last_quarter": qs[-1], "fdic_first_year": int(qs[0][:4]),
           "fdic_banks": len({r["CERT"] for r in last}), "fdic_assets": S(last, "ASSET") * 1000}
    out["noncurrent"] = (sum(_f(r.get("NCLNLSR")) * _f(r.get("LNLSGR")) for r in last) / loans / 100
                         if loans else None)
    cap = S(last, "RBCT1") + S(last, "LNATRES")
    cre = S(last, "LNRECONS") + S(last, "LNREMULT") + S(last, "LNRENROT")
    out["cre_to_capital"] = cre / cap if cap > 0 else None
    out["construction_to_capital"] = S(last, "LNRECONS") / cap if cap > 0 else None
    dep = S(last, "DEP")
    out["uninsured_share"] = S(last, "DEPUNINS") / dep if dep > 0 and S(last, "DEPUNINS") > 0 else None
    out["brokered_share"] = S(last, "BRO") / dep if dep > 0 else None
    eq = S(last, "EQ")
    unreal = (S(last, "SCAF") - S(last, "SCAA")) + (S(last, "SCHF") - S(last, "SCHA"))
    out["unrealized_to_equity"] = unreal / eq if eq > 0 and (S(last, "SCAA") or S(last, "SCHA")) else None
    assets = S(last, "ASSET")
    out["efficiency"] = (sum(_f(r.get("EEFFR")) * _f(r.get("ASSET")) for r in last) / assets / 100
                         if assets else None)
    out["nonint_dep_share"] = S(last, "DEPNI") / dep if dep > 0 and S(last, "DEPNI") > 0 else None
    q4 = [q for q in qs if q.endswith("1231")]
    if q4:
        y, prev = q4[-1], [q for q in q4[:-1] if int(q[:4]) == int(q4[-1][:4]) - 1]
        d1 = S(byq[y], "DEP")
        d0 = S(byq[prev[0]], "DEP") if prev else d1
        out["deposit_cost"] = S(byq[y], "EDEP") / ((d0 + d1) / 2) if d0 + d1 > 0 and S(byq[y], "EDEP") > 0 else None
    q3y = [q for q in qs if int(q[:4]) == int(qs[-1][:4]) - 3 and q[4:] == qs[-1][4:]]
    if q3y:
        old = byq[q3y[0]]
        l0 = S(old, "LNLSGR")
        out["loan_cagr_3y"] = (loans / l0) ** (1 / 3) - 1 if l0 > 0 and loans > 0 else None
        c0 = S(old, "LNRECONS") + S(old, "LNREMULT") + S(old, "LNRENROT")
        out["cre_growth_3y"] = cre / c0 - 1 if c0 > 0 else None
    # annual figures from Q4 (NTLNLS and NETINC are year-to-date)
    years = {}
    for q in qs:
        if q.endswith("1231"):
            rs = byq[q]
            ln, a = S(rs, "LNLSGR"), S(rs, "ASSET")
            years[int(q[:4])] = {"nco": S(rs, "NTLNLS") / ln if ln else None,
                                 "roa": S(rs, "NETINC") / a if a else None}
    nco = {y: v["nco"] for y, v in years.items() if v["nco"] is not None}
    roa = {y: v["roa"] for y, v in years.items() if v["roa"] is not None}
    crisis = range(2008, 2012)
    out["max_nco"] = max(nco.values()) if nco else None
    out["crisis_max_nco"] = max((nco[y] for y in crisis if y in nco), default=None)
    out["crisis_min_roa"] = min((roa[y] for y in crisis if y in roa), default=None)
    out["min_roa"] = min(roa.values()) if roa else None
    return out
