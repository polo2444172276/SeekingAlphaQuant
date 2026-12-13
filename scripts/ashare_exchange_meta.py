"""A-share listing / delisting dates, short-name history and ST periods from the two exchanges' websites.

Sources (HTTPS, about 2 requests per second per host, every raw response cached under SCRATCH/exch/):
  SZSE  https://www.szse.cn/api/report/ShowReport/data?SHOWTYPE=JSON&CATALOGID=<id>&TABKEY=<tab>&PAGENO=<n>
        1110       tab1 A-share list (board, code, A-share listing date), tab2 B-share list
        1793_ssgs  tab1 暂停上市 (suspended listing), tab2 终止上市 (delisted: listing date, delisting date)
        SSGSGMXX   tab2 简称变更 (every short-name change since 1994, incl. ST / *ST / 退 / N / C names
                   and delisted companies), queried with txtKsrq=1990-01-01&txtZzrq=<today>
  SSE   https://query.sse.com.cn/sseQuery/commonQuery.do  (Referer https://www.sse.com.cn/ required)
        sqlId=COMMON_SSE_CP_GPJCTPZ_GPLB_GP_L, STOCK_TYPE 1 main board / 8 STAR / 2 B shares,
        COMPANY_STATUS 2,4,5,7,8 listed (7 = 风险警示板, i.e. currently ST) and 3 delisted
        (LIST_DATE, DELIST_DATE, current name)
        https://query.sse.com.cn/security/stock/queryCompanyBulletinNew.do  (company announcements;
        SSE publishes no short-name history that we could find, see below)

SSE short-name / ST history. No SSE query for the short-name change history was found (www.sse.com.cn,
which names the sqlIds in its JS, is not reachable from here; ~300 guessed sqlIds of the
COMMON_SSE_CP_GPJCTPZ_GPLB_* / COMMON_SSE_ZQPZ_* / COMMON_SSE_XXPL_* families returned "result": null,
i.e. unknown; a valid sqlId returns a list, an invalid one null). So SSE ST periods are
rebuilt from announcements, per stock:
  (a) titles containing "ST": until about mid-2020 SSE prefixed each title with the security's short
      name at that time ("ST康美关于..."), so a title starting with ST / *ST / SST / S*ST dates an ST
      name. Later titles mostly carry the company's plain abbreviation, so (a) fades out after 2020.
  (b) titles containing 风险警示 / 特别处理 / 退市整理: the implement / revoke announcements
      ("实施退市风险警示", "撤销其他风险警示", "实行特别处理", ...). Announcements of a possible
      warning ("可能被实施", "风险提示", "进展", "申请撤销") do not change the state. The state changes on
      the first trading day after the announcement, or the second one if the title says the stock is
      suspended (暨停牌: one day of suspension, then trading under the new name).
  ST days = union of the event timeline (b) and the observed prefixed-title runs (a) (a run of titles
  with gaps under 180 days, from the first to the last title). Where an implement event has no revoke
  event, the period ends at the last ST-prefixed title, the delisting date, or is still open if SSE
  lists the stock as currently on the risk-warning board (status 7) or its name is ST now; failing
  all of these it ends at the next implement / revoke event or after 365 days (flagged
  end_inferred). SZSE dates are exact (official name history).

Usage (SA_SCRATCH = the scratch directory holding markets/{SHG,SHE}/eod; raw responses go to SA_SCRATCH/exch/)
  python scripts/ashare_exchange_meta.py fetch [--only szse|sse]   # network, cached
  python scripts/ashare_exchange_meta.py build                      # offline: CSVs + validation
Outputs data/ashare_meta/: listings.csv, name_changes.csv, st_periods.csv, validation.json, README_zh.md
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "ashare_meta"
SCRATCH = Path(os.environ.get("SA_SCRATCH", "scratch"))   # same convention as ashare_combo_backtest --scratch
CACHE = SCRATCH / "exch"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/124.0 Safari/537.36")
TODAY = dt.date.today().isoformat()
SZSE = "https://www.szse.cn/api/report/ShowReport/data"
SSE_Q = "https://query.sse.com.cn/sseQuery/commonQuery.do"
SSE_B = "https://query.sse.com.cn/security/stock/queryCompanyBulletinNew.do"
ST10_FROM = "2026-07-06"   # main-board risk-warning price limit 5% -> 10% (seen in the prices, see validation)
GAP = 0.55          # seconds between request starts to one host (~1.8 per second, several in flight)
WORKERS = 4
_last = {}
_lock = threading.Lock()


def _throttle(host):
    while True:
        with _lock:
            wait = GAP - (time.time() - _last.get(host, 0))
            if wait <= 0:
                _last[host] = time.time()
                return
        time.sleep(wait)


def get_json(url, params, referer, tag):
    """GET url?params, cached by (url, params) under CACHE/tag/; retries; returns parsed JSON."""
    q = urllib.parse.urlencode(params)
    key = hashlib.sha1(f"{url}?{q}".encode()).hexdigest()[:20]
    p = CACHE / tag / f"{key}.json"
    if p.exists():
        return json.loads(p.read_text())
    host = urllib.parse.urlparse(url).netloc
    for k in range(6):
        _throttle(host)
        try:
            req = urllib.request.Request(f"{url}?{q}&random={time.time() % 1:.6f}",
                                         headers={"User-Agent": UA, "Referer": referer,
                                                  "Accept": "application/json, text/javascript, */*"})
            txt = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
            d = json.loads(txt)
            if isinstance(d, dict) and d.get("success") == "false":
                raise ValueError(d.get("error"))
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps({"url": url, "params": params, "data": d}, ensure_ascii=False))
            return {"url": url, "params": params, "data": d}
        except Exception as e:  # noqa: BLE001
            print(f"  retry {k + 1} {tag} {params} {e}", flush=True)
            time.sleep(1 + k)
    raise RuntimeError(f"failed: {url} {params}")


# ------------------------------------------------------------------ SZSE
def szse_report(catalog, tab, extra=None):
    def page(n):
        prm = {"SHOWTYPE": "JSON", "CATALOGID": catalog, "TABKEY": tab, "PAGENO": n, **(extra or {})}
        d = get_json(SZSE, prm, "https://www.szse.cn/", "szse")["data"]
        return next(x for x in d if x["metadata"]["tabkey"] == tab)
    first = page(1)
    rows = list(first["data"])
    with ThreadPoolExecutor(WORKERS) as ex:
        for part in ex.map(page, range(2, first["metadata"]["pagecount"] + 1)):
            rows += part["data"]
    return rows


def fetch_szse():
    out = {"a_list": szse_report("1110", "tab1"), "b_list": szse_report("1110", "tab2"),
           "suspended": szse_report("1793_ssgs", "tab1"), "delisted": szse_report("1793_ssgs", "tab2"),
           "names": szse_report("SSGSGMXX", "tab2", {"txtKsrq": "1990-01-01", "txtZzrq": TODAY})}
    for k, v in out.items():
        print("szse", k, len(v), flush=True)
    return out


# ------------------------------------------------------------------ SSE
def sse_list(stock_type, status):
    rows, n, pages = [], 1, 1
    while n <= pages:
        prm = {"sqlId": "COMMON_SSE_CP_GPJCTPZ_GPLB_GP_L", "STOCK_TYPE": stock_type, "REG_PROVINCE": "",
               "CSRC_CODE": "", "STOCK_CODE": "", "COMPANY_STATUS": status, "type": "inParams",
               "isPagination": "true", "pageHelp.cacheSize": 1, "pageHelp.beginPage": n,
               "pageHelp.pageSize": 500, "pageHelp.pageNo": n, "pageHelp.endPage": n}
        ph = get_json(SSE_Q, prm, "https://www.sse.com.cn/", "sse_list")["data"]["pageHelp"]
        pages = ph["pageCount"] or 0
        rows += ph["data"] or []
        n += 1
    return rows


def sse_bulletins(code, title, start="1990-01-01", end=None):
    rows, n, pages = [], 1, 1
    while n <= pages:
        prm = {"isPagination": "true", "pageHelp.pageSize": 100, "pageHelp.pageNo": n, "pageHelp.beginPage": n,
               "pageHelp.cacheSize": 1, "pageHelp.endPage": n, "START_DATE": start, "END_DATE": end or TODAY,
               "SECURITY_CODE": code, "TITLE": title, "BULLETIN_TYPE": "", "stockType": ""}
        ph = get_json(SSE_B, prm, "https://www.sse.com.cn/", "sse_bull")["data"]["pageHelp"]
        pages = ph["pageCount"] or 0
        for g in ph["data"] or []:
            for r in (g if isinstance(g, list) else [g]):
                rows.append({"date": r["SSEDATE"][:10], "code": r["SECURITY_CODE"], "title": r["TITLE"],
                             "url": r.get("URL")})
        n += 1
    return rows


def eodhd_codes(ex):
    import duckdb
    f = str(SCRATCH / "markets" / ex / "eod" / "*.parquet")
    s = duckdb.sql(f"select distinct symbol from read_parquet('{f}')").df()["symbol"]
    pat = r"^(60[0-5]\d{3}|68[89]\d{3})\.SHG$" if ex == "SHG" else r"^(00[0-3]\d{3}|30[01]\d{3})\.SHE$"
    return sorted(x[:6] for x in s if re.match(pat, x))


def fetch_sse():
    lists = {}
    for t, lab in (("1", "main"), ("8", "star"), ("2", "b")):
        lists[f"{lab}_listed"] = sse_list(t, "2,4,5,7,8")
        lists[f"{lab}_delisted"] = sse_list(t, "3")
        print("sse", lab, len(lists[f"{lab}_listed"]), len(lists[f"{lab}_delisted"]), flush=True)
    codes = sorted({r["A_STOCK_CODE"] for k, v in lists.items() if not k.startswith("b_") for r in v
                    if re.match(r"^\d{6}$", r.get("A_STOCK_CODE") or "")} | set(eodhd_codes("SHG")))
    def one(c):
        st = sse_bulletins(c, "ST")
        rw = sse_bulletins(c, "风险警示")
        rows = st + rw
        if st or rw:
            rows += sse_bulletins(c, "特别处理") + sse_bulletins(c, "退市整理")
        return c, rows
    bull = {}
    with ThreadPoolExecutor(WORKERS) as ex:
        for i, (c, rows) in enumerate(ex.map(one, codes)):
            bull[c] = rows
            if i % 100 == 0:
                print(f"sse bulletins {i}/{len(codes)} {c} {len(rows)}", flush=True)
    return lists, bull


def fetch_sse_s(lists):
    """Titles containing "S" 2006-09 .. 2014 (later where still S at the end of 2014) for SSE A shares listed before 2006-10-09: the "S" prefix of
    companies that had not finished the share-structure reform (5% price limit from 2006-10-09)."""
    codes = sorted({r["A_STOCK_CODE"] for k, v in lists.items() if not k.startswith("b_") for r in v
                    if re.match(r"^\d{6}$", r.get("A_STOCK_CODE") or "") and ymd(r.get("LIST_DATE")) < "2006-10-09"
                    and (ymd(r.get("DELIST_DATE")) or "9999") >= "2006-10-09"})
    out = {}
    with ThreadPoolExecutor(WORKERS) as ex:
        for i, (c, rows) in enumerate(ex.map(lambda c: (c, sse_bulletins(c, "S", "2006-09-01", "2014-12-31")), codes)):
            out[c] = rows
            if i % 100 == 0:
                print(f"sse S titles {i}/{len(codes)}", flush=True)
    for c, rows in out.items():     # still "S" at the end of 2014: follow to today
        if any(is_s(r["title"]) and r["date"] >= "2014-07-01" for r in rows):
            out[c] = rows + sse_bulletins(c, "S", "2015-01-01", TODAY)
    return out


# ------------------------------------------------------------------ build: names -> ST classes
def norm(name):
    n = re.sub(r"<[^>]+>", "", str(name or ""))
    n = n.translate(str.maketrans("＊ＳＴＰＡＢ", "*STPAB")).replace(" ", "").replace("　", "")
    return n.strip()


def st_class(name):
    """ST class of a short name: '*ST', 'ST', 'PT' (特别转让 1999-2002), '退市整理' (a name with 退), or None.
    A bare 'S' (share reform not yet done) or 'G' (done, 2005-06) prefix is not ST; 'SST' / 'S*ST' / 'GST' are."""
    n = norm(name).upper()
    if re.match(r"^[SG]?\*ST", n):
        return "*ST"
    if re.match(r"^[SG]?ST", n):
        return "ST"
    if n.startswith("PT"):
        return "PT"
    if "退" in n:
        return "退市整理"
    return None


def board_of(code):
    if code[:3] in ("688", "689"):
        return "STAR"
    if code[:3] in ("300", "301"):
        return "ChiNext"
    if code[:3] in ("900", "200", "201"):
        return "B"
    return "main"


def ymd(s):
    s = str(s or "").strip()
    if re.match(r"^\d{8}$", s):
        return f"{s[:4]}-{s[4:6]}-{s[6:]}"
    return s[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", s) else ""


def listings_frame(szse, sse):
    import pandas as pd
    rows = []
    for r in szse["a_list"]:
        rows.append({"code": r["agdm"], "exchange": "SZSE", "name": norm(r["agjc"]),
                     "board": {"主板": "main", "创业板": "ChiNext"}.get(r["bk"], board_of(r["agdm"])),
                     "list_date": ymd(r["agssrq"]), "delist_date": "", "status": "listed"})
    for r in szse["b_list"]:
        c = r.get("bgdm") or r.get("zqdm")
        if c:
            rows.append({"code": c, "exchange": "SZSE", "name": norm(r.get("bgjc") or r.get("zqjc")), "board": "B",
                         "list_date": ymd(r.get("bgssrq") or r.get("ssrq")), "delist_date": "", "status": "listed"})
    for r in szse["suspended"]:
        rows.append({"code": r["zqdm"], "exchange": "SZSE", "name": norm(r["zqjc"]), "board": board_of(r["zqdm"]),
                     "list_date": ymd(r.get("ssrq")), "delist_date": "", "status": "suspended"})
    for r in szse["delisted"]:
        rows.append({"code": r["zqdm"], "exchange": "SZSE", "name": norm(r["zqjc"]), "board": board_of(r["zqdm"]),
                     "list_date": ymd(r.get("ssrq")), "delist_date": ymd(r.get("zzrq")), "status": "delisted"})
    for k, v in sse["lists"].items():
        b = {"main": "main", "star": "STAR", "b": "B"}[k.split("_")[0]]
        for r in v:
            code = r["B_STOCK_CODE"] if b == "B" else r["A_STOCK_CODE"]
            if not re.match(r"^\d{6}$", code or ""):
                continue
            name = r["SEC_NAME_CN"] if r.get("SEC_NAME_CN") not in (None, "-") else r.get("COMPANY_ABBR")
            st = {"3": "delisted", "7": "listed_risk_warning"}.get(r.get("STATE_CODE"), "listed")
            rows.append({"code": code, "exchange": "SSE", "name": norm(name), "board": b,
                         "list_date": ymd(r.get("LIST_DATE")), "delist_date": ymd(r.get("DELIST_DATE")), "status": st})
    L = pd.DataFrame(rows)
    # a code relisted after delisting keeps both rows; otherwise prefer the listed row
    L["_o"] = L["status"].map({"listed": 0, "listed_risk_warning": 0, "suspended": 1, "delisted": 2})
    L = L.sort_values(["exchange", "code", "_o"]).drop_duplicates(["exchange", "code", "list_date"]).drop(columns="_o")
    return L.reset_index(drop=True)


def szse_names(szse):
    import pandas as pd
    N = pd.DataFrame([{"code": r["zqdm"], "change_date": r["bgrq"], "old_name": norm(r["bgqzqjc"]),
                       "new_name": norm(r["bghzqjc"]), "source": "szse_SSGSGMXX"} for r in szse["names"]])
    return N.drop_duplicates().sort_values(["code", "change_date"]).reset_index(drop=True)


def runs_to_periods(code, exch, days, labels, source, flags=None):
    """days: sorted list of ISO dates where the label starts; labels: label from that date on (None = normal)."""
    out = []
    cur, start, fl = None, None, ""
    for d, lab, f in zip(days + [None], labels + [None], (flags or [""] * len(days)) + [""]):
        if lab != cur or d is None:
            if cur is not None:
                out.append({"code": code, "exchange": exch, "st_type": cur, "start_date": start,
                            "end_date": (prev_day(d) if d and d != "OPEN" else ""), "source": source, "flag": fl})
            cur, start, fl = lab, d, f
    return out


def prev_day(d):
    return (dt.date.fromisoformat(d) - dt.timedelta(days=1)).isoformat()


def szse_st(N, L):
    out = []
    Ld = L[L["exchange"] == "SZSE"].set_index("code")
    for code, g in N.groupby("code"):
        g = g.sort_values("change_date", kind="stable")
        days, labs, flags = [], [], []
        first_old = st_class(g.iloc[0]["old_name"])
        if first_old:
            ld = Ld["list_date"].get(code, "")
            ld = ld.iloc[0] if hasattr(ld, "iloc") else ld
            days.append(ld or "1990-01-01")
            labs.append(first_old)
            flags.append("start_before_name_history")
        for _, r in g.iterrows():
            days.append(r["change_date"])
            labs.append(st_class(r["new_name"]))
            flags.append("")
        dl = Ld["delist_date"].get(code, "")
        dl = dl.iloc[0] if hasattr(dl, "iloc") else dl
        if dl and labs and labs[-1] is not None:
            days.append((dt.date.fromisoformat(dl) + dt.timedelta(days=1)).isoformat())
            labs.append(None)
            flags.append("")
        out += runs_to_periods(code, "SZSE", days, labs, "szse_name_history", flags)
    # current ST names that never appear in the change history (should not happen)
    have = {p["code"] for p in out}
    for _, r in Ld.reset_index().iterrows():
        c = st_class(r["name"])
        if c and r["code"] not in have and r["status"] != "delisted" and r["board"] != "B":
            out.append({"code": r["code"], "exchange": "SZSE", "st_type": c, "start_date": r["list_date"],
                        "end_date": "", "source": "szse_current_name", "flag": "start_unknown"})
    return out


SKIP = re.compile(r"可能|风险提示|进展|申请|问询|回复|意见|核查|说明|预计|自查|报告|摘要|决议|会议|通知|独立董事|律师|"
                  r"保荐|监管|关注函|工作函|补充|更正|致歉|澄清")


def event_class(t):
    """State after an SSE risk-warning announcement, or 'skip'."""
    t = norm(t)
    if SKIP.search(t):
        return "skip"
    if "撤销" in t:
        if re.search(r"继续.{0,6}(实施|实行).{0,8}退市风险警示", t):
            return "*ST"
        if re.search(r"(并|暨|及|同时|继续).{0,6}(实施|实行).{0,4}(其他|其它)(风险警示|特别处理)|变更为(其他|其它)风险警示", t):
            return "ST"
        if re.search(r"撤销.{0,6}(风险警示|特别处理)", t):
            return None
        return "skip"
    if "退市整理" in t:
        return "退市整理"
    if re.search(r"变更为(其他|其它)风险警示", t):
        return "ST"
    if re.search(r"退市风险警示", t) and re.search(r"实施|实行|继续", t):
        return "*ST"
    if re.search(r"(实施|实行|继续)(其他|其它)?(风险警示|特别处理)|(其他|其它)(风险警示|特别处理)", t):
        return "ST"
    return "skip"


PREFIX = re.compile(r"^([SG]?\*?ST)")


def sse_st(bull, L, cal):
    """Rebuild SSE ST periods from announcements. cal: sorted list of trading days (ISO)."""
    import bisect
    import numpy as np
    out, names, diag = [], [], {"codes_with_events": 0, "codes_with_prefix": 0, "open_no_end": 0}
    Ls = L[(L["exchange"] == "SSE") & (L["board"] != "B")].drop_duplicates("code", keep="first").set_index("code")
    base = dt.date(1990, 1, 1)

    def di(d):
        return (dt.date.fromisoformat(d) - base).days

    def iso(k):
        return (base + dt.timedelta(days=int(k))).isoformat()

    def next_trading(d):
        j = bisect.bisect_right(cal, d)
        return cal[j] if j < len(cal) else (dt.date.fromisoformat(d) + dt.timedelta(days=1)).isoformat()

    end_all = di(TODAY)
    for code, rows in bull.items():
        if not rows:
            continue
        seen, R = set(), []
        for r in sorted(rows, key=lambda x: (x["date"], x["title"])):
            k = (r["date"], r["title"])
            if k not in seen:
                seen.add(k)
                R.append(r)
        info = Ls.loc[code] if code in Ls.index else None
        delist = info["delist_date"] if info is not None else ""
        cur_st = info is not None and (info["status"] == "listed_risk_warning" or st_class(info["name"]) in ("ST", "*ST"))
        # (a) prefixed titles
        obs = []
        for r in R:
            t = norm(r["title"]).upper()
            m = PREFIX.match(t)
            if m:
                obs.append((r["date"], "*ST" if "*" in m.group(1) else "ST", norm(r["title"])))
        # (b) events
        # effective on the next trading day; announcements "...暨停牌" mean one day of suspension first
        ev = [(next_trading(next_trading(r["date"])) if "停牌" in r["title"] else next_trading(r["date"]),
               event_class(r["title"]), r["date"], r["title"]) for r in R]
        ev = [e for e in ev if e[1] != "skip"]
        if not obs and not ev:
            continue
        diag["codes_with_events"] += bool(ev)
        diag["codes_with_prefix"] += bool(obs)
        lab = np.full(end_all + 2, None, object)
        src = np.full(end_all + 2, "", object)
        # event timeline
        for i, (d, c, _, _) in enumerate(ev):
            if c is None:
                continue
            a = di(d)
            nxt = [e for e in ev[i + 1:] if di(e[0]) > a]
            if nxt:
                b = di(nxt[0][0])
                fl = ""
            elif delist:
                b = di(delist) + 1
                fl = ""
            elif cur_st:
                b = end_all + 1
                fl = ""
            else:
                later = [o for o in obs if o[0] >= d]
                b = (di(later[-1][0]) + 1) if later else a + 365
                fl = "" if later else "end_inferred"
                diag["open_no_end"] += not later
            lab[a:b] = c
            src[a:b] = "event" + ("|" + fl if fl else "")
        # prefixed-title runs (gaps < 180 days) override the type inside the run
        if obs:
            od = [di(o[0]) for o in obs]
            revoke = sorted(di(e[0]) for e in ev if e[1] is None)
            for j in range(len(obs)):
                a = od[j]
                b = od[j + 1] if j + 1 < len(obs) and od[j + 1] - a < 180 else a + 1
                rv = [x for x in revoke if a < x < b]      # never fill across a revoke announcement
                b = rv[0] if rv else b
                for k in range(a, b):
                    if lab[k] is None or lab[k] in ("ST", "*ST"):
                        lab[k] = obs[j][1]
                        src[k] = "title" if not src[k] else (src[k] if src[k].startswith("title") else "title+event")
        # current ST with no open period: start at the last implement event if any
        if cur_st and lab[end_all] is None:
            imp = [e for e in ev if e[1] in ("ST", "*ST")]
            if imp:
                a = di(imp[-1][0])
                lab[a:end_all + 1] = imp[-1][1]
                src[a:end_all + 1] = "event|current"
        # periods
        nz = np.flatnonzero(lab != None)  # noqa: E711
        if not len(nz):
            continue
        k = nz[0]
        while k <= nz[-1]:
            if lab[k] is None:
                k += 1
                continue
            j = k
            while j + 1 < len(lab) and lab[j + 1] == lab[k]:
                j += 1
            srcs = set(src[k:j + 1])
            out.append({"code": code, "exchange": "SSE", "st_type": lab[k], "start_date": iso(k),
                        "end_date": "" if j >= end_all else iso(j),
                        "source": "sse_announcements:" + "+".join(sorted({s.split("|")[0] for s in srcs})),
                        "flag": ";".join(sorted({s.split("|")[1] for s in srcs if "|" in s}))})
            k = j + 1
        # reconstructed name changes: first title under each new prefix name (names seen in >= 3 titles and
        # >= 10% of the stock's prefixed titles, to drop parsing noise like "ST康美说明")
        cand = [prefix_name(t) for _, _, t in obs]
        cnt = {}
        for nm in cand:
            if nm:
                cnt[nm] = cnt.get(nm, 0) + 1
        ok = {nm for nm, k in cnt.items() if k >= 3 and k >= 0.1 * len(obs)}
        prev = None
        for (d, c, t), nm in zip(obs, cand):
            if nm in ok and nm != prev:
                names.append({"code": code, "change_date": d, "old_name": prev or "", "new_name": nm,
                              "source": "sse_announcement_title (first title under the name; approximate)"})
                prev = nm
    return out, names, diag


def prefix_name(t):
    m = PREFIX.match(t.upper())
    if not m:
        return None
    rest = t[len(m.group(1)):]
    m2 = re.match(r"^([一-鿿A-Za-z０-９Ａ-Ｚ]{2,4}?)(?=关于|第|[12]\d{3}|董事|监事|股东|公告|重大|澄清|临时|年|半年|"
                  r"季|独立|撤销|申请|股票|公司|对外|日常|关联|控股|业绩|会计|募集|非公开|重组|诉讼|担保|停牌|复牌|$)", rest)
    return (t[:len(m.group(1))] + m2.group(1)) if m2 else None


S_FROM = "2006-10-09"      # names of companies without a finished share reform get an "S" prefix, 5% price limit


def is_s(name):
    return bool(re.match(r"^[S](?!T)", norm(name).upper()))


def share_reform_periods(NZ, sse_s, L):
    """'S' (share reform not finished) periods: SZSE from the name history, SSE from announcement titles
    starting with S (runs with gaps < 180 days, first to last title; approximate)."""
    out = []
    Ld = L[L["exchange"] == "SZSE"].drop_duplicates("code").set_index("code")
    for code, g in NZ.groupby("code"):
        g = g.sort_values("change_date", kind="stable")
        days = list(g["change_date"])
        labs = ["S" if is_s(n) else None for n in g["new_name"]]
        dl = Ld["delist_date"].get(code, "")
        if dl and labs and labs[-1]:
            days.append((dt.date.fromisoformat(dl) + dt.timedelta(days=1)).isoformat())
            labs.append(None)
        for p in runs_to_periods(code, "SZSE", days, labs, "szse_name_history"):
            out.append({k: p[k] for k in ("code", "exchange", "start_date", "end_date", "source")})
    for code, rows in (sse_s or {}).items():
        ds = sorted({r["date"] for r in rows if is_s(r["title"]) and r["date"] >= S_FROM})
        if not ds:
            continue
        a = prev = ds[0]
        for d in ds[1:] + [None]:
            if d is None or (dt.date.fromisoformat(d) - dt.date.fromisoformat(prev)).days >= 180:
                out.append({"code": code, "exchange": "SSE", "start_date": max(a, S_FROM), "end_date": prev,
                            "source": "sse_announcement_titles (first to last S-prefixed title; approximate)"})
                a = d
            prev = d or prev
    return pd_frame(out)


def pd_frame(rows):
    import pandas as pd
    return pd.DataFrame(rows, columns=["code", "exchange", "start_date", "end_date", "source"])


# ------------------------------------------------------------------ build: validation against EODHD
def eodhd_daily():
    """Main-board A-share EODHD rows since 2003-06 with the price-inferred 5% regime of
    scripts/ashare_combo_backtest.py (last 60 rows: >= 2 closes at high/low with a 4.85-5.15% move and
    no move above 5.15%) and a per-day 5% limit close flag."""
    import duckdb
    import numpy as np
    files = [str(SCRATCH / "markets" / ex / "eod" / "*.parquet") for ex in ("SHG", "SHE")]
    df = duckdb.connect().execute(f"""select symbol, date, high, low, close, adjusted_close adj, volume
        from read_parquet({files}) where close > 0 and adjusted_close > 0""").df()
    df = df[df["symbol"].str.match(r"^(60[0-5]\d{3}|68[89]\d{3})\.SHG$|^(00[0-3]\d{3}|30[01]\d{3})\.SHE$")]
    df = df.sort_values(["symbol", "date"]).drop_duplicates(["symbol", "date"], keep="last").reset_index(drop=True)
    first = df.groupby("symbol")["date"].min()
    last = df.groupby("symbol")["date"].max()
    df = df[df["date"] >= "2003-06-01"].copy()
    df["ret"] = df["adj"] / df.groupby("symbol")["adj"].shift(1) - 1
    c3 = df["symbol"].str[:3]
    main = ~c3.isin(["688", "689", "300", "301"])
    ar = df["ret"].abs()
    hit5 = main & ar.between(0.0485, 0.0515) & ((df["close"] >= df["high"] - 1e-6) | (df["close"] <= df["low"] + 1e-6))
    df["hit5"] = hit5
    df["hit10"] = main & ar.between(0.0970, 0.1030) & ((df["close"] >= df["high"] - 1e-6) | (df["close"] <= df["low"] + 1e-6))
    df["_h5"] = hit5.astype(float)
    df["_ar"] = ar.fillna(0)
    g = df.groupby("symbol")
    mx = g["_ar"].transform(lambda x: x.rolling(60, min_periods=20).max())
    h5 = g["_h5"].transform(lambda x: x.rolling(60, min_periods=20).sum())
    df["st_inf"] = main & (mx <= 0.0515) & (h5 >= 2)
    df["main"] = main
    df["code"] = df["symbol"].str[:6]
    df["exchange"] = np.where(df["symbol"].str.endswith(".SHG"), "SSE", "SZSE")
    return df[["symbol", "code", "exchange", "date", "ret", "hit5", "hit10", "st_inf", "main", "volume"]], first, last


def build(szse, sse, sse_s=None):
    import numpy as np
    import pandas as pd
    OUT.mkdir(parents=True, exist_ok=True)
    L = listings_frame(szse, sse)
    NZ = szse_names(szse)
    D, first, last = eodhd_daily()
    cal = sorted({d.isoformat()[:10] for d in pd.to_datetime(D["date"]).dt.date.unique()})
    ST = szse_st(NZ, L)
    st_sse, NS, diag = sse_st(sse["bulletins"], L, cal)
    ST += st_sse
    STf = pd.DataFrame(ST).sort_values(["exchange", "code", "start_date"]).reset_index(drop=True)
    N = pd.concat([NZ, pd.DataFrame(NS)], ignore_index=True)
    N.insert(1, "exchange", np.where(N["source"].str.startswith("szse"), "SZSE", "SSE"))
    L.to_csv(OUT / "listings.csv", index=False)
    N.to_csv(OUT / "name_changes.csv", index=False)
    STf.to_csv(OUT / "st_periods.csv", index=False)
    SR = share_reform_periods(NZ, sse_s, L)
    SR.to_csv(OUT / "share_reform_periods.csv", index=False)
    print(f"listings {len(L)}, name changes {len(N)}, st periods {len(STf)} ({diag})", flush=True)
    V = validate(L, NZ, STf, D, first, last, sse, SR)
    V["sse_diag"] = diag
    (OUT / "validation.json").write_text(json.dumps(V, ensure_ascii=False, indent=1, default=str))
    readme(V, L, N, STf)


def st_day_mask(STf, D):
    """Boolean per EODHD row: inside a listed ST / *ST period (not PT / 退市整理)."""
    import numpy as np
    import pandas as pd
    m = np.zeros(len(D), bool)
    idx = pd.Series(np.arange(len(D))).groupby((D["exchange"] + D["code"]).values).indices
    dates = D["date"].values.astype("datetime64[D]")
    for _, p in STf[STf["st_type"].isin(["ST", "*ST"])].iterrows():
        rows = idx.get(p["exchange"] + p["code"])
        if rows is None or not len(rows):
            continue
        a = np.datetime64(p["start_date"])
        b = np.datetime64(p["end_date"]) if p["end_date"] else np.datetime64(TODAY)
        sel = rows[(dates[rows] >= a) & (dates[rows] <= b)]
        m[sel] = True
    return m


def validate(L, NZ, STf, D, first, last, sse, SR):
    import numpy as np
    import pandas as pd
    V = {}
    # coverage of EODHD symbols
    sy = pd.Series(sorted(set(first.index)))
    ex = np.where(sy.str.endswith(".SHG"), "SSE", "SZSE")
    keys = set(L["exchange"] + L["code"])
    hit = np.array([e + s[:6] in keys for e, s in zip(ex, sy)])
    V["eodhd_symbols"] = int(len(sy))
    V["eodhd_matched"] = int(hit.sum())
    V["eodhd_matched_share"] = float(hit.mean())
    V["eodhd_unmatched"] = list(sy[~hit])[:50]
    for e in ("SSE", "SZSE"):
        V[f"eodhd_matched_share_{e}"] = float(hit[ex == e].mean())
    V["name_history_first_date_szse"] = str(NZ["change_date"].min())
    V["n_listings"] = {f"{e}/{b}/{s_}": int(n) for (e, b, s_), n in L.groupby(["exchange", "board", "status"]).size().items()}
    # listing date vs first EODHD date
    Lm = L[L["board"] != "B"].copy()
    Lm["symbol"] = Lm["code"] + np.where(Lm["exchange"] == "SSE", ".SHG", ".SHE")
    Lm["eod_first"] = Lm["symbol"].map(first).astype(str).str[:10]
    Lm["eod_last"] = Lm["symbol"].map(last).astype(str).str[:10]
    x = Lm[(Lm["eod_first"] != "NaT") & (Lm["eod_first"] != "nan") & (Lm["list_date"] != "")]
    dd = (pd.to_datetime(x["eod_first"]) - pd.to_datetime(x["list_date"])).dt.days
    V["list_vs_first_eod"] = {}
    for lab, mask in (("all", dd.index == dd.index), ("listed_2005_on", x["list_date"] >= "2005"),
                      ("listed_2010_on", x["list_date"] >= "2010")):
        d_ = dd[mask]
        V["list_vs_first_eod"][lab] = {"n": int(len(d_)), "same_day": float((d_ == 0).mean()),
                                       "within_7d": float((d_.abs() <= 7).mean()),
                                       "within_31d": float((d_.abs() <= 31).mean()),
                                       "eod_later_gt_365d": float((d_ > 365).mean()),
                                       "eod_earlier": float((d_ < 0).mean()), "median_days": float(d_.median())}
    V["first_eod_date_min"] = str(first.min())[:10]
    big = x.assign(diff=dd)[(dd.abs() > 31) & (x["list_date"] >= "2005")]
    V["list_vs_first_eod_examples"] = big[["symbol", "name", "list_date", "eod_first", "diff"]].head(15).to_dict("records")
    # delisting dates vs last EODHD date
    y = Lm[(Lm["delist_date"] != "")]
    V["delisted_in_exchange_lists"] = int(len(y))
    y_in = y[(y["eod_last"] != "NaT") & (y["eod_last"] != "nan")]
    V["delisted_in_eodhd"] = int(len(y_in))
    gap = (pd.to_datetime(y_in["delist_date"]) - pd.to_datetime(y_in["eod_last"])).dt.days
    V["delist_minus_last_eod_days"] = {"median": float(gap.median()) if len(gap) else None,
                                       "within_31d": float((gap.abs() <= 31).mean()) if len(gap) else None}
    V["delisted_by_year_exchange"] = y["delist_date"].str[:4].value_counts().sort_index().to_dict()
    V["delisted_by_year_in_eodhd"] = y_in["delist_date"].str[:4].value_counts().sort_index().to_dict()
    # ST periods vs the price-inferred 5% regime (main board, from 2004, before the 2026-07-06 move to 10%:
    # from that day 5% limit closes of listed ST stocks vanish and 10% ones appear, see ST10_FROM)
    D = D.copy()
    D["st_x"] = st_day_mask(STf, D)
    D["s_x"] = st_day_mask(SR.assign(st_type="ST"), D)
    W = D[D["main"] & (D["date"] >= "2004-01-01") & (D["date"] < ST10_FROM) & (D["volume"] > 0)]
    STm = STf[STf["st_type"].isin(["ST", "*ST"])]
    per = []
    Wg = {k: g for k, g in W.groupby(W["exchange"] + W["code"])}
    for _, p in STm.iterrows():
        g = Wg.get(p["exchange"] + p["code"])
        if g is None:
            continue
        b = p["end_date"] or TODAY
        s = g[(g["date"] >= p["start_date"]) & (g["date"] <= b)]
        if len(s) < 10:
            continue
        per.append({"exchange": p["exchange"], "n_days": len(s), "hit5": int(s["hit5"].sum()),
                    "inf_days": int(s["st_inf"].sum()), "max_move": float(s["ret"].abs().max())})
    per = pd.DataFrame(per)
    V["st_vs_inferred"] = {}
    for e in ("SSE", "SZSE", "all"):
        q = per if e == "all" else per[per["exchange"] == e]
        w = W if e == "all" else W[W["exchange"] == e]
        inf = w["st_inf"]
        V["st_vs_inferred"][e] = {
            "periods_main_board_ge10_days": int(len(q)),
            "share_periods_with_5pct_limit_close": float((q["hit5"] > 0).mean()),
            "share_periods_inferred_st_any_day": float((q["inf_days"] > 0).mean()),
            "share_periods_max_move_le_5_15pct": float((q["max_move"] <= 0.0515).mean()),
            "listed_st_days": int(w["st_x"].sum()),
            "inferred_st_days": int(inf.sum()),
            "inferred_st_days_outside_listed": int((inf & ~w["st_x"]).sum()),
            "inferred_st_days_outside_listed_st_and_s": int((inf & ~w["st_x"] & ~w["s_x"]).sum()),
            "share_inferred_outside_listed": float((inf & ~w["st_x"]).sum() / max(inf.sum(), 1)),
            "share_listed_days_flagged_by_inference": float((inf & w["st_x"]).sum() / max(w["st_x"].sum(), 1)),
            "moves_gt_5_15pct_on_listed_st_days": int((w["st_x"] & (w["ret"].abs() > 0.0515)).sum()),
        }
    # main-board ST limit 10% from ST10_FROM
    for lab, lo, hi in (("year_before_" + ST10_FROM, "2025-07-06", ST10_FROM), ("from_" + ST10_FROM, ST10_FROM, "2099")):
        A = D[D["main"] & (D["date"] >= lo) & (D["date"] < hi) & D["st_x"] & (D["volume"] > 0)]
        V[lab] = {"listed_st_days": int(len(A)), "moves_gt_5_15pct": int((A["ret"].abs() > 0.0515).sum()),
                  "limit5_close_days": int(A["hit5"].sum()), "limit10_close_days": int(A["hit10"].sum())}
    # famous cases
    V["cases"] = {}
    for code in ("300104", "002450", "600518", "002069"):
        V["cases"][code] = {"listing": L[L["code"] == code].to_dict("records"),
                            "st_periods": STf[STf["code"] == code].to_dict("records"),
                            "name_changes": NZ[NZ["code"] == code].to_dict("records")}
    return V


def readme(V, L, N, STf):
    sv = V["st_vs_inferred"]
    lv = V["list_vs_first_eod"]
    cases = []
    for code, c in V["cases"].items():
        nm = c["listing"][0]["name"] if c["listing"] else code
        ps = "; ".join(f"{p['st_type']} {p['start_date']} 至 {p['end_date'] or '今'}" for p in c["st_periods"]) or "无"
        dl = c["listing"][0]["delist_date"] if c["listing"] else ""
        cases.append(f"- {code} {nm}:上市 {c['listing'][0]['list_date'] if c['listing'] else '?'}"
                     f"{',退市 ' + dl if dl else ''};ST 区间:{ps}")
    n_st = ", ".join(f"{e} {t} {n}" for (e, t), n in STf.groupby(["exchange", "st_type"]).size().items())
    txt = f"""# A 股上市/退市日期、简称变更和 ST 区间(交易所官网数据)

