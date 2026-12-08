"""Long-history, survivorship-free tests of "quality", "quality + cheap" and buy-low timing.

Why: our own Buffett screen / timing backtests (data/screen_backtest/, data/timing_backtest/) only
hold for 2012+, because EODHD's delisted coverage and SEC XBRL start around 1998-2009. 2012-2026 was
an unusual mega-cap growth era. This script asks the same questions on public academic portfolio
returns built from CRSP/Compustat (no survivorship bias, delisting returns included) back to 1926 /
1957 / 1963.

Sources (downloaded by --download, each into its own new sub-directory of --raw-dir; the files
are parsed in place, nothing is executed from there):
  ff/       Kenneth French data library (zipped CSVs, read straight from the zip):
            F-F 3 factors (1926+), 5 factors 2x3 (1963+), momentum (1927+); portfolios formed on
            OP, INV, BE/ME, E/P, CF/P (deciles/quintiles/30-40-30, VW and EW); 25 BE/ME x OP;
            25 ME x OP; 32 ME x BE/ME x OP (2x4x4).
  aqr/      AQR datasets (xlsx): QMJ factors (US, 1957+), the 10 quality-sorted long-only portfolios
            (US, VW, excess of T-bills, 1957+), BAB factors (US, 1930+).
  shiller/  Robert Shiller ie_data.xls (S&P composite, CAPE, GS10; 1871+).
  eodhd/    BRK-A.US monthly closes (1 EODHD credit; the proxy injects the key, no api_token).

Definitions
  Market (VW)      FF Mkt-RF + RF (all CRSP NYSE/AMEX/Nasdaq common stocks, value-weighted).
  Market (EW)      equal-weighted market of the same universe as the portfolio it is compared with:
                   firm-count-weighted average of the EW returns of all cells of that file (e.g. the
                   25 BE/ME x OP cells). EW portfolios are always compared with their own EW market.
  Quality (long)   top 30% / 20% / 10% by operating profitability (OP = (sales - COGS - SG&A -
                   interest) / book equity), FF "Portfolios formed on OP" (1963+, VW and EW);
                   AQR top quality decile P10 (QMJ score: profitability, growth, safety, payout;
                   VW, 1957+). AQR's file is in excess of T-bills; we add FF RF back.
  Quality + cheap  FF 25 BE/ME x OP: QV25wide = BM4-5 x OP4-5 (4 cells, ~200 firms), QV25top3x3 =
                   BM3-5 x OP3-5 (9 cells); FF 32 ME x BE/ME x OP: QV32bigwide = big caps (above the
                   NYSE median), B/M and OP quartiles 3-4 (4 cells, ~100 firms: the investable
                   version). Cells are combined VW by total cap and EW by firm count, both as of the
                   previous month. The single extreme cells (QV25 = HiBM HiOP, QV32big = BIG HiBM
                   HiOP) hold only 1-70 firms and are reported for completeness only.
  Quality, big     Q32big = big caps in the top OP quartile (4 cells of the 32 file).
  Value only       FF B/M top 30% (1926+), E/P and CF/P top 30% (1951+).
  Quality, dear    FF 25: LoBM HiOP (high OP, most expensive quintile).
  All returns are monthly total returns, gross of costs; portfolios are rebalanced each June.

Questions and methods
  Q1/Q2  CAGR by decade and regime; excess = CAGR(portfolio) - CAGR(benchmark) over the same
         months. Long-short factor means by decade (HML, RMW, CMA, UMD, QMJ, BAB).
  Q2     How unusual is 2012+: rolling 120- and 168-month annualised excess (relative wealth
         ratio) of each portfolio vs its market; percentile of the window ending at the last
         month among all windows (overlapping, so percentiles are descriptive, not a test).
  Q3     Timing, trailing information only, parameter grid fixed in GRID below before results:
         (a) market drawdown >= 20% / 30% from its running high (month-end VW total-return index;
             one trigger per bear market, re-armed only after a new high); buy at the next month,
             hold 36 / 60 months. Compared with the market over the same months, with the same
             portfolio's average over all start months ("random date"), and as a strategy that
             holds the portfolio in those windows and T-bills (or the market) otherwise vs always
             invested.
         (b) CAPE: hold the quality portfolio in month t if Shiller CAPE at t-3 (lag for
             earnings publication) is below the median of CAPE up to t-3 (expanding since 1881, or
             rolling 240 months); otherwise T-bills or the market.
         (c) Style reversal / momentum: at month-end t, the corner's relative return vs its market
             over the last L = 12/24/36 months <= -X (reversal: "buy after it lagged") or >= +X
             (momentum), X = 10/20/30%. Forward annualised excess over 12 / 36 months vs the
             unconditional average, and a monthly switching strategy (corner if signal, else market).
         (d) Value spread: ln(BE/ME of HiBM HiOP) - ln(BE/ME of LoBM HiOP) (cheap vs dear within
             high quality) and the broad ln(BM5 row) - ln(BM1 row) of the 25 file (VW-average
             BE/ME per cell, set each June). Percentile vs the expanding history (>= 60 months) at
             t-1; hold the corner when it is >= 50/67/80th pct, else the market or quality-only.
  Q4     Buffett's Alpha: BRK-A monthly excess returns (EODHD, 1984-11+) on MKT, SMB, HML, UMD
         (French) and QMJ, BAB (AQR, US); OLS with Newey-West (6 lags) t-stats; full sample, by
         decade, pre/post 2000.

Run:   python scripts/long_history_factors.py --raw-dir <dir> [--download]
Writes data/long_history/*.csv and summary.md (FINDINGS, the hand-written reading of the
2026-12-08 run, goes at the top: update it when a rerun changes the numbers).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "long_history"

FF_BASE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
FF_FILES = [
    "F-F_Research_Data_Factors", "F-F_Research_Data_5_Factors_2x3", "F-F_Momentum_Factor",
    "Portfolios_Formed_on_OP", "Portfolios_Formed_on_INV", "Portfolios_Formed_on_BE-ME",
    "Portfolios_Formed_on_E-P", "Portfolios_Formed_on_CF-P", "25_Portfolios_BEME_OP_5x5",
    "25_Portfolios_ME_OP_5x5", "32_Portfolios_ME_BEME_OP_2x4x4", "BE-ME_Breakpoints",
]
AQR_BASE = "https://www.aqr.com/-/media/AQR/Documents/Insights/Data-Sets/"
AQR_FILES = {
    "qmj": "Quality-Minus-Junk-Factors-Monthly.xlsx",
    "q10": "Quality-Minus-Junk-10-QualitySorted-Portfolios-Monthly.xlsx",
    "bab": "Betting-Against-Beta-Equity-Factors-Monthly.xlsx",
}
SHILLER_PAGE = "https://shillerdata.com/"
EODHD_BRK = "https://eodhd.com/api/eod/BRK-A.US?period=m&fmt=json&from=1970-01-01"
UA = "Mozilla/5.0 (research script)"

# Parameter grid for the timing tests. Fixed before the first look at any timing result; every
# variant is reported.
GRID = {
    "dd_thresholds": [0.20, 0.30],
    "dd_holds": [36, 60],
    "cape_lag": 3,
    "cape_median": ["expanding", "rolling240"],
    "cape_else": ["tbill", "market"],
    "style_lookback": [12, 24, 36],
    "style_threshold": [0.10, 0.20, 0.30],
    "style_forward": [12, 36],
    "spread_pct": [0.50, 0.67, 0.80],
    "spread_min_hist": 60,
}

PERIODS = [  # (label, start, end) inclusive, YYYY-MM
    ("1927-29", "1926-07", "1929-12"), ("1930s", "1930-01", "1939-12"), ("1940s", "1940-01", "1949-12"),
    ("1950s", "1950-01", "1959-12"), ("1960s", "1960-01", "1969-12"), ("1970s", "1970-01", "1979-12"),
    ("1980s", "1980-01", "1989-12"), ("1990s", "1990-01", "1999-12"), ("2000s", "2000-01", "2009-12"),
    ("2010s", "2010-01", "2019-12"), ("2020s", "2020-01", "2099-12"),
]
REGIMES = [
    ("stagflation 1973-81", "1973-01", "1981-12"), ("1980s bull 1982-89", "1982-01", "1989-12"),
    ("bubble 1995-2000/03", "1995-01", "2000-03"), ("bust 2000/04-02/09", "2000-04", "2002-09"),
    ("2000-09", "2000-01", "2009-12"), ("2010-19", "2010-01", "2019-12"), ("2020+", "2020-01", "2099-12"),
    ("2012+ (our sample)", "2012-01", "2099-12"), ("1963+ full", "1963-07", "2099-12"),
    ("1926+ full", "1926-07", "2099-12"),
]


# ----------------------------------------------------------------------------- download
def _get(url: str, dest: Path, headers: dict | None = None) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=120) as r:
        dest.write_bytes(r.read())
    print("downloaded", dest.name, dest.stat().st_size)


def download(raw: Path) -> None:
    for sub in ("ff", "aqr", "shiller", "eodhd"):
        (raw / sub).mkdir(parents=True, exist_ok=True)
    for f in FF_FILES:
        _get(FF_BASE + f + "_CSV.zip", raw / "ff" / (f + "_CSV.zip"))
    for f in AQR_FILES.values():
        _get(AQR_BASE + f, raw / "aqr" / f)
    page = raw / "shiller" / "page.html"
    _get(SHILLER_PAGE, page)
    m = re.search(r'//img1\.wsimg\.com/blobby/[^"]*ie_data\.xls\?ver=\d+', page.read_text(errors="ignore"))
    if m:
        _get("https:" + m.group(0), raw / "shiller" / "ie_data.xls")
    else:
        print("Shiller ie_data.xls link not found on", SHILLER_PAGE)
    # the cloud proxy injects the EODHD key as a header; never put a token in the URL
    _get(EODHD_BRK, raw / "eodhd" / "BRK-A_m.json")


# ----------------------------------------------------------------------------- parsing
def ff_sections(raw: Path, name: str) -> dict[str, pd.DataFrame]:
    """All monthly (YYYYMM) tables of a French CSV, keyed by their section title (in order)."""
    with zipfile.ZipFile(raw / "ff" / (name + "_CSV.zip")) as z:
        text = z.read(z.namelist()[0]).decode("latin-1")
    lines = text.splitlines()
    out: dict[str, pd.DataFrame] = {}
    i = 0
    title = ""
    while i < len(lines):
        ln = lines[i]
        if ln.startswith(","):
            cols = [c.strip() for c in ln.split(",")[1:]]
            rows = []
            j = i + 1
            while j < len(lines) and re.match(r"^\s*\d{6}\s*,", lines[j]):
                parts = [p.strip() for p in lines[j].split(",")]
                rows.append([parts[0]] + [float(x) if x else np.nan for x in parts[1:len(cols) + 1]])
                j += 1
            if rows:
                df = pd.DataFrame(rows, columns=["ym"] + cols)
                df.index = pd.PeriodIndex([f"{s[:4]}-{s[4:]}" for s in df.pop("ym")], freq="M")
                df = df.mask(df <= -99.99)
                key = title or f"section{len(out)}"
                while key in out:
                    key += "'"
                out[key] = df
            i = j
            continue
        if ln.strip():
            title = ln.strip()
        i += 1
    return out


def ff_pick(secs: dict, *must: str) -> pd.DataFrame:
    for k, v in secs.items():
        if all(m.lower() in k.lower() for m in must):
            return v
    raise KeyError(f"no section with {must}: {list(secs)}")


def aqr_sheet(raw: Path, key: str, sheet: str) -> pd.DataFrame:
    import openpyxl
    wb = openpyxl.load_workbook(raw / "aqr" / AQR_FILES[key], read_only=True)
    rows = list(wb[sheet].iter_rows(values_only=True))
    hi = next(i for i, r in enumerate(rows) if r and r[0] == "DATE")
    hdr = [str(c) if c is not None else f"c{j}" for j, c in enumerate(rows[hi])]
    dat = [r for r in rows[hi + 1:] if r and isinstance(r[0], str) and re.match(r"\d\d/\d\d/\d{4}", r[0])]
    df = pd.DataFrame(dat, columns=hdr)
    df.index = pd.PeriodIndex([f"{d[6:10]}-{d[0:2]}" for d in df.pop("DATE")], freq="M")
    return df.apply(pd.to_numeric, errors="coerce")


def shiller(raw: Path) -> pd.DataFrame:
    x = pd.read_excel(raw / "shiller" / "ie_data.xls", sheet_name="Data", header=None)
    x = x[pd.to_numeric(x[0], errors="coerce").notna()].copy()
    d = x[0].astype(float)
    yr = np.floor(d).astype(int)
    mo = np.round((d - yr) * 100).astype(int)  # 2026.1 means October
    df = pd.DataFrame({"P": pd.to_numeric(x[1], errors="coerce"), "D": pd.to_numeric(x[2], errors="coerce"),
                       "E": pd.to_numeric(x[3], errors="coerce"), "GS10": pd.to_numeric(x[6], errors="coerce"),
                       "CAPE": pd.to_numeric(x[12], errors="coerce")})
    df.index = pd.PeriodIndex([f"{a}-{b:02d}" for a, b in zip(yr, mo)], freq="M")
    return df


def ew_market(secs: dict, cols: list[str]) -> pd.Series:
    """Firm-count-weighted average of the EW cell returns = EW market of the file's universe."""
    ew = ff_pick(secs, "equal", "monthly")[cols] / 100
    n = ff_pick(secs, "number of firms")[cols]
    n = n.shift(1).fillna(n)  # weights known at the start of the month
    return (ew * n).sum(axis=1, min_count=1) / n.where(ew.notna()).sum(axis=1)


