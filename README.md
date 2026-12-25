# Dubai Property Price Trends

Did Dubai flat prices rise in early 2023, or did buyers just move to more expensive flats? This project checks both on 81,601 raw Dubai Land Department (DLD) transactions, using SQL and Python.

![Price trends](results/price_trends.png)

## Answer

- The simple median price per sqm rose **4.0%** from Q1 to Q2 2023.
- Compared like for like (same area, room count and off-plan or ready), the typical rise was only **1.5%**.
- The gap comes from what was sold. New off-plan launches moved some areas sharply: off-plan studios in Jumeirah Lakes Towers went from about AED 13,000 to AED 25,800 per sqm, while ready flats there barely moved.

A report that quotes only the simple median would overstate the rise.

## Method

1. **Clean in SQL** ([01_clean.sql](sql/01_clean.sql)): 81,601 raw rows become 42,133 flat sales worth AED 78.9bn.
2. **Monthly medians** ([02_monthly.sql](sql/02_monthly.sql)): price and volume by month, off-plan and ready.
3. **Like for like** ([03_like_for_like.sql](sql/03_like_for_like.sql)): 150 groups with at least 20 sales in both quarters, covering 85% of the sales. The typical change is the sales-weighted median.

| Cleaning step | Rows left |
|---|---|
| Raw export | 81,601 |
| Exact duplicates removed | 80,786 |
| Sales only | 61,046 |
| Market sales only | 59,765 |
| Residential flats with a room count | 42,561 |
| Extreme 0.5% of prices removed at each end | 42,133 |

## Areas

![Areas](results/areas.png)

These are averages, so a single large launch can move an area a long way.

## Run it

```
pip install -r requirements.txt
python analyze.py
```

The tables are written to [`results/`](results).

## Limits

- The data runs from 2 January to 26 June 2023, so Q2 is a few days short.
- Two quarters show a short-term change, not a long-term trend.
- The groups do not control for building quality, floor or view.
- The 0.5% trim and the 20-sale minimum are my choices.

**Tools:** Python (pandas, Matplotlib), SQL (SQLite)
**Data:** [DLD open data](https://dubailand.gov.ae/en/open-data/real-estate-data/), through the copy in [SaamiyaParveen/dubai-real-estate-analysis](https://github.com/SaamiyaParveen/dubai-real-estate-analysis)