由 `scripts/ashare_exchange_meta.py` 生成,运行日期 {TODAY}。原始响应缓存在 scratch 的 `exch/` 目录,不写 Supabase。

## 文件

- `listings.csv`:code, exchange, name(当前或退市时简称), board(main / ChiNext / STAR / B), list_date, delist_date,
  status(listed / listed_risk_warning / delisted / suspended)。共 {len(L)} 行。
- `name_changes.csv`:code, exchange, change_date, old_name, new_name, source。深市来自深交所「简称变更」(精确);沪市是根据公告标题前缀重建的(近似,见下)。共 {len(N)} 行。
- `st_periods.csv`:code, exchange, st_type(ST / *ST / PT / 退市整理), start_date, end_date(空 = 至今), source, flag。
  按交易所和类型计数:{n_st}。
- `share_reform_periods.csv`:code, exchange, start_date, end_date, source。2006-10-09 起没完成股权分置改革的公司简称前加「S」,
  涨跌幅也是 5%,但**不是 ST**。深市来自简称历史,沪市来自 2006-2014 年以 S 开头的公告标题(近似)。回测只把它用于 5% 涨跌停判断。
- `validation.json`:下面所有核对数字。

## 数据来源

- 深交所 `www.szse.cn/api/report/ShowReport/data`:`CATALOGID=1110`(A 股 / B 股列表,含上市日期)、`1793_ssgs`
  (暂停上市 / 终止上市,含上市和终止上市日期)、`SSGSGMXX` tab2(简称变更,最早 {V['name_history_first_date_szse']},含已退市公司)。
