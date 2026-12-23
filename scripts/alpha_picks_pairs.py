"""Long each Alpha Pick, short its S&P 500 peers: does the pick beat its own competitors?

No look-ahead:
- Entry: the close of the trading day AFTER SA's pick date (default; `--same-day` uses the pick-date close).
- Exit: the close of the trading day after SA's closed date (or a fixed 12 months, `--hold 12m`).
- Peer basket: S&P 500 members ON the entry date (point-in-time `index_membership`), same
  `securities.industry` if at least MIN_PEERS such members exist, else same GICS sector;
  the pick itself excluded. The basket is fixed at entry and held equal-weight buy-and-hold;
  a peer whose prices stop (delisting, merger) is closed at its last price (cash thereafter).
- Hedge ratio: 1.0 (dollar neutral), or the pick's beta to its peer basket estimated on the
  252 trading days BEFORE entry (at least 120 days, else 1.0), clipped to [0.25, 3].
Known residual bias: GICS sector / industry labels are today's (`securities`), not as of entry.
Costs, borrow fees and interest on short proceeds are ignored.

Per lot (notional 1): pair P&L_t = (L_t - 1) - h * (S_t - 1), L = pick value, S = basket value.
Portfolio: each open lot gets capital 1; daily return = sum of daily P&L / number of open lots.

--book ap|top10|all: Alpha Picks, Annual + H2 Top 10 (held until the next annual list), or both.
Writes data/steve_cress/alpha_picks_pairs_lots_<tag>.csv and _daily_<tag>.csv (tag = [book_]hold).
"""
import argparse
import io
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alpha_picks_vs_spmo as aps  # noqa: E402
from seekingalpha_quant.data import supabase_db as db  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "steve_cress")
MIN_PEERS = 3


def sp500_prices():
    files = db.select("data_files", {"path": "like.us/sp500/prices_daily/*", "select": "path"})
    px = pd.concat(pd.read_parquet(io.BytesIO(db.download(f["path"])), columns=["symbol", "date", "adj_close"])
                   for f in files)
    px["date"] = pd.to_datetime(px["date"])
    return px.dropna().pivot_table(index="date", columns="symbol", values="adj_close").sort_index()


def db_series(sid):
    rows = db.select("prices_daily", {"security_id": f"eq.{sid}", "select": "date,adj_close", "order": "date"})
    return pd.Series({pd.Timestamp(r["date"]): r["adj_close"] for r in rows if r["adj_close"]}).sort_index()


def stats(r, name):
    eq = (1 + r).cumprod()
    yrs = len(r) / 252
    return dict(variant=name, days=len(r), ann_return=eq.iloc[-1] ** (1 / yrs) - 1, ann_vol=r.std() * np.sqrt(252),
                sharpe=r.mean() / r.std() * np.sqrt(252) if r.std() else np.nan,
                max_drawdown=(eq / eq.cummax() - 1).min(), total=eq.iloc[-1] - 1)


def top10_lots():
    """Annual / H2 Top 10 names: picked = publication date, closed = the next annual list's publication
    date (the book rolls into the new list), so entry and exit are the closes of the following days."""
    p = db.select("picks", {"source": "in.(Annual Top 10,H2 Top 10)",
                            "select": "source,list_id,published_date,symbol"})
    annual = sorted({r["published_date"] for r in p if r["source"] == "Annual Top 10"})
    out = []
    for r in p:
        nxt = [a for a in annual if a > r["published_date"]]
        out.append({"ticker": r["symbol"], "picked": r["published_date"], "closed": nxt[0] if nxt else None,
                    "w": 1.0, "book": r["source"]})
    return out


def book_lots(book):
    ap_ = [dict(l, book="Alpha Picks") for l in aps.lots()]
    return {"ap": ap_, "top10": top10_lots(), "all": top10_lots() + ap_}[book]


