# Shared brief for storyline research agents (today: 2026-12-19)

Goal: for ONE macro/industry storyline, estimate the next-12-month (to ~2027-12) outlook so storylines can be compared side by side.
The reader is a quant-minded individual investor who found that SA-style momentum picks work best when a STRUCTURAL demand change
drives several years of earnings upgrades (AI, GLP-1), and that plain cyclicals (energy, banks) mean-revert within a year.

## What to deliver (write to /tmp/claude-0/s/112772868339/scratchpad/storylines/<slug>.md, in Chinese, and return the same content as your final answer)
1. 一句话结论 + 推荐的可交易标的 (1-3 liquid US-listed ETFs/stocks that express the story; name the main one).
2. 现状 (as of Dec 2026): price trend over 1y/3y, valuation vs history, positioning/flows. Use web search for the latest — your training data ends ~mid-2026, so DO search for H2-2026 news and say what you could and could not confirm. Never invent figures; cite sources (URL) for every number not computed yourself.
3. 为什么是结构性的 (or why it is NOT — be honest, argue both sides).
4. 未来12个月催化剂, with dates where known (earnings, policy meetings, contract awards, elections, supply events).
5. 风险 / what would break the story.
6. 景气度信号 to track (concrete data series, release frequency, where to get it).
7. 数字 (use this exact method so storylines are comparable):
   - sigma = annualized volatility of the main instrument, from weekly log returns over the last 3 years (or since inception if shorter). Compute it yourself from price data.
   - E[R] 12m = your central expected total return, built from at least two of: (a) published 2027 strategist/analyst forecasts (consensus target vs spot), (b) carry/yield + valuation-implied base rate, (c) historical base rate of the instrument after similar setups / 12-1 momentum. Show each component.
   - SE of E[R] = uncertainty of the central estimate itself (e.g. dispersion across the forecasts/methods; or long-run mean's standard error = sigma/sqrt(years of history)). State how computed.
   - Also give: P(return < 0) under a normal approx, and a bull/base/bear table with rough probabilities.
   - One line: E[R]/sigma.

## Data access (this container)
- Python is available. Prices: Yahoo chart API works: https://query1.finance.yahoo.com/v8/finance/chart/<TICKER>?range=5y&interval=1wk&events=div,splits (send header User-Agent: research-script/1.0); use adjclose. FMP (financialmodelingprep.com) and EODHD (eodhd.com) keys are injected by the network proxy automatically — no key needed in code (e.g. https://financialmodelingprep.com/stable/historical-price-eod/full?symbol=SPY).
- Repo /home/user/SeekingAlphaQuant has a Supabase client (seekingalpha_quant/data/supabase_db.py) — you MAY read, but DO NOT write anything to Supabase or to the git repo. Write only in the storylines scratch folder.
- WebSearch is available (load it via ToolSearch "select:WebSearch"); for full pages use a web-fetch agent only if really needed. Seeking Alpha blocks bots.
- Keep it to ~1-1.5 pages. Be calibrated: wide uncertainty is fine, false precision is not.
