# Why SA picked a stock: rationale notes

This folder holds our own notes on *why* Seeking Alpha picked a stock
(Alpha Picks, Steven Cress Top 10 lists). The notes are written in our own words.

**Full SA texts are not stored here.** This GitHub repo is public, and SA articles,
webinar transcripts and screenshots are subscriber content. Keep the verbatim
text in Supabase Storage (bucket `market-data`, private) under
`docs/seekingalpha/...`. Each file gets a `data_files` row with `kind = 'sa_transcript'`
(or `sa_article`). To read one:

```python
from seekingalpha_quant.data import supabase_db as db
text = db.download("docs/seekingalpha/webinars/2026-11-03_alpha_picks_first_pick_MU.txt").decode()
```

## What we have

| ticker | pick | source (Supabase Storage) | notes |
|---|---|---|---|
| FNF, BAC, LYG, CI, BNTX, CVX, XOM, QCOM, AMD, F | Steven Cress Top 10 for 2022 (2022-01-19) | `docs/seekingalpha/articles/2022-01-19_top_stocks_for_2022/` (screenshots + `text.md`) | [TOP10_2022.md](TOP10_2022.md) |
| ASC, VLO, ENGIY, PDD, MNSO, MOD, JXN, VRNA, HDSN, SMCI | Steven Cress Top 10 for 2023 (2023-01-05) | `docs/seekingalpha/articles/2023-01-05_top_10_stocks_for_2023/` (screenshots + `text.md`) | [TOP10_2023.md](TOP10_2023.md) |
| RELY | Alpha Picks 2026-12-15 | `docs/seekingalpha/articles/2026-12-15_rely_sending_home_bigger_profits/` (19 screenshots + `text.md`) | [RELY.md](RELY.md) (thesis, SA factor grades, and how our replica differs) |
| MU | Alpha Picks 2026-11-02 (second pick; first pick 2025-10-15) | `docs/seekingalpha/webinars/2026-11-03_alpha_picks_first_pick_MU.txt` | [MU.md](MU.md) |

## What is missing

Apart from the 2022 and 2023 Top 10, we have no rationale text for any 2022–2025 pick (MOD, BXC, POWL, STRL, AGX, CLS,
APP, SMCI, ...). The 2026-11-16 screenshots held only the portfolio tables, and SA
returns 403 to automated fetches. To add one: paste the SA pick article or webinar
transcript into a session. The session saves the text to Storage and writes a note here.