def run(hold, same_day, sp, secs, members, spy, book="ap"):
    sym2sec = {r["symbol"]: r for r in secs.values()}
    end_all = sp.index[-1]
    excl = set(filter(None, os.environ.get("PAIRS_EXCLUDE", "").split(",")))   # robustness only
    lots = [l for l in book_lots(book) if l["ticker"] not in excl]
    rows, pnl_cols, reb_cols, reb_w = [], {}, {}, {}
    for k, l in enumerate(lots):
        meta = sym2sec.get(l["ticker"])
        if meta is None:
            continue
        s = db_series(meta["id"])
        if s.empty:
            continue
        pick = pd.Timestamp(l["picked"])
        cand = s.index[s.index >= pick] if same_day else s.index[s.index > pick]
        if len(cand) == 0:
            continue
        entry = cand[0]
        if hold == "12m":
            exit_ = entry + pd.DateOffset(years=1)
        elif l["closed"]:
            c = s.index[s.index > pd.Timestamp(l["closed"])]
            exit_ = c[0] if len(c) else s.index[-1]
        else:
            exit_ = s.index[-1]
        exit_ = min(exit_, end_all, s.index[-1])
        if exit_ <= entry:
            continue
        # point-in-time peers
        mem = {sid for sid, ivs in members.items()
               if any(st <= entry and (en is None or en > entry) for st, en in ivs)}
        same_ind = [secs[i]["symbol"] for i in mem if secs.get(i) and secs[i]["industry"] == meta["industry"]
                    and secs[i]["symbol"] != l["ticker"]]
        level = "industry"
        peers = same_ind
        if len(peers) < MIN_PEERS:
            level = "sector"
            peers = [secs[i]["symbol"] for i in mem if secs.get(i) and secs[i]["sector"] == meta["sector"]
                     and secs[i]["symbol"] != l["ticker"]]
        if entry not in sp.index:
            continue
        peers = [p for p in peers if p in sp.columns and pd.notna(sp.at[entry, p])]
        if not peers:
            continue
        days = sp.index[(sp.index >= entry) & (sp.index <= exit_)]
        Lv = s.reindex(days).ffill() / s.loc[entry]
        P = sp.loc[days, peers].ffill()          # stopped prices stay flat = closed at last price
        Sv = (P / P.iloc[0]).mean(axis=1)
        # hedge ratio from the 252 days before entry only
        pre = sp.index[sp.index < entry][-252:]
        h, nobs = 1.0, 0
        if len(pre) > 0:
            rp = s.reindex(pre).pct_change(fill_method=None)
            rb = sp.loc[pre, peers].pct_change(fill_method=None).mean(axis=1)
            d = pd.concat([rp, rb], axis=1).dropna()
            nobs = len(d)
            if nobs >= 120 and d.iloc[:, 1].var() > 0:
                h = float(np.clip(np.cov(d.iloc[:, 0], d.iloc[:, 1])[0, 1] / d.iloc[:, 1].var(), 0.25, 3))
        w = l["w"]
        for hname, hh in (("dollar", 1.0), ("beta", h)):
            pnl_cols[(k, hname)] = w * ((Lv - 1) - hh * (Sv - 1))
            # daily-rebalanced hedge: short = hh x current long value, so the pair stays neutral
            rr = (Lv.pct_change() - hh * Sv.pct_change()).iloc[1:]
            reb_cols[(k, hname + "_rebal")] = rr
            reb_w[k] = w
        spy_r = spy.reindex(days).ffill()
        rows.append(dict(book=l["book"], ticker=l["ticker"], picked=l["picked"], closed=l["closed"], weight=w, entry=entry.date(),
                         exit=days[-1].date(), level=level, n_peers=len(peers), hedge_beta=h, beta_obs=nobs,
                         long=Lv.iloc[-1] - 1, peers=Sv.iloc[-1] - 1, spy=spy_r.iloc[-1] / spy_r.iloc[0] - 1,
                         pair_dollar=(Lv.iloc[-1] - 1) - (Sv.iloc[-1] - 1),
                         pair_beta=(Lv.iloc[-1] - 1) - h * (Sv.iloc[-1] - 1),
                         pair_beta_rebal=float((1 + reb_cols[(k, "beta_rebal")]).prod() - 1)))
    lots_df = pd.DataFrame(rows)
    daily = {}
    for hname in ("dollar", "beta"):
        cols = {k: v for (k, hn), v in pnl_cols.items() if hn == hname}
        P = pd.DataFrame(cols)                              # cumulative P&L per lot, NaN when not held
        cap = pd.Series({k: lots[k]["w"] for k in cols})
        dP = P.ffill().diff()                               # daily P&L (0 after exit thanks to ffill)
        open_prev = P.shift(1).notna()                      # lot held at previous close
        dP = dP.where(open_prev, 0.0)
        capital = open_prev.mul(cap, axis=1).sum(axis=1)
        r = (dP.sum(axis=1) / capital).where(capital > 0).dropna()
        daily[hname] = r
    for hname in ("dollar_rebal", "beta_rebal"):
        R = pd.DataFrame({k: v for (k, hn), v in reb_cols.items() if hn == hname})
        W = R.notna().mul(pd.Series(reb_w), axis=1)
        daily[hname] = ((R.fillna(0) * W).sum(axis=1) / W.sum(axis=1)).where(W.sum(axis=1) > 0).dropna()
    return lots_df, daily


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hold", choices=["sa", "12m"], default="sa")
    ap.add_argument("--same-day", action="store_true")
    ap.add_argument("--book", choices=["ap", "top10", "all"], default="ap",
                    help="ap = Alpha Picks, top10 = Annual + H2 Top 10, all = both")
    a = ap.parse_args()

    secs = {r["id"]: r for r in db.select("securities", {"market": "eq.US", "select": "id,symbol,sector,industry"})}
    mem_rows = db.select("index_membership", {"index_code": "eq.SP500", "select": "security_id,start_date,end_date"})
    by_id = {}   # security_id -> [(start, end or None), ...]
    for m in mem_rows:
        by_id.setdefault(m["security_id"], []).append(
            (pd.Timestamp(m["start_date"]), pd.Timestamp(m["end_date"]) if m["end_date"] else None))
    sp = sp500_prices()
    spy = db_series(db.security_ids("US")["SPY"])

    lots_df, daily = run(a.hold, a.same_day, sp, secs, by_id, spy, a.book)
    tag = f"{a.hold}{'_sameday' if a.same_day else ''}"
    if a.book != "ap":
        tag = f"{a.book}_{tag}"
    tag += os.environ.get("PAIRS_TAG", "")
    lots_df = lots_df.sort_values(["picked", "ticker", "closed"], na_position="last")
    lots_df.to_csv(os.path.join(OUT, f"alpha_picks_pairs_lots_{tag}.csv"), index=False, float_format="%.4f")
    dd = pd.DataFrame(daily)
    dd["spy"] = spy.pct_change(fill_method=None).reindex(dd.index)
    dd.to_csv(os.path.join(OUT, f"alpha_picks_pairs_daily_{tag}.csv"), float_format="%.6f")
    print(lots_df.groupby("book").size().to_dict())
    print(f"variant {tag}: {len(lots_df)} lots, {dd.index[0].date()} -> {dd.index[-1].date()}")
    print(lots_df["level"].value_counts().to_dict(), "median peers", int(lots_df["n_peers"].median()),
          "median hedge beta", round(lots_df["hedge_beta"].median(), 2))
    for c in ("long", "peers", "spy", "pair_dollar", "pair_beta", "pair_beta_rebal"):
        x = lots_df[c]
        print(f"  per lot {c:12} mean {x.mean():+.3f} median {x.median():+.3f} win {np.mean(x > 0):.0%}")
    for h in ("dollar", "beta", "dollar_rebal", "beta_rebal"):
        r = dd[h].dropna()
        st = stats(r, h)
        sp_ = dd["spy"].reindex(r.index).fillna(0)
        b = np.cov(r, sp_)[0, 1] / sp_.var()
        print(f"  portfolio {h:6} ann {st['ann_return']:+.1%} vol {st['ann_vol']:.1%} sharpe {st['sharpe']:.2f} "
              f"maxDD {st['max_drawdown']:.1%} total {st['total']:+.1%} beta_to_SPY {b:+.2f} "
              f"corr {r.corr(dd['spy']):+.2f}")
    s = stats(dd["spy"].dropna(), "spy")
    print(f"  SPY same days ann {s['ann_return']:+.1%} vol {s['ann_vol']:.1%} sharpe {s['sharpe']:.2f} maxDD {s['max_drawdown']:.1%}")


if __name__ == "__main__":
    main()
