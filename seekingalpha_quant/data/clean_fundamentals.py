"""Read the cleaned yearly fundamentals (scripts/build_clean_fundamentals.py) for scoring.

clean_yearly.parquet: one row per (symbol, fiscal_end), EODHD checked against FMP and SEC.
Storage: bucket market-data, us/fundamentals/clean_yearly.parquet.
"""


def to_eodhd_layout(clean_rows, general, mcap):
    """Clean rows (dicts) -> the dict seekingalpha_quant.scoring.buffett.score reads."""
    Y = {"Income_Statement": {}, "Balance_Sheet": {}, "Cash_Flow": {}}
    for r in clean_rows:
        d = r["fiscal_end"]
        Y["Income_Statement"][d] = {"totalRevenue": r["revenue"], "operatingIncome": r["operating_income"],
                                    "grossProfit": r["gross_profit"], "netIncome": r["net_income"],
                                    "depreciationAndAmortization": r["dna"], "currency_symbol": r["currency"],
                                    "filing_date": r["filing_date"]}
        Y["Balance_Sheet"][d] = {"totalStockholderEquity": r["equity"], "totalAssets": r["total_assets"],
                                 "commonStockSharesOutstanding": r["shares"], "goodWill": r["goodwill"],
                                 "intangibleAssets": r["intangibles"], "cashAndShortTermInvestments": r["cash_st"],
                                 "shortLongTermDebtTotal": r["total_debt"], "filing_date": r["filing_date"]}
        Y["Cash_Flow"][d] = {"freeCashFlow": r["free_cf"], "capitalExpenditures": r["capex"],
                             "stockBasedCompensation": r["sbc"],
                             "totalCashFromOperatingActivities": r["operating_cf"]}
    return {"General": general, "MarketCapitalization": mcap, "yearly": Y}


def load(path):
    """{symbol: [rows]} from clean_yearly.parquet (pandas NaN -> None)."""
    import pandas as pd
    df = pd.read_parquet(path)
    df = df.astype(object).where(df.notna(), None)
    return {s: g.to_dict("records") for s, g in df.groupby("symbol")}
