"""Top ETFs per history group (10/15/20y): USD log P&L to today + stats table + passive/active label.
Writes data2.json/stats_table.csv; HTML = scripts/etf_plot_top_template.html with __DATA__ replaced
(data/etf/plots/top_etf_log_pnl.html)."""
"""Top ETFs per history group: daily USD log P&L to today, stats table, yearly returns, active/passive."""
import sys, json, glob, gzip, math, re, datetime as dt
from pathlib import Path
import numpy as np, pandas as pd, pyarrow.parquet as pq, pyarrow.compute as pc, pyarrow as pa
sys.path.insert(0, "/home/user/SeekingAlphaQuant/scripts")
import etf_rank as er
import eodhd_backfill as bf
import os
REPO = Path(__file__).resolve().parents[1]
LOCAL = Path(os.environ.get("ETF_LOCAL", "data_local/etf"))      # etf_fetch.py --local dir
OUT = Path(os.environ.get("ETF_PLOT_OUT", "data_local/etfplot"))  # caches + data2.json
N = 20
REFS = {"SPY.US": "SPDR S&P 500 ETF (SPY)", "QQQ.US": "Invesco QQQ Trust (QQQ)"}
RF = "BIL.US"

# ---- stocks only: equity share of net assets from EODHD Asset_Allocation (Stock US + Stock non-US);
# without allocation data fall back on the name. Drops bitcoin trusts, physical metals, bonds, commodities.
NONEQ = re.compile(r"bitcoin|ether|crypto|gold|silver|platinum|palladium|rhodium|metal|commodit|oil|gas\b|"
                   r"bond|treasury|gilt|t-bill|money market|income|aggregate|credit|vix|currency|managed futures", re.I)
def equity_share(sym, name):
    f = LOCAL / "fund" / f"{sym}.json.gz"
    if not f.exists():
        d = bf.api(f"fundamentals/{sym}")
        if isinstance(d, dict) and d:
            f.write_bytes(gzip.compress(json.dumps(d).encode()))
    aa = ((json.load(gzip.open(f)) if f.exists() else {}).get("ETF_Data") or {}).get("Asset_Allocation") or {}
    def g(k):
        try: return float((aa.get(k) or {}).get("Net_Assets_%") or 0)
        except (TypeError, ValueError): return 0.0
    tot = sum(g(k) for k in aa) if isinstance(aa, dict) else 0
    # swap-based (synthetic) equity ETFs report 0% stock, so the allocation alone is not enough:
    # non-equity = name says so, or a real bond/cash book
    if NONEQ.search(str(name)):
        return 0.0
    if tot > 1 and (g("Bond") + g("Cash")) / tot > 0.3:
        return (g("Stock US") + g("Stock non-US")) / tot * 100
    return None                                            # treated as equity
EXCLUDED = {}

groups, need = {}, {}
for n in (10, 15, 20):
    d = pd.read_csv(REPO / f"data/etf/ranking_unlev_{n}y.csv")
    # display list: skip QQQ's Mexican listing (QQQ itself is a reference line), counters of the same
    # fund in another currency (HK USD/HKD), and listings whose returns Yahoo contradicts
    seen, keep = set(), []
    for r in d.itertuples():
        key = re.sub(r"\s+(USD|HKD|EUR|GBP|CAD)$", "", str(r.name).strip()).lower()
        if r.symbol in ("QQQ.MX", "TLV.US", "FSF.TO") or str(r.crosscheck) == "disagree" or key in seen:
            continue
        eq = equity_share(r.symbol, r.name)
        if eq is not None and eq < 70:
            EXCLUDED.setdefault(n, []).append((r.symbol, str(r.name), round(eq), round(r.ann_log_usd, 3)))
            continue
        seen.add(key); keep.append(r.Index)
        if len(keep) == N:
            break
    d = d.loc[keep]
    groups[n] = d
    for r in d.itertuples():
        need[r.symbol] = r
