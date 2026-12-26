# Replica vs SA grades: fit log

- **Loss**: MSE, in grade notches (A+ = 12 … F = 0), over the 5 factor grades × 10 stocks (`sa_grades_2026-12-24.csv`).
  - Run: `python scripts/sa_grade_fit.py <snapshot.csv> --detail`.
- **Snapshot**: as of 2026-12-24 (`FMP_CACHE_DATE=2026-12-24 SNAPSHOT_AS_OF=2026-12-24`).
  - Universe: S&P 500 plus RELY / rivals / ICHR, 507 names.

| step | change | MSE | exact / ±1 | val | gro | prof | mom | rev |
|---|---|---|---|---|---|---|---|---|
| 0 | baseline (FMP sectors) | 13.24 | 8 / 20 | 9.6 | 15.6 | 28.2 | 2.2 | 10.6 |
| 1 | GICS sectors (EODHD) | 12.76 | 11 / 21 | 8.7 | 15.7 | 26.9 | 2.3 | 10.2 |