def load(raw: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Monthly total returns (decimal) of all series, long-short factors, extra (CAPE, spreads)."""
    s: dict[str, pd.Series] = {}
    ff3 = next(iter(ff_sections(raw, "F-F_Research_Data_Factors").values())) / 100
    ff5 = next(iter(ff_sections(raw, "F-F_Research_Data_5_Factors_2x3").values())) / 100
    mom = next(iter(ff_sections(raw, "F-F_Momentum_Factor").values())) / 100
    rf = ff3["RF"]
    s["RF"] = rf
    s["MKT_VW"] = ff3["Mkt-RF"] + rf

    counts: dict[str, pd.Series] = {}

    def vw_ew(secs, vwkey, ewkey, col, name, cell_cols):
        """One cell, or several cells combined: VW by total cap (firms x average cap) and EW by
        firm count, both as of the previous month-end (a true VW / EW portfolio of the union)."""
        cols = [col] if isinstance(col, str) else list(col)
        vw = ff_pick(secs, *vwkey)[cols] / 100
        ew = ff_pick(secs, *ewkey)[cols] / 100
        n = ff_pick(secs, "number of firms")[cols]
        mc = next(v for k, v in secs.items() if "market cap" in k.lower() or "firm size" in k.lower())
        mc = mc[cols] if all(c in mc.columns for c in cols) else None
        n_l = n.shift(1).fillna(n)
        if len(cols) == 1:
            s[name + "_VW"], s[name + "_EW"] = vw[cols[0]], ew[cols[0]]
        else:
            capw = (n * mc).shift(1).fillna(n * mc)
            s[name + "_VW"] = (vw * capw).sum(axis=1, min_count=1) / capw.where(vw.notna()).sum(axis=1)
            s[name + "_EW"] = (ew * n_l).sum(axis=1, min_count=1) / n_l.where(ew.notna()).sum(axis=1)
        s[name + "_EWMKT"] = ew_market(secs, cell_cols)
        counts[name] = n.sum(axis=1)

    dec = ["Lo 10", "2-Dec", "3-Dec", "4-Dec", "5-Dec", "6-Dec", "7-Dec", "8-Dec", "9-Dec", "Hi 10"]
    op = ff_sections(raw, "Portfolios_Formed_on_OP")
    for c, nm in (("Hi 30", "OP_Hi30"), ("Hi 20", "OP_Hi20"), ("Hi 10", "OP_Hi10"), ("Lo 30", "OP_Lo30")):
        vw_ew(op, ("value", "monthly"), ("equal", "monthly"), c, nm, dec)
    bm = ff_sections(raw, "Portfolios_Formed_on_BE-ME")
    vw_ew(bm, ("value", "monthly"), ("equal", "monthly"), "Hi 30", "BM_Hi30", dec)
    for f, nm in (("Portfolios_Formed_on_E-P", "EP_Hi30"), ("Portfolios_Formed_on_CF-P", "CFP_Hi30")):
        vw_ew(ff_sections(raw, f), ("value", "monthly"), ("equal", "monthly"), "Hi 30", nm, dec)
    b25 = ff_sections(raw, "25_Portfolios_BEME_OP_5x5")
    c25 = list(ff_pick(b25, "value", "monthly").columns)
    vw_ew(b25, ("value", "monthly"), ("equal", "monthly"), "HiBM HiOP", "QV25", c25)
    vw_ew(b25, ("value", "monthly"), ("equal", "monthly"), ["BM4 OP4", "BM4 OP5", "BM5 OP4", "HiBM HiOP"], "QV25wide", c25)
    vw_ew(b25, ("value", "monthly"), ("equal", "monthly"), ["BM4 OP4", "BM4 OP5", "BM5 OP4", "HiBM HiOP", "BM3 OP4", "BM3 OP5", "BM4 OP3", "BM5 OP3", "BM3 OP3"],
          "QV25top3x3", c25)
    vw_ew(b25, ("value", "monthly"), ("equal", "monthly"), "LoBM HiOP", "QDEAR25", c25)
    b32 = ff_sections(raw, "32_Portfolios_ME_BEME_OP_2x4x4")
    c32 = list(ff_pick(b32, "value", "monthly").columns)
    vw_ew(b32, ("value", "monthly"), ("equal", "monthly"), "BIG HiBM HiOP", "QV32big", c32)
    vw_ew(b32, ("value", "monthly"), ("equal", "monthly"), "SMALL HiBM HiOP", "QV32small", c32)
    vw_ew(b32, ("value", "monthly"), ("equal", "monthly"), ["ME2 BM3 OP3", "ME2 BM3 OP4", "ME2 BM4 OP3", "BIG HiBM HiOP"],
          "QV32bigwide", c32)
    vw_ew(b32, ("value", "monthly"), ("equal", "monthly"), ["BIG LoBM HiOP", "ME2 BM2 OP4", "ME2 BM3 OP4", "BIG HiBM HiOP"],
          "Q32big", c32)

    q10 = aqr_sheet(raw, "q10", "10 Portfolios Formed on Quality")
    us = q10.iloc[:, 0:11]  # first block = Long Sample - US: P1..P10, P10-P1
    s["AQR_P10_VW"] = us.iloc[:, 9] + rf
    s["AQR_P8_10_VW"] = us.iloc[:, 7:10].mean(axis=1) + rf
    s["AQR_P1_VW"] = us.iloc[:, 0] + rf
    qmj = aqr_sheet(raw, "qmj", "QMJ Factors")["USA"]
    bab = aqr_sheet(raw, "bab", "BAB Factors")["USA"]

    ret = pd.DataFrame(s).sort_index()
    ret = ret.loc[:ff3.index.max()]
    fac = pd.DataFrame({"MKT_RF": ff3["Mkt-RF"], "SMB": ff3["SMB"], "HML": ff3["HML"],
                        "RMW": ff5["RMW"], "CMA": ff5["CMA"], "UMD": mom.iloc[:, 0],
                        "QMJ": qmj, "BAB": bab, "RF": rf}).sort_index().loc[:ff3.index.max()]

    extra: dict = {"counts": pd.DataFrame(counts)}
    sh = shiller(raw)
    extra["cape"] = sh["CAPE"]
    # value spreads from the VW-average BE/ME of the 25 BE/ME x OP cells (set each June)
    bmc = ff_pick(b25, "net stock issuance to Dec t-1")  # VW avg BE(t-1)/ME(Dec t-1)
    extra["spread_q"] = np.log(bmc["HiBM HiOP"]) - np.log(bmc["LoBM HiOP"])
    row1 = [c for c in bmc.columns if c.startswith("LoBM") or c.startswith("BM1")]
    row5 = [c for c in bmc.columns if c.startswith("HiBM") or c.startswith("BM5")]
    extra["spread_broad"] = np.log(bmc[row5]).mean(axis=1) - np.log(bmc[row1]).mean(axis=1)
    brk = json.loads((raw / "eodhd" / "BRK-A_m.json").read_text())
    b = pd.Series({pd.Period(r["date"][:7], "M"): r["adjusted_close"] for r in brk}).sort_index()
    extra["brk"] = b.pct_change().dropna()
    return ret, fac, extra


# ----------------------------------------------------------------------------- metrics
def cagr(r: pd.Series) -> float:
    r = r.dropna()
    if len(r) < 12:
        return np.nan
    return float(np.prod(1 + r.values) ** (12 / len(r)) - 1)


def maxdd(r: pd.Series) -> float:
    w = (1 + r.dropna()).cumprod()
    return float((w / w.cummax() - 1).min()) if len(w) else np.nan


def sl(x: pd.Series | pd.DataFrame, a: str, b: str):
    return x.loc[pd.Period(a, "M"):pd.Period(b, "M") if b < "2099" else None]


VW_SERIES = ["OP_Hi30_VW", "OP_Hi10_VW", "AQR_P10_VW", "AQR_P8_10_VW", "Q32big_VW", "BM_Hi30_VW", "EP_Hi30_VW",
             "CFP_Hi30_VW", "QV25top3x3_VW", "QV25wide_VW", "QV25_VW", "QV32bigwide_VW", "QV32big_VW", "QDEAR25_VW",
             "OP_Lo30_VW"]
EW_SERIES = ["OP_Hi30_EW", "OP_Hi10_EW", "Q32big_EW", "BM_Hi30_EW", "EP_Hi30_EW", "QV25top3x3_EW", "QV25wide_EW",
             "QV25_EW", "QV32bigwide_EW", "QV32big_EW", "QV32small_EW", "QDEAR25_EW", "OP_Lo30_EW"]


def bench(name: str) -> str:
    return "MKT_VW" if name.endswith("_VW") or name.startswith("AQR") else name[:-3] + "_EWMKT"


def period_table(ret: pd.DataFrame, names: list[str], periods) -> pd.DataFrame:
    rows = []
    for lab, a, b in periods:
        sub = sl(ret, a, b)
        for n in names:
            x = sub[[n, bench(n)]].dropna()
            if len(x) < 24:
                continue
            c, cb = cagr(x[n]), cagr(x[bench(n)])
            rows.append({"period": lab, "series": n, "start": str(x.index[0]), "end": str(x.index[-1]),
                         "months": len(x), "cagr": c, "bench": bench(n), "bench_cagr": cb, "excess": c - cb,
                         "maxdd": maxdd(x[n]), "bench_maxdd": maxdd(x[bench(n)])})
    return pd.DataFrame(rows)


def factor_table(fac: pd.DataFrame, periods) -> pd.DataFrame:
    rows = []
    for lab, a, b in periods:
        sub = sl(fac, a, b)
        for f in ["HML", "RMW", "CMA", "UMD", "QMJ", "BAB"]:
            x = sub[f].dropna()
            if len(x) < 24:
                continue
            rows.append({"period": lab, "factor": f, "months": len(x), "mean_ann": x.mean() * 12,
                         "t": x.mean() / x.std() * math.sqrt(len(x))})
    return pd.DataFrame(rows)


def rolling_excess(ret: pd.DataFrame, names: list[str], windows=(120, 168)):
    """Annualised relative-wealth excess over rolling windows; percentile of the last window."""
    roll, summ = {}, []
    for n in names:
        x = ret[[n, bench(n)]].dropna()
        lr = np.log1p(x[n]) - np.log1p(x[bench(n)])
        for w in windows:
            rr = np.expm1(lr.rolling(w).sum() * 12 / w).dropna()
            roll[f"{n}_{w}m"] = rr
            last = rr.iloc[-1]
            summ.append({"series": n, "window_m": w, "first_window_end": str(rr.index[0]), "n_windows": len(rr),
                         "last_window": f"{rr.index[-1] - w + 1}..{rr.index[-1]}", "last_excess": last,
                         "pct_rank_of_last": float((rr < last).mean()), "median": rr.median(),
                         "p10": rr.quantile(0.1), "p90": rr.quantile(0.9), "min": rr.min(),
                         "min_end": str(rr.idxmin()), "max": rr.max(), "share_negative": float((rr < 0).mean())})
    return pd.DataFrame(roll), pd.DataFrame(summ)


# ----------------------------------------------------------------------------- timing
def fwd_ann(r: pd.Series, i: int, h: int) -> float:
    seg = r.iloc[i + 1:i + 1 + h]
    if len(seg) < h or seg.isna().any():
        return np.nan
    return float(np.prod(1 + seg.values) ** (12 / h) - 1)


def strat_stats(r: pd.Series, rf: pd.Series) -> dict:
    r = r.dropna()
    ex = r - rf.reindex(r.index)
    return {"cagr": cagr(r), "vol": r.std() * math.sqrt(12), "sharpe": ex.mean() / ex.std() * math.sqrt(12),
            "maxdd": maxdd(r)}


def timing_drawdown(ret: pd.DataFrame, names: list[str]):
    mkt = ret["MKT_VW"]
    w = (1 + mkt).cumprod()
    dd = w / w.cummax() - 1
    ev_rows, var_rows = [], []
    for thr in GRID["dd_thresholds"]:
        trig, armed = [], True
        for i, d in enumerate(dd.values):
            if d == 0:
                armed = True
            if armed and d <= -thr:
                trig.append(i)
                armed = False
        for n in names:
            r = ret[n]
            b = ret[bench(n)]
            valid = [i for i in trig if not np.isnan(r.iloc[i + 1] if i + 1 < len(r) else np.nan)]
            for h in GRID["dd_holds"]:
                exs, pr, mr = [], [], []
                for i in valid:
                    p, m = fwd_ann(r, i, h), fwd_ann(b, i, h)
                    pm = fwd_ann(mkt, i, h)
                    ev_rows.append({"threshold": thr, "hold_m": h, "series": n, "trigger_month": str(r.index[i]),
                                    "mkt_dd": dd.iloc[i], "port_ann": p, "bench_ann": m, "excess": p - m,
                                    "mkt_vw_ann": pm})
                    if not np.isnan(p):
                        exs.append(p - m); pr.append(p); mr.append(m)
                # random dates: all start months where the portfolio exists
                idx = [i for i in range(len(r) - h) if not np.isnan(r.iloc[i + 1])]
                rp = np.array([fwd_ann(r, i, h) for i in idx])
                rb = np.array([fwd_ann(b, i, h) for i in idx])
                ok = ~np.isnan(rp) & ~np.isnan(rb)
                # strategy: portfolio inside trigger windows, else T-bills / market
                inwin = pd.Series(False, index=r.index)
                for i in valid:
                    inwin.iloc[i + 1:i + 1 + h] = True
                live = r.dropna().index
                st_tb = r.where(inwin, ret["RF"]).loc[live]
                st_mk = r.where(inwin, b).loc[live]
                var_rows.append({"threshold": thr, "hold_m": h, "series": n, "bench": bench(n),
                                 "n_events": len(pr), "events_mean_port_ann": np.mean(pr) if pr else np.nan,
                                 "events_mean_bench_ann": np.mean(mr) if mr else np.nan,
                                 "events_mean_excess": np.mean(exs) if exs else np.nan,
                                 "events_hit_rate": np.mean(np.array(exs) > 0) if exs else np.nan,
                                 "random_mean_port_ann": rp[ok].mean(), "random_mean_excess": (rp[ok] - rb[ok]).mean(),
                                 "random_hit_rate": ((rp[ok] - rb[ok]) > 0).mean(),
                                 "share_months_invested": float(inwin.loc[live].mean()),
                                 "strat_else_tbill_cagr": cagr(st_tb), "strat_else_mkt_cagr": cagr(st_mk),
                                 "always_port_cagr": cagr(r.loc[live]), "always_bench_cagr": cagr(b.loc[live]),
                                 "span": f"{live[0]}..{live[-1]}"})
    return pd.DataFrame(ev_rows), pd.DataFrame(var_rows)


def timing_cape(ret: pd.DataFrame, cape: pd.Series, names: list[str]):
    rows = []
    c = cape.dropna()
    lag = GRID["cape_lag"]
    med = {"expanding": c.expanding(120).median(), "rolling240": c.rolling(240).median()}
    for n in names:
        r = ret[n].dropna()
        for mk, m in med.items():
            cheap = (c < m).shift(lag).reindex(r.index)  # signal from CAPE at t-lag
            cheap = cheap.fillna(False).astype(bool)
            for alt in GRID["cape_else"]:
                altr = ret["RF"] if alt == "tbill" else ret[bench(n)]
                st = r.where(cheap, altr.reindex(r.index))
                d = {"series": n, "median": mk, "else": alt, "span": f"{r.index[0]}..{r.index[-1]}",
                     "share_in_quality": float(cheap.mean())}
                d.update({f"strat_{k}": v for k, v in strat_stats(st, ret["RF"]).items()})
                d.update({f"always_{k}": v for k, v in strat_stats(r, ret["RF"]).items()})
                d.update({f"bench_{k}": v for k, v in strat_stats(ret[bench(n)].reindex(r.index), ret["RF"]).items()})
                # conditional monthly returns: portfolio when cheap vs dear
                d["port_ann_when_cheap"] = r[cheap].mean() * 12
                d["port_ann_when_dear"] = r[~cheap].mean() * 12
                rows.append(d)
    return pd.DataFrame(rows)


def timing_style(ret: pd.DataFrame, names: list[str]):
    cond, strat = [], []
    for n in names:
        x = ret[[n, bench(n)]].dropna()
        lr = np.log1p(x[n]) - np.log1p(x[bench(n)])
        for L in GRID["style_lookback"]:
            past = np.expm1(lr.rolling(L).sum())
            for F in GRID["style_forward"]:
                fwd = np.expm1(lr[::-1].rolling(F).sum()[::-1].shift(-1) * 12 / F)  # months t+1..t+F
                ok = past.notna() & fwd.notna()
                uncond = fwd[ok].mean()
                for X in GRID["style_threshold"]:
                    for direction in ("reversal_after_under", "momentum_after_over"):
                        sig = (past <= -X) if direction.startswith("rev") else (past >= X)
                        f = fwd[ok & sig]
                        cond.append({"series": n, "lookback_m": L, "threshold": X, "rule": direction,
                                     "forward_m": F, "n_months": len(f),
                                     "n_episodes": int((sig & ~sig.shift(1, fill_value=False))[ok].sum()),
                                     "mean_fwd_excess": f.mean(), "hit_rate": (f > 0).mean() if len(f) else np.nan,
                                     "uncond_fwd_excess": uncond, "diff_vs_uncond": f.mean() - uncond})
            for X in GRID["style_threshold"]:
                for direction in ("reversal_after_under", "momentum_after_over"):
                    sig = (past <= -X) if direction.startswith("rev") else (past >= X)
                    pos = sig.shift(1).fillna(False).astype(bool)
                    st = x[n].where(pos, x[bench(n)]).iloc[L:]
                    strat.append({"series": n, "lookback_m": L, "threshold": X, "rule": direction,
                                  "share_in_corner": float(pos.iloc[L:].mean()), "strat_cagr": cagr(st),
                                  "always_corner_cagr": cagr(x[n].iloc[L:]), "bench_cagr": cagr(x[bench(n)].iloc[L:]),
                                  "span": f"{st.index[0]}..{st.index[-1]}"})
    return pd.DataFrame(cond), pd.DataFrame(strat)


def timing_spread(ret: pd.DataFrame, extra: dict, names: list[str]):
    rows, cond = [], []
    mh = GRID["spread_min_hist"]
    for sk in ("spread_q", "spread_broad"):
        sp = extra[sk].dropna()
        pct = pd.Series([np.nan] * mh + [(sp.iloc[:i] < sp.iloc[i]).mean() for i in range(mh, len(sp))],
                        index=sp.index)
        pct_l = pct.shift(1)  # known at the end of t-1
        for n in names:
            x = ret[[n, bench(n)]].dropna()
            p = pct_l.reindex(x.index)
            live = p.dropna().index
            lr = np.log1p(x[n]) - np.log1p(x[bench(n)])
            fwd = np.expm1(lr[::-1].rolling(36).sum()[::-1] * 12 / 36)  # months t..t+35 (p known at t-1)
            for lo, hi, lab in ((0, 1 / 3, "narrow (bottom third)"), (1 / 3, 2 / 3, "middle"), (2 / 3, 1.01, "wide (top third)")):
                m = (p >= lo) & (p < hi) & fwd.notna()
                cond.append({"spread": sk, "series": n, "bucket": lab, "n_months": int(m.sum()),
                             "mean_fwd36_excess": fwd[m].mean(), "hit_rate": (fwd[m] > 0).mean()})
            qual = "OP_Hi30_VW" if n.endswith("_VW") else "OP_Hi30_EW"
            for thr in GRID["spread_pct"]:
                for alt in ("market", "quality_only"):
                    altr = x[bench(n)] if alt == "market" else ret[qual].reindex(x.index)
                    on = (p >= thr).loc[live]
                    st = x[n].loc[live].where(on, altr.loc[live])
                    rows.append({"spread": sk, "series": n, "pct_threshold": thr, "else": alt,
                                 "span": f"{live[0]}..{live[-1]}", "share_in_corner": float(on.mean()),
                                 "strat_cagr": cagr(st), "always_corner_cagr": cagr(x[n].loc[live]),
                                 "bench_cagr": cagr(x[bench(n)].loc[live]), "alt_cagr": cagr(altr.loc[live]),
                                 "strat_maxdd": maxdd(st)})
    return pd.DataFrame(rows), pd.DataFrame(cond)


# ----------------------------------------------------------------------------- BRK alpha
def ols_nw(y: np.ndarray, X: np.ndarray, lags: int = 6):
    X = np.column_stack([np.ones(len(y)), X])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ beta
    xtx_inv = np.linalg.inv(X.T @ X)
    S = (X * e[:, None]).T @ (X * e[:, None])
    for L in range(1, lags + 1):
        w = 1 - L / (lags + 1)
        G = (X[L:] * e[L:, None]).T @ (X[:-L] * e[:-L, None])
        S += w * (G + G.T)
    V = xtx_inv @ S @ xtx_inv
    se = np.sqrt(np.diag(V))
    r2 = 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean()))
    return beta, beta / se, r2


def brk_alpha(fac: pd.DataFrame, brk: pd.Series) -> pd.DataFrame:
    df = fac.join(brk.rename("BRK"), how="inner").dropna(subset=["BRK", "MKT_RF", "SMB", "HML", "UMD", "QMJ", "BAB"])
    df["ex"] = df["BRK"] - df["RF"]
    models = {"CAPM": ["MKT_RF"], "FF3+UMD": ["MKT_RF", "SMB", "HML", "UMD"],
              "FF3+UMD+BAB+QMJ": ["MKT_RF", "SMB", "HML", "UMD", "BAB", "QMJ"]}
    pers = [("full", "1984-12", "2099-12"), ("1985-89", "1984-12", "1989-12"), ("1990s", "1990-01", "1999-12"),
            ("2000s", "2000-01", "2009-12"), ("2010s", "2010-01", "2019-12"), ("2020s", "2020-01", "2099-12"),
            ("pre-2000", "1984-12", "1999-12"), ("2000+", "2000-01", "2099-12"), ("2012+", "2012-01", "2099-12")]
    rows = []
    for lab, a, b in pers:
        sub = sl(df, a, b)
        for mn, cols in models.items():
            beta, t, r2 = ols_nw(sub["ex"].values, sub[cols].values)
            d = {"period": lab, "model": mn, "months": len(sub), "start": str(sub.index[0]), "end": str(sub.index[-1]),
                 "brk_cagr": cagr(sub["BRK"]), "mkt_cagr": cagr(sub["MKT_RF"] + sub["RF"]),
                 "alpha_ann": beta[0] * 12, "alpha_t": t[0], "r2": r2}
            for c, bb, tt in zip(cols, beta[1:], t[1:]):
                d[f"b_{c}"] = bb
                d[f"t_{c}"] = tt
            rows.append(d)
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- report
def pct(x, d=1):
    return "" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x * 100:.{d}f}%"


def md_table(df: pd.DataFrame, fmt: dict | None = None) -> str:
    fmt = fmt or {}
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            f = fmt.get(c)
            if f == "pct":
                cells.append(pct(v))
            elif f == "f2":
                cells.append("" if pd.isna(v) else f"{v:.2f}")
            elif f == "f0":
                cells.append("" if pd.isna(v) else f"{v:.0f}")
            else:
                cells.append(str(v) if not (isinstance(v, float) and np.isnan(v)) else "")
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def pivot_excess(tab: pd.DataFrame, names: list[str], value="excess") -> pd.DataFrame:
    p = tab.pivot_table(index="period", columns="series", values=value, sort=False)
    p = p[[n for n in names if n in p.columns]]
    return p.reset_index()


FINDINGS = '''This reading of the 2026-12-08 run is kept in the script (`FINDINGS`): update it when a rerun
changes the numbers. Data end: French / AQR 2026-09, Shiller 2026-12, BRK-A 2026-12.

Names: `OP_Hi30` = top 30% by operating profitability (FF, 1963+); `AQR_P10` = AQR top quality
decile (1957+); `Q32big` = big caps (above NYSE median) in the top OP quartile; `BM_Hi30` = top 30%
B/M (1926+); `QV25wide` = top 2 B/M quintiles x top 2 OP quintiles (4 cells of the 25 BE/ME x OP
sort, ~200 firms); `QV25top3x3` = top 3 x top 3 quintiles (~800 firms); `QV32bigwide` = big caps,
top 2 B/M quartiles x top 2 OP quartiles (~100 firms: the investable "quality + cheap");
`QV25` / `QV32big` = the single extreme corner cells (2-70 and 1-19 firms: too few to mean
anything, reported only for completeness); `QDEAR25` = high OP, lowest B/M quintile. `_VW` vs the
CRSP VW market, `_EW` vs the EW market of the same file's universe. Gross returns, no costs.

## Verdict

1. **Quality alone (long-only) beats the market by a little, almost always, and lost in few eras.**
   1963-2026: OP top 30% VW 12.2%/yr vs market 10.9% (+1.4%), with a slightly smaller max drawdown
   (-48% vs -50%); AQR's top quality decile +0.8% (1963+) / +1.3% (1957+); big-cap top OP quartile
   +0.9%. OP top 30% VW beat the market in 6 of 7 decades; it lost only in the 1970s (-0.3%) and in
   the 1973-81 stagflation (-1.2%). AQR P10 lost in the 1970s (-1.0%), the 1980s (-0.3%) and the
   2020s (-2.5%) and won big in the 1950s/60s and the 1990s (+4.6%). The 120-month rolling excess
   of OP top 30% VW was negative in only 12% of windows, but its median is only +1.4%/yr.
   Equal-weighted: OP top 30% EW +0.7%/yr vs the EW market (lost in the 1960s, 1970s and 1990s).
   **2012+ is not unusual for quality**: OP top 30% VW +1.3%/yr vs market (44th percentile of all
   177-month windows), AQR P10 -0.4% (13th pct). Quality kept working; it just is a small edge.
2. **Quality + cheap beats quality alone and the market over the long run, but not steadily, and it is
   in its worst stretch on record now.** 1963-2026 VW: `QV25wide` 13.7%/yr (+2.9% vs market),
   `QV25top3x3` 13.3% (+2.5%), `QV32bigwide` 13.0% (+2.2%), vs quality alone +0.8-1.4% and cheap
   alone (`BM_Hi30`) +3.0%. Cheapness, not quality, delivers most of the long-run premium; adding
   quality to cheap adds roughly nothing in VW (BM_Hi30 +3.0% vs QV25wide +2.9%) but cuts drawdowns
   in big caps (QV32bigwide -49% vs BM_Hi30 -61%). EW `QV25wide` +5.7%/yr vs EW market, mostly small
   firms. By decade (VW `QV25wide`): 1960s +0.7, 1970s +7.4, 1980s +3.5, 1990s +1.3, 2000s +8.6,
   2010s -4.4, 2020s +1.1. The big-cap version lost in the 1990s (-3.0), the 2010s (-1.9) and the
   2020s (-3.5). The payoff is lumpy: the 1973-81 stagflation and the 2000-02 bust (+23 to +27%/yr)
   carry much of it; in the 1995-2000 bubble the big-cap corner trailed by 7%/yr.
   **How unusual is 2012+?** For the window 2012-01..2026-09 (177 months), the excess of
   `QV32bigwide_VW` (-2.5%/yr) is lower than in 99.8% of all 583 such windows since 1963,
   `QV25top3x3_VW` (-2.0%) lower than 98%, `QV25wide_VW` (-1.6%) lower than 86% (its worst window
   ends 2020-08 at -5.1%). The 10-year windows ending in mid-2020 are the worst on record for the
   three wide quality + value variants (-3.7% to -6.8%/yr). The B/M-only portfolio, back to 1926, sits at the 17th
   percentile; its worst 14.75-year window also ends 2020-09 (-4.4%/yr), below the 1930s and the
   1990s. So yes: 2012+ is an outlier for "quality + cheap" (and for value), not for quality alone.
   The windows overlap heavily (there are only ~4 independent 15-year windows since 1963), so these
   percentiles describe how extreme the stretch is; they are not significance tests.
3. **Size explains much of our own 2012+ shortfall.** The EW market trailed the VW market by
   4.2%/yr in 2012+ (-2.5% in the 2010s, -5.6% in the 2020s), after leading by 6-9%/yr in the 1960s,
   1970s and 2000s. Our screen pool (equal-weighted, mostly mid/small caps) fought this head-wind:
   in the academic data, the EW top-OP portfolio beat the EW market in 2012+ (+1.0%) but trailed the
   VW market by 3.2%/yr. Our own EW quality pool (13.3% vs SPY 14.2%) did better than that, so its
   shortfall vs SPY is what the size head-wind alone predicts, not a failure of quality.
4. **Timing (all variants in the tables; the grid was fixed before results).**
   (a) Buying after the market fell >= 20% / 30% (7 / 4 bear markets since 1963, 10 / 5 since 1926):
   the quality + cheap corner did beat the market over the next 3-5 years on average (+3.1 to +6.1%/yr,
   hit rate 57-100%), but it does that from any start date too (random-date average +2.2 to +3.0%).
   The trigger adds maybe +1-3%/yr over a random date, on 4-7 overlapping events, i.e. no evidence.
   For quality alone (OP top 30%, AQR P10) buying after crashes was worse than a random date (-1.6 to
   +1.1% vs +1.2-1.4%): quality is defensive and lags in the rebound. As a strategy (in the corner
   only during the windows, else T-bills) every variant has a far lower CAGR than always holding the
   corner (e.g. 9.9% vs 13.7%), and "else the market" is also below always-in-the-corner.
   (b) CAPE below its trailing median -> quality, else T-bills: 5.7-7.3%/yr vs 11.7-13.7% always in
   quality; else the market: 10.5-12.1%, still below always-quality in all 20 variants. Quality
   returns were higher when CAPE was below its expanding median (15% vs 12%/yr), but CAPE has been
   above its long-run median most of the time since 1990, so the rule sat out most of the gains.
   (c) Style reversal vs momentum: after the corner trailed the market by >= 10-30% over 1-3 years,
   its next-12-month excess was higher than average (VW `QV25wide`: +3 to +38 pp above the
   unconditional +3.3%; big-cap and EW similar), and after it led, about average (momentum ~0).
   There is mean reversion in the style, but it shows up in few episodes (1-18 per cell, overlapping)
   and at 36 months it mostly fades (-4 to +12 pp). A switching rule (corner when the signal is on,
   else the market) never beat simply holding the corner: 10.7-12.0% vs 13.7% (VW), all 54 variants.
   (d) Value spread: no reliable link. Forward 36-month excess of `QV25wide_VW` is +2.4% / +2.3% /
   +3.8% by narrow / middle / wide terciles of the within-quality spread, and +0.8% / +4.0% / +3.4%
   for the broad spread; EW shows the opposite (narrow spread best). Holding the corner only when
   spreads are wide, else the market, is below always-in-the-corner in all 18 variants (-0.5 to
   -3.6%/yr); else quality-only, 14 of 18 are below and the other 4 are within +0.3%/yr. Note: the
   within-quality spread is at its 1963-2026 high (peak 2026-01; cheap high-OP stocks have never been
   this cheap relative to expensive high-OP stocks) and the broad spread is near its peaks (2000,
   2021). By the history that is not a timing signal, but it shows the 2012+ under-performance came
   from re-rating (expensive stocks got more expensive), not from the cheap corner earning less.
5. **Berkshire's alpha (BRK-A, 1984-12..2026-09).** CAPM alpha 8.1%/yr (t 2.9); with MKT, SMB, HML,
   UMD 5.7% (t 2.3); adding BAB and QMJ 2.9% (t 1.2), loadings HML 0.37, BAB 0.19, QMJ 0.25, beta
   0.87. This replicates "Buffett's Alpha": most of his excess return is exposure to cheap, safe,
   quality stocks. Alpha shrinks after 2000: 6-factor alpha 7.9%/yr before 2000 (t 1.4) vs 2.0%
   after (t 0.9); by decade 14.4% (1985-89), 7.3% (1990s), 2.2% (2000s), 3.7% (2010s), -0.9%
   (2020s); 2012+ -0.5% (t -0.2). CAPM alpha 2012+ is 3.0% (t 1.1) and BRK trailed the market
   (13.5% vs 14.9%). (BRK-A monthly prices on EODHD start in 1984-11, so 1965-84, his best years,
   are not in the regression.)

## Bottom line for the user (long-only)

- Over 60-100 years, "quality" alone is a modest, steady edge (+1-1.5%/yr VW, rarely negative over 10
  years); "quality + cheap" is a larger edge (+2-3%/yr VW) that comes in bursts (1970s, 2000-02) and
  can lag for 10-15 years. 2012-2026 is the worst such stretch for the combination since 1963, not a
  representative sample; it is also a period where the EW market lost 4%/yr to the VW market.
- None of the timing rules (drawdown, CAPE, style reversal/momentum, value spread; 138 strategy
  variants) beats simply holding the quality + cheap portfolio by more than noise: 134 are below it,
  4 spread variants that switch between it and quality-only are within +0.3%/yr. The only robust pattern is that
  the style mean-reverts after long under-performance, which argues for staying invested (or
  rebalancing into it), not for waiting.
- Caveats: gross returns with annual June rebalancing; the EW and small-cap corners are not
  investable at scale; the extreme single cells hold too few firms; French OP is profits over book
  equity (not our 0-9 quality score); percentiles of overlapping windows are descriptive. The
  wide corners (`QV25wide`, `QV25top3x3`, `QV32bigwide`, `Q32big`) were added after the first run
  showed that the single extreme cells hold 1-70 firms; the timing grid was not changed.'''


def write_summary(t_dec, t_reg, t_fac, roll_sum, dd_var, cape_t, style_c, style_s, spr_s, spr_c, brk, ret, cnt_t):
    L = ["# Long-history tests: quality, quality + cheap and buy-low timing (French / AQR / Shiller)", "",
         "Script: `scripts/long_history_factors.py` (sources, definitions and method in its docstring).",
         f"Data: French library (CRSP to {ret.index.max()}), AQR QMJ / BAB / quality deciles, Shiller CAPE, "
         "EODHD BRK-A monthly. Returns are gross, monthly, rebalanced each June; EW portfolios are compared "
         "with the EW market of the same file's universe, VW with the CRSP VW market.", "", FINDINGS, "",
         "## Tables (generated)", ""]
    vwshow = ["AQR_P10_VW", "OP_Hi30_VW", "Q32big_VW", "BM_Hi30_VW", "QV25top3x3_VW", "QV25wide_VW", "QV32bigwide_VW",
              "QV25_VW", "QV32big_VW", "QDEAR25_VW"]
    ewshow = ["OP_Hi30_EW", "Q32big_EW", "BM_Hi30_EW", "QV25top3x3_EW", "QV25wide_EW", "QV32bigwide_EW", "QV25_EW",
              "QV32small_EW", "QDEAR25_EW"]
    pf = {c: "pct" for c in vwshow + ewshow + ["MKT_VW"]}
    mk = t_dec[t_dec.series == "OP_Hi30_VW"][["period", "bench_cagr"]].rename(columns={"bench_cagr": "MKT_VW"})
    mk2 = t_dec[t_dec.series == "BM_Hi30_VW"][["period", "bench_cagr"]].rename(columns={"bench_cagr": "MKT_VW"})
    mkt = pd.concat([mk2[~mk2.period.isin(mk.period)], mk])
    L += ["### Number of firms per portfolio (French files, July of each year)", "",
          md_table(cnt_t, {c: "f0" for c in cnt_t.columns if c != "portfolio"}), ""]
    L += ["### Market (CRSP VW) CAGR by decade", "", md_table(mkt, {"MKT_VW": "pct"}), ""]
    ew = []
    for lab, a0, b0 in PERIODS[4:] + [("2012+", "2012-01", "2099-12"), ("1963+", "1963-07", "2099-12")]:
        x = sl(ret, a0, b0)
        ew.append({"period": lab, "EW market (OP universe)": cagr(x["OP_Hi30_EWMKT"]), "VW market": cagr(x["MKT_VW"]),
                   "EW - VW": cagr(x["OP_Hi30_EWMKT"]) - cagr(x["MKT_VW"])})
    ew = pd.DataFrame(ew)
    L += ["### Size headwind: EW market vs VW market (CAGR)", "",
          md_table(ew, {c: "pct" for c in ew.columns if c != "period"}), ""]
    L += ["### Value-weighted: excess CAGR vs the VW market, by decade", "",
          md_table(pivot_excess(t_dec, vwshow), pf), ""]
    L += ["### Value-weighted: CAGR by decade", "", md_table(pivot_excess(t_dec, vwshow, "cagr"), pf), ""]
    L += ["### Equal-weighted: excess CAGR vs the EW market of the same universe, by decade", "",
          md_table(pivot_excess(t_dec, ewshow), pf), ""]
    L += ["### Regimes: excess CAGR (VW vs VW market; EW vs EW market)", "",
          md_table(pivot_excess(t_reg, vwshow + ewshow), pf), ""]
    L += ["### Long-short factors: mean annual return by decade (t-stat in the CSV)", "",
          md_table(t_fac.pivot_table(index="period", columns="factor", values="mean_ann", sort=False).reset_index(),
                   {c: "pct" for c in ["HML", "RMW", "CMA", "UMD", "QMJ", "BAB"]}), ""]
    L += ["### How unusual is the last window? Rolling annualised excess vs market", "",
          "pct_rank_of_last = share of all historical windows with a lower excess than the window ending at the last month.", "",
          md_table(roll_sum[["series", "window_m", "n_windows", "last_window", "last_excess", "pct_rank_of_last", "median",
                             "p10", "p90", "min", "min_end", "share_negative"]],
                   {c: "pct" for c in ["last_excess", "median", "p10", "p90", "min", "share_negative", "pct_rank_of_last"]}), ""]
    L += ["### Timing (a): after a market drawdown >= 20% / 30% (one trigger per bear market)", "",
          md_table(dd_var[["threshold", "hold_m", "series", "n_events", "events_mean_port_ann", "events_mean_bench_ann",
                           "events_mean_excess", "events_hit_rate", "random_mean_port_ann", "random_mean_excess",
                           "share_months_invested", "strat_else_tbill_cagr", "strat_else_mkt_cagr", "always_port_cagr",
                           "always_bench_cagr", "span"]],
                   {c: "pct" for c in ["threshold", "events_mean_port_ann", "events_mean_bench_ann", "events_mean_excess",
                                       "events_hit_rate", "random_mean_port_ann", "random_mean_excess", "share_months_invested",
                                       "strat_else_tbill_cagr", "strat_else_mkt_cagr", "always_port_cagr", "always_bench_cagr"]}), ""]
    L += ["### Timing (b): CAPE below its trailing median -> quality portfolio, else T-bills / market", "",
          md_table(cape_t[["series", "median", "else", "span", "share_in_quality", "strat_cagr", "strat_sharpe", "strat_maxdd",
                           "always_cagr", "always_sharpe", "always_maxdd", "bench_cagr", "bench_sharpe",
                           "port_ann_when_cheap", "port_ann_when_dear"]],
                   {c: "pct" for c in ["share_in_quality", "strat_cagr", "strat_maxdd", "always_cagr", "always_maxdd",
                                       "bench_cagr", "port_ann_when_cheap", "port_ann_when_dear"]} |
                   {c: "f2" for c in ["strat_sharpe", "always_sharpe", "bench_sharpe"]}), ""]
    L += ["### Timing (c): style reversal / momentum of the quality+cheap corner (forward annualised excess vs market)", "",
          md_table(style_c, {c: "pct" for c in ["threshold", "mean_fwd_excess", "hit_rate", "uncond_fwd_excess", "diff_vs_uncond"]}), "",
          "Switching strategy (corner next month if the signal is on, else the market):", "",
          md_table(style_s, {c: "pct" for c in ["threshold", "share_in_corner", "strat_cagr", "always_corner_cagr", "bench_cagr"]}), ""]
    L += ["### Timing (d): value spread", "", "Forward 36-month annualised excess of the corner vs market by spread tercile (expanding percentile):", "",
          md_table(spr_c, {c: "pct" for c in ["mean_fwd36_excess", "hit_rate"]}), "",
          "Strategy: corner when the spread percentile >= threshold, else the market / quality-only (OP top 30%):", "",
          md_table(spr_s, {c: "pct" for c in ["pct_threshold", "share_in_corner", "strat_cagr", "always_corner_cagr", "bench_cagr",
                                              "alt_cagr", "strat_maxdd"]}), ""]
    bt = brk[brk.model == "FF3+UMD+BAB+QMJ"][["period", "months", "brk_cagr", "mkt_cagr", "alpha_ann", "alpha_t", "r2",
                                             "b_MKT_RF", "b_SMB", "b_HML", "b_UMD", "b_BAB", "b_QMJ"]]
    L += ["### Berkshire (BRK-A) alpha: MKT, SMB, HML, UMD, BAB, QMJ (Newey-West t)", "",
          md_table(bt, {"brk_cagr": "pct", "mkt_cagr": "pct", "alpha_ann": "pct", "alpha_t": "f2", "r2": "f2",
                        **{c: "f2" for c in bt.columns if c.startswith("b_")}}), "",
          "CAPM and FF3+UMD alphas:", "",
          md_table(brk[brk.model != "FF3+UMD+BAB+QMJ"][["period", "model", "alpha_ann", "alpha_t", "r2"]],
                   {"alpha_ann": "pct", "alpha_t": "f2", "r2": "f2"}), ""]
    (OUT / "summary.md").write_text("\n".join(L) + "\n")
    print("wrote", OUT / "summary.md")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw-dir", required=True, type=Path, help="where the downloads live (ff/, aqr/, shiller/, eodhd/)")
    ap.add_argument("--download", action="store_true", help="(re)download all sources first")
    a = ap.parse_args()
    if a.download:
        download(a.raw_dir)
    OUT.mkdir(parents=True, exist_ok=True)
    ret, fac, extra = load(a.raw_dir)
    print("returns", ret.index.min(), ret.index.max(), "factors", fac.index.min(), fac.index.max())
    keep = ["RF", "MKT_VW"] + VW_SERIES + EW_SERIES + sorted({bench(n) for n in EW_SERIES})
    ret[keep].to_csv(OUT / "monthly_returns.csv", float_format="%.6f")

    t_dec = period_table(ret, VW_SERIES + EW_SERIES, PERIODS)
    t_reg = period_table(ret, VW_SERIES + EW_SERIES, REGIMES)
    t_fac = factor_table(fac, PERIODS + REGIMES)
    t_dec.to_csv(OUT / "by_decade.csv", index=False, float_format="%.5f")
    t_reg.to_csv(OUT / "by_regime.csv", index=False, float_format="%.5f")
    t_fac.to_csv(OUT / "factors_by_decade.csv", index=False, float_format="%.5f")

    roll_names = ["AQR_P10_VW", "OP_Hi30_VW", "Q32big_VW", "BM_Hi30_VW", "QV25top3x3_VW", "QV25wide_VW",
                  "QV32bigwide_VW", "QV25_VW", "OP_Hi30_EW", "QV25top3x3_EW", "QV25wide_EW"]
    n2012 = len(ret.loc[pd.Period("2012-01", "M"):])  # the window of our own 2012+ backtests
    roll, roll_sum = rolling_excess(ret, roll_names, windows=(120, n2012))
    roll.to_csv(OUT / "rolling_excess.csv", float_format="%.5f")
    roll_sum.to_csv(OUT / "rolling_excess_summary.csv", index=False, float_format="%.5f")

    tnames = ["QV25top3x3_VW", "QV25wide_VW", "QV32bigwide_VW", "OP_Hi30_VW", "AQR_P10_VW", "BM_Hi30_VW", "QV25wide_EW"]
    dd_ev, dd_var = timing_drawdown(ret, tnames)
    dd_ev.to_csv(OUT / "timing_a_drawdown_events.csv", index=False, float_format="%.5f")
    dd_var.to_csv(OUT / "timing_a_drawdown.csv", index=False, float_format="%.5f")
    cape_t = timing_cape(ret, extra["cape"], ["OP_Hi30_VW", "AQR_P10_VW", "Q32big_VW", "QV25wide_VW", "QV32bigwide_VW"])
    cape_t.to_csv(OUT / "timing_b_cape.csv", index=False, float_format="%.5f")
    style_c, style_s = timing_style(ret, ["QV25wide_VW", "QV32bigwide_VW", "QV25wide_EW"])
    style_c.to_csv(OUT / "timing_c_style_conditional.csv", index=False, float_format="%.5f")
    style_s.to_csv(OUT / "timing_c_style_strategy.csv", index=False, float_format="%.5f")
    spr_s, spr_c = timing_spread(ret, extra, ["QV25wide_VW", "QV32bigwide_VW", "QV25wide_EW"])
    spr_s.to_csv(OUT / "timing_d_spread_strategy.csv", index=False, float_format="%.5f")
    spr_c.to_csv(OUT / "timing_d_spread_conditional.csv", index=False, float_format="%.5f")
    pd.DataFrame({"spread_q": extra["spread_q"], "spread_broad": extra["spread_broad"]}).to_csv(
        OUT / "value_spreads.csv", float_format="%.5f")
    brk = brk_alpha(fac, extra["brk"])
    brk.to_csv(OUT / "brk_alpha.csv", index=False, float_format="%.5f")

    cnt = extra["counts"]
    cnt_t = pd.DataFrame({"min": cnt.min(), "median": cnt.median(), "max": cnt.max(),
                          "1975-07": cnt.loc[pd.Period("1975-07", "M")], "2000-07": cnt.loc[pd.Period("2000-07", "M")],
                          "2026-07": cnt.loc[pd.Period("2026-07", "M")]}).reset_index(names="portfolio")
    cnt_t.to_csv(OUT / "firm_counts.csv", index=False)
    write_summary(t_dec, t_reg, t_fac, roll_sum, dd_var, cape_t, style_c, style_s, spr_s, spr_c, brk, ret, cnt_t)


if __name__ == "__main__":
    main()
