# Donation reporting case study

I built dashboards for a charitable foundation to track donations through restaurant kiosks and in-app round-ups. I also used the reporting to identify gaps in restaurant transfers. This case study recreates that analysis in SQL and Python using synthetic data.

In the synthetic kiosk data, the average donation rose from RUB 27.59 in January to RUB 32.40 in September, while donations per 1,000 orders fell from 12.54 to 12.04.

## Kiosks

The monthly view shows amounts collected, donation count, average donation and donations per 1,000 kiosk orders. The restaurant ranking has a minimum of 50,000 kiosk orders when sorted by conversion.

![Monthly kiosk donation value, count, conversion and average donation](reports/kiosks.png)

The [report](reports/findings.md#transfers-to-review) lists missing and partial transfers by restaurant and collection month. SQL aggregates kiosk donations and receipts separately before checking the outstanding balance as of a selected date. This keeps split transfers from inflating the amount collected. A transfer is due on the 15th of the following month.

## App round-ups

The weekly view follows donation value, donation count, average round-up and first versus repeat donations. It includes only complete Monday–Sunday weeks. The first donation is determined from the donor's full recorded history before incomplete weeks are removed, so a returning donor who first gave in a partial week stays classified as returning.

[Round-up charts](reports/roundups.png) · [Reporting notes and transfer exceptions](reports/findings.md)

## Code and data

- [Kiosk SQL](sql/kiosk_monthly.sql) joins checkout counts and gifts at restaurant-day level before calculating monthly conversion. Separate queries provide the [amount breakdown](sql/kiosk_amounts.sql) and [restaurant ranking](sql/kiosk_restaurants.sql).
- [Round-up SQL](sql/roundup_weekly.sql) reports weekly metrics. The schema's `roundup_events` view uses `ROW_NUMBER()` to order donations by donor. Two further queries calculate [amount shares](sql/roundup_amounts.sql) and [donor rankings](sql/roundup_donors.sql).
- [Settlement SQL](sql/settlement_exceptions.sql) flags missing and partial transfers by due date.
- [Python](run_analysis.py) generates the database, runs the SQL and writes the reporting notes, charts and CSV exports. In the [generator](synthetic_data.py), restaurant traffic varies by day and site. Round-up amounts come from order totals and selected rounding increments. Donor IDs and restaurant codes are generated, and amounts are stored as integer kopecks.

## Run

Use Python 3.12 or later.

```bash
python -m pip install -r requirements.txt
python run_analysis.py
python -m unittest discover -s tests -v
```

The run writes `artifacts/findings.md`, `donations.sqlite`, the query results in CSV and the charts. The checked-in report uses seed `42` and a settlement cut-off of 31 October 2025.

```bash
python run_analysis.py --as-of 2025-11-05 --output-dir artifacts/later
```

The second run includes a late transfer for `R010` and clears that restaurant's September exception.