- 上交所 `query.sse.com.cn/sseQuery/commonQuery.do?sqlId=COMMON_SSE_CP_GPJCTPZ_GPLB_GP_L`(主板 `STOCK_TYPE=1`、科创板 `8`、
  B 股 `2`;`COMPANY_STATUS=2,4,5,7,8` 在市,`7` = 风险警示板,`3` = 终止上市),给出上市日期、退市日期。
- 上交所没有找到简称变更历史的接口(www.sse.com.cn 不能访问,按已知命名规律猜了约 300 个 sqlId,都返回 `result: null` 即不存在)。沪市 ST 区间用公司公告
  `query.sse.com.cn/security/stock/queryCompanyBulletinNew.do` 重建:标题含「ST」的公告(约 2020 年中以前,标题以当时的
  证券简称开头,如「ST康美关于……」)和标题含「风险警示 / 特别处理 / 退市整理」的实施 / 撤销公告(生效日按公告后下一个交易日)。

## 覆盖率

- EODHD 沪深 A 股代码 {V['eodhd_symbols']} 个,能在交易所列表里找到的 {V['eodhd_matched']} 个({V['eodhd_matched_share']:.1%};
  沪 {V['eodhd_matched_share_SSE']:.1%},深 {V['eodhd_matched_share_SZSE']:.1%})。