syms = sorted(set(need) | set(REFS) | {RF})
for n, x in EXCLUDED.items():
    print("excluded (non-equity)", n, x)

# ---- local history (to 2026-12-18) + update to today from EODHD (1 credit per symbol, cached)
by_ex = {}
for s in syms:
    by_ex.setdefault(s.rsplit(".", 1)[1], set()).add(s)
frames = []
for ex, ss in by_ex.items():
    for f in sorted(glob.glob(str(LOCAL / "eod" / f"{ex}-*.parquet"))):
        t = pq.read_table(f, columns=["symbol", "date", "close", "adjusted_close", "volume"])
        t = t.filter(pc.is_in(t.column("symbol"), value_set=pa.array(sorted(ss))))
        if t.num_rows:
            frames.append(t.to_pandas())
P = pd.concat(frames)
P["date"] = pd.to_datetime(P["date"])
cache = OUT / "update_cache"; cache.mkdir(exist_ok=True)
upd = []
for s in syms:
    cf = cache / f"{s}.json"
    if not cf.exists():
        last = P.loc[P.symbol == s, "date"].max()
        frm = (last - pd.Timedelta(days=40)).date().isoformat() if pd.notna(last) else "1990-01-01"
        rows = bf.api(f"eod/{s}", period="d", **{"from": frm}) or []
        cf.write_text(json.dumps(rows))
    rows = json.loads(cf.read_text())
    if rows:
        u = pd.DataFrame(rows)
        u["symbol"] = s
        u["date"] = pd.to_datetime(u["date"])
        upd.append(u[["symbol", "date", "close", "adjusted_close", "volume"]])
U = pd.concat(upd)
# splice: adjusted_close of the update is on today's adjustment basis; rescale the old history by the
# ratio on the overlap so dividends paid since 12-18 don't create a jump
out_frames = []
for s in syms:
    a = P[P.symbol == s].drop_duplicates("date").set_index("date").sort_index()
    b = U[U.symbol == s].drop_duplicates("date").set_index("date").sort_index()
    if len(b):
        ov = a.index.intersection(b.index)
        if len(ov):
            k = (b.loc[ov, "adjusted_close"] / a.loc[ov, "adjusted_close"]).median()
            a = a.copy(); a["adjusted_close"] *= k
        a = pd.concat([a[a.index < b.index[0]], b])
    out_frames.append(a.reset_index())
P = pd.concat(out_frames)

fx = er.load_fx(LOCAL)
# extend FX to today from EODHD (USDXXX.FOREX), cached
ccys = sorted({need[s].currency for s in need if need[s].currency != "USD"})
fxrows = []
for c in ccys:
    base = er.MINOR.get(c, (c, 1))[0]
    cf = cache / f"FX_{base}.json"
    if not cf.exists():
        cf.write_text(json.dumps(bf.api(f"eod/USD{base}.FOREX", period="d", **{"from": "2026-11-01"}) or []))
    for r in json.loads(cf.read_text()):
        if r.get("close"):
            fxrows.append((base, pd.Timestamp(r["date"]), float(r["close"])))
for base in {b for b, _, _ in fxrows}:
    add = pd.Series({d: v for b, d, v in fxrows if b == base}).sort_index()
    s0 = fx.get(base)
    fx[base] = pd.concat([s0[s0.index < add.index[0]], add]) if s0 is not None else add

# ---- per-symbol cleaned daily USD log series
log = []
series = {}
for s in syms:
    g = P[P.symbol == s].copy()
    g["date"] = g["date"].dt.date
    r = need.get(s)
    ccy = r.currency if r is not None else "USD"
    start = pd.Timestamp(r.first).date() if r is not None else None
    row, extra = er.series_stats(s, g, ccy, fx, False, log, start=start)
    cu = extra[1].dropna()
    cu = cu - cu.iloc[0]
    series[s] = cu
