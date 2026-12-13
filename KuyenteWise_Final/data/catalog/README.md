# DOE energy-label catalog

Parsed from the official Philippine Energy Label (PELP) lists by `scripts/build_catalog.py`.

| File | Rows | Source list |
|---|---|---|
| aircons.csv | 165 (161 used) | Active labels as of 2026-06-30 |
| refrigerators.csv | 873 (846 used) | Active labels as of 2025-12-31 |
| fans.csv | 153 | Active labels as of 2025-06-30 |
| washers.csv | 17 | Active labels as of 2025-12-31 |
| lighting.csv | 518 | Labels issued 2023-07-01 to 2023-12-31 |

Rows whose label kWh contradicts their label watts get `data_flag` and are never used for advice.
The four flagged aircons are Hanabishi HWTFULLDCINV (3 models) and Zero ZMSB-09CVD: their monthly kWh is
3-5x what their watts imply, which looks like a typo in the source list. Report them to DOE if you can confirm.

Limits: lighting covers one half-year only (not the full market); fans are as of mid-2025; label kWh come from
standard test conditions, so real use differs. Rebuild with `python scripts/build_catalog.py <folder-with-pdfs>`.