- 简称历史:深市从 {V['name_history_first_date_szse']} 起;沪市公告最早约 1999-2000 年,标题带简称前缀的到约 2020 年中。
- 交易所终止上市列表里的 A 股 {V['delisted_in_exchange_lists']} 家,EODHD 都有价格(按代码匹配)。退市日期与 EODHD 最后一个交易日:
  中位数相差 {V['delist_minus_last_eod_days']['median']:.0f} 天,31 天以内 {V['delist_minus_last_eod_days']['within_31d']:.0%}
  (其余多是退市前长期停牌)。按退市年份:{V['delisted_by_year_exchange']}。

## 核对

- **上市日期 vs EODHD 第一个交易日**(2005 年后上市 {lv['listed_2005_on']['n']} 家):同一天 {lv['listed_2005_on']['same_day']:.1%},
  7 天以内 {lv['listed_2005_on']['within_7d']:.1%},31 天以内 {lv['listed_2005_on']['within_31d']:.1%},
  EODHD 晚一年以上 {lv['listed_2005_on']['eod_later_gt_365d']:.1%}。全部:同一天 {lv['all']['same_day']:.1%},EODHD 最早的数据是
  {V['first_eod_date_min']},所以老股票的「第一个交易日」远晚于上市日。
- **ST 区间 vs 价格推断的 5% 涨跌停制度**(主板、2004-01 至 2026-07-03、交易日 >= 10 天的区间):
  - 深市 {sv['SZSE']['periods_main_board_ge10_days']} 个区间,{sv['SZSE']['share_periods_with_5pct_limit_close']:.1%} 出现过 5% 涨跌停收盘,
    {sv['SZSE']['share_periods_max_move_le_5_15pct']:.1%} 期间没有超过 5.15% 的涨跌;
    推断为 ST 的 {sv['SZSE']['inferred_st_days']} 个股票日里,{sv['SZSE']['inferred_st_days_outside_listed']}({sv['SZSE']['share_inferred_outside_listed']:.1%})不在任何 ST 区间内,
    其中不在 ST、也不在 S(未股改,同样 5% 涨跌幅)区间内的 {sv['SZSE']['inferred_st_days_outside_listed_st_and_s']} 个。
  - 沪市 {sv['SSE']['periods_main_board_ge10_days']} 个区间,{sv['SSE']['share_periods_with_5pct_limit_close']:.1%} 出现过 5% 涨跌停收盘,
    {sv['SSE']['share_periods_max_move_le_5_15pct']:.1%} 没有超过 5.15% 的涨跌;
    推断为 ST 的 {sv['SSE']['inferred_st_days']} 个股票日里,{sv['SSE']['inferred_st_days_outside_listed']}({sv['SSE']['share_inferred_outside_listed']:.1%})不在任何 ST 区间内,
    其中不在 ST、也不在 S(未股改,同样 5% 涨跌幅)区间内的 {sv['SSE']['inferred_st_days_outside_listed_st_and_s']} 个。
  - ST 区间内主板交易日里涨跌超过 5.15% 的:沪 {sv['SSE']['moves_gt_5_15pct_on_listed_st_days'] / max(sv['SSE']['listed_st_days'], 1):.1%},
    深 {sv['SZSE']['moves_gt_5_15pct_on_listed_st_days'] / max(sv['SZSE']['listed_st_days'], 1):.1%}(复权收益,除权日、复牌首日和区间边界会超过)。
  - 反过来,ST 区间内的交易日只有 {sv['all']['share_listed_days_flagged_by_inference']:.1%} 被价格推断识别出来:
    推断法漏掉了大部分 ST 日(要求 60 天内至少两次 5% 涨跌停)。