asof = max(v.index[-1] for v in series.values())
print("as of", asof.date())

# ---- stats
spy = series["SPY.US"]; rf = series[RF]
def weekly(cu):
    return cu.resample("W-FRI").last().dropna().diff().dropna()
spy_w = weekly(spy); rf_w = weekly(rf)
def stats(s, cu):
    d0, d1 = cu.index[0], cu.index[-1]
    yrs = (d1 - d0).days / 365.25
    tot = float(cu.iloc[-1])
    daily = cu.diff().dropna()
    vol = float(daily.std() * math.sqrt(252))
    dd = float(1 - math.exp((cu - cu.cummax()).min()))
    w = weekly(cu)
    # simple weekly returns, excess over BIL (T-bills; 0 before BIL starts in 2007-05)
    j = pd.concat([w, spy_w, rf_w], axis=1, keys=["e", "m", "f"]).dropna(subset=["e", "m"])
    j["f"] = j["f"].fillna(0)
    re_, rm, rfv = np.expm1(j.e) - np.expm1(j.f), np.expm1(j.m) - np.expm1(j.f), np.expm1(j.f)
    sharpe = float(re_.mean() / re_.std() * math.sqrt(52))
    X = np.column_stack([np.ones(len(rm)), rm.values])
    coef, res, *_ = np.linalg.lstsq(X, re_.values, rcond=None)
    resid = re_.values - X @ coef
    s2 = resid.var(ddof=2)
    cov = s2 * np.linalg.inv(X.T @ X)
    alpha, beta = coef
    yearly = cu.groupby(cu.index.year).last()
    prev = cu.groupby(cu.index.year).first()   # first obs of first year = 0 base
    yr = {}
    last_val = None
    for y in sorted(set(cu.index.year)):
        end = yearly[y]
        base = last_val if last_val is not None else float(cu[cu.index.year == y].iloc[0])
        yr[int(y)] = round(math.expm1(end - base), 4)
        last_val = end
    first_year_partial = d0 > pd.Timestamp(d0.year, 1, 10)
    return {"symbol": s, "first": str(d0.date()), "last": str(d1.date()), "years": round(yrs, 2),
            "ann_log": round(tot / yrs, 4), "cagr": round(math.expm1(tot / yrs), 4),
            "cum": round(math.expm1(tot), 4), "vol": round(vol, 4), "maxdd": round(dd, 4),
            "sharpe": round(sharpe, 2), "beta": round(float(beta), 2),
            "alpha": round(float(alpha) * 52, 4), "alpha_t": round(float(alpha / math.sqrt(cov[0, 0])), 2),
            "yearly": yr, "first_year_partial": bool(first_year_partial)}

# ---- active / passive from EODHD fund data (fetch if missing: 10 credits)
def fund(s):
    f = LOCAL / "fund" / f"{s}.json.gz"
    if not f.exists():
        d = bf.api(f"fundamentals/{s}")
        if isinstance(d, dict) and d:
            f.write_bytes(gzip.compress(json.dumps(d).encode()))
    return json.load(gzip.open(f)) if f.exists() else {}
SMART = re.compile(r"dynamic|momentum|equal[- ]weight|\bdwa\b|alphadex|quant|factor|low vol|minimum vol|quality|"
                   r"intellidex|fundamental|dividend|multi-factor|enhanced|modified equal", re.I)
ACTIVE = re.compile(r"actively[- ]managed|active etf|does not (seek to )?(track|replicate)|not an index fund|"
                    r"discretion|portfolio managers? (select|believe)|seeks? to achieve .* through active", re.I)
