# What is known about SA's quant methodology (searched 2026-12-26)

## SA's FAQ (official, updated 2026-08)

- **Factor grades**: over 100 metrics per stock, compared with sector peers; five factors graded A+ to F.
- **Overall**: a weighted, not simple, average. Some metrics weigh more ("stronger historical predictive value"). It also uses **size and risk**, which are not in the five grades.
- **Hold cap**: the rating is capped at Hold ("Neutral") with D+ or worse in Growth, Momentum or EPS Revisions, or D- or worse in Value or Profitability.
  - It fits NVDA (momentum D+), KO (value F) and APP (value D-).
  - ICHR's profitability D+ does not trigger the cap; its momentum D+ does.
- **Updates**: daily, before the open.
- **Coverage**: about 5,600 stocks.

## Steven Cress, "Quant Q&A" (seekingalpha.com/article/4857582)

- **Z scores**: every metric (P/E, revenue growth, EPS growth, EBITDA growth, …) is a Z score of the stock's value against the sector average or median, ranging from +3 to −3.
- **Weights**: not all equal. PEG is given as an example of a higher weight. The weights have not changed since the model was created.
- **Own history**: stocks are also judged against their own 5-year averages; SA's metric pages show a 5Y Avg column. Whether that history enters the grade is not stated.

## Guo & Jame (University of Kentucky)

"Quantitative Research on Main Street: Evidence from Seeking Alpha", russelljame.com. The paper itself was not read: the site is blocked here.

- **Rating bands**, quoted as SA's own mapping: Strong Sell < 1.5 <= Sell < 2.5 <= Hold < 3.5 <= Buy < 4.5 <= Strong Buy.
- **Loadings**: the rating loads on momentum, value, profit growth, low risk and quality.

## Not found anywhere

- Numeric factor or metric weights.
- Letter-grade cutoffs.
- How size and risk enter the score.
- Any Reddit or forum reverse-engineering; the only replication found is this repo.

## Our findings that no source confirms or contradicts

- **Profitability**: the grade follows the CFO-in-dollars grade (10/10 stocks).
- **Revisions**: SA's pages show the 90-day FY1 up/down counts; the window matches.
- **Momentum**: 3M/6M/9M/1Y price return. A forum review says the same.