- **主板 ST 涨跌幅从 2026-07-06 起是 10%**(价格数据显示的,不是事先知道的):交易所 ST 区间内的主板股票-日,
  此前一年有 {V['year_before_' + ST10_FROM]['limit5_close_days']} 天 5% 涨跌停收盘、{V['year_before_' + ST10_FROM]['limit10_close_days']} 天 10%;
  {ST10_FROM} 起 {V['from_' + ST10_FROM]['limit5_close_days']} 天 5%、{V['from_' + ST10_FROM]['limit10_close_days']} 天 10%。
  回测从这天起对 ST 股按 10% 处理;上面的 5% 核对只用这天以前的数据。
- **典型案例**:
{chr(10).join(cases)}

## 已知缺口

- 沪市简称变更历史不是官方数据:ST 区间由公告重建,边界可能差几天;2020 年中以后只靠实施 / 撤销公告,
  缺公告时用「至退市 / 至今 / 365 天」补(flag = end_inferred,{int((STf['flag'].fillna('').str.contains('end_inferred')).sum())} 个区间)。
  沪市非 ST 的简称变更(公司改名)没有收集。
- 创业板 2020-08-24 以前没有 ST 制度(如乐视网 2019 年只是暂停上市,名字没变),所以这里没有它们的风险警示区间。
- 1994 年以前的深市简称变更没有;老 ST 区间的开始日期用上市日(flag = start_before_name_history)。
- 暂停上市(2019 年以前的制度)的日期只有当前列表(深交所暂停上市列表现在为空),历史暂停区间没有。
- 交易所的终止上市列表只列 {V['delisted_in_exchange_lists']} 只 A 股(含吸收合并),可能不全(一些早年被吸收合并的代码不在列表里)。
  EODHD 对这些都有价格,但 2019 年以前退市的大多没有 EODHD 财报,进不了回测股票池(见 `data/ashare_combo/summary_zh.md`)。
"""
    (OUT / "README_zh.md").write_text(txt)

# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["fetch", "build"])
    ap.add_argument("--only", choices=["szse", "sse", "sse_s"])
    a = ap.parse_args()
    raw = CACHE / "parsed"
    raw.mkdir(parents=True, exist_ok=True)
    if a.stage == "fetch":
        if a.only in (None, "szse"):
            (raw / "szse.json").write_text(json.dumps(fetch_szse(), ensure_ascii=False))
        if a.only in (None, "sse"):
            lists, bull = fetch_sse()
            (raw / "sse.json").write_text(json.dumps({"lists": lists, "bulletins": bull}, ensure_ascii=False))
        if a.only in (None, "sse_s"):
            lists = json.loads((raw / "sse.json").read_text())["lists"]
            (raw / "sse_s.json").write_text(json.dumps(fetch_sse_s(lists), ensure_ascii=False))
        return
    sse_s = json.loads((raw / "sse_s.json").read_text()) if (raw / "sse_s.json").exists() else None
    build(json.loads((raw / "szse.json").read_text()), json.loads((raw / "sse.json").read_text()), sse_s)


if __name__ == "__main__":
    main()