OVERRIDE = {  # checked by hand
    "ARKW.US": ("主动管理", None),
    "FSF.TO": ("主动管理", 0.0099),          # CI fact sheet: actively managed, MER 0.99%; closed-end fund until 2016
    "GBTC.US": ("被动·实物（比特币信托）", None),
    "ETFRHO.JSE": ("被动·实物（铑金属）", None),
    "XSD.US": ("被动·规则型指数", None), "XAR.US": ("被动·规则型指数", None),   # S&P select industry:
    "XSW.US": ("被动·规则型指数", None),                                      # modified equal weight
}
SMART_NAME = re.compile(r"dynamic|momentum|equal[- ]weight|\bdwa\b|alphadex|low vol|minimum vol|quality|"
                        r"multi-factor|fundamental|dividend", re.I)
INDEX_NAME = re.compile(r"msci|s&p|nasdaq|ftse|russell|stoxx|solactive|dow jones|index|taiwan top 50|top 200|"
                        r"growth|technology|semiconductor|aerospace|cyber|cloud|internet|biotech|software", re.I)
def mgmt(s, name):
    d = fund(s)
    g, e = d.get("General", {}) or {}, d.get("ETF_Data", {}) or {}
    desc = str(g.get("Description") or "")
    idx = e.get("Index_Name")
    idx = None if str(idx) in ("None", "", "nan") else idx
    ter = e.get("NetExpenseRatio") if str(e.get("NetExpenseRatio")) not in ("None", "") else None
    if ter is not None:
        ter = float(ter)
    elif str(e.get("Ongoing_Charge")) not in ("None", "", "nan"):
        ter = float(e["Ongoing_Charge"]) / 100
    if ter is not None and ter <= 0:
        ter = None
    if s in OVERRIDE:
        kind, t2 = OVERRIDE[s]
        ter = t2 if t2 is not None else ter
    elif ACTIVE.search(desc):
        kind = "主动管理"
    elif SMART_NAME.search(name) or re.search(r"equal-weighted index", desc, re.I):
        kind = "被动·规则型指数"
    elif idx or INDEX_NAME.search(name) or re.search(r"\bindex\b|track|replicat|underlying", desc, re.I):
        kind = "被动·指数"
    else:
        kind = "未确认"
    aum = e.get("TotalAssets")
    return {"mgmt": kind, "index": idx, "desc": desc[:300], "ter": ter,
            "aum": float(aum) if str(aum) not in ("None", "", "nan") else None,
            "issuer": e.get("Company_Name")}

res = {"asof": str(asof.date()), "groups": {}, "series": {}, "refs": list(REFS)}
for s in syms:
    if s == RF:
        continue
    cu = series[s]
    w = cu.resample("W-FRI").last().dropna()
    w = pd.concat([cu.iloc[:1], w, cu.iloc[-1:]]); w = w[~w.index.duplicated(keep="last")]
    r = need.get(s)
    nm = REFS.get(s) or r.name
    info = {"name": nm, "d": [x.strftime("%Y-%m-%d") for x in w.index], "v": [round(float(v), 4) for v in w.values]}
    info.update(stats(s, cu))
    info["delisted"] = info["last"] < (asof - pd.Timedelta(days=30)).date().isoformat()
    if s == "SPY.US":
        info["alpha"], info["alpha_t"] = 0.0, None
    info.update(mgmt(s, nm) if r is not None else {"mgmt": "被动·指数", "ter": {"SPY.US": 0.000945, "QQQ.US": 0.002}[s]})
    if r is not None:
        info.update({"exchange": r.exchange, "ccy": r.currency, "category": r.category if isinstance(r.category, str) else ""})
    res["series"][s] = info
for n, d in groups.items():
    res["groups"][str(n)] = [r.symbol for r in d.itertuples()]
json.dump(res, open(OUT / "data2.json", "w"), separators=(",", ":"), ensure_ascii=False)
pd.DataFrame([{k: v for k, v in x.items() if k not in ("d", "v", "yearly", "desc")} | {"symbol": s}
              for s, x in res["series"].items()]).to_csv(OUT / "stats_table.csv", index=False)
print("ok", len(res["series"]))
