import argparse
import csv
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

from charts import plot_kiosks, plot_roundups
from synthetic_data import APP_END, APP_START, DEFAULT_AS_OF, SEED, seed_database

ROOT = Path(__file__).resolve().parent
SQL_DIR = ROOT / 'sql'


def export_query(db, name, parameters, output_dir):
    sql = (SQL_DIR / f'{name}.sql').read_text(encoding='utf-8')
    cursor = db.execute(sql, parameters)
    rows = cursor.fetchall()
    with (output_dir / f'{name}.csv').open('w', newline='', encoding='utf-8') as output:
        writer = csv.writer(output)
        writer.writerow(column[0] for column in cursor.description)
        writer.writerows(rows)
    return [dict(row) for row in rows]


def rub(amount_minor):
    return f'RUB {amount_minor / 100:,.2f}'


def write_findings(path, monthly, weekly, exceptions, as_of):
    first_month, last_month = monthly[0], monthly[-1]
    last_week = weekly[-1]
    outstanding = sum(row['outstanding_minor'] for row in exceptions)
    venues = len({row['restaurant_id'] for row in exceptions})
    lines = [
        '# Donation reporting notes',
        '',
        'This synthetic example is based on the kiosk and app round-up reporting I built for a charitable foundation.',
        '',
        '## Kiosks',
        '',
        '| Month | Donation value | Donations | Average donation | Donations per 1,000 orders |',
        '| --- | ---: | ---: | ---: | ---: |',
    ]
    for row in monthly:
        lines.append(
            f"| {row['month'][:7]} | {rub(row['total_minor'])} | {row['donation_count']:,} | "
            f"{rub(row['average_minor'])} | {row['donations_per_1000_orders']:.2f} |"
        )
    lines.extend([
        '',
        f"The average donation went from {rub(first_month['average_minor'])} in January to "
        f"{rub(last_month['average_minor'])} in September. Donations per 1,000 kiosk orders "
        f"went from {first_month['donations_per_1000_orders']:.2f} to {last_month['donations_per_1000_orders']:.2f}.",
        '',
        '![Kiosk performance by month](kiosks.png)',
        '',
        '## App round-ups',
        '',
        f"In the week starting {last_week['week_start']}, {last_week['active_donors']:,} people made "
        f"{last_week['donation_count']:,} round-ups worth {rub(last_week['total_minor'])}. "
        f"The total includes {last_week['first_donations']:,} first donations and "
        f"{last_week['repeat_donations']:,} repeat donations.",
        '',
        '![Round-up performance by complete calendar week](roundups.png)',
        '',
        '## Transfers to review',
        '',
        f'As of {as_of.isoformat()}, {venues} restaurants had {len(exceptions)} overdue '
        f'months with {rub(outstanding)} outstanding. The exception list distinguishes zero transfers '
        'from partial receipts as of the cut-off.',
        '',
        '| Restaurant | Month | Expected | Received | Status |',
        '| --- | --- | ---: | ---: | --- |',
    ])
    for row in exceptions:
        lines.append(
            f"| {row['restaurant_id']} | {row['donation_month'][:7]} | {rub(row['expected_minor'])} "
            f"| {rub(row['received_minor'])} | {row['status']} |"
        )
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description='Load synthetic donations into SQLite and export query results and charts.')
    parser.add_argument('--output-dir', type=Path, default=Path('artifacts'))
    parser.add_argument('--as-of', type=date.fromisoformat, default=DEFAULT_AS_OF,
                        help='Settlement cut-off (YYYY-MM-DD)')
    parser.add_argument('--seed', type=int, default=SEED, help='Data generation seed')
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    app_period = {'period_start': APP_START.isoformat(), 'period_end': APP_END.isoformat()}
    queries = {
        'kiosk_monthly': {},
        'kiosk_amounts': {},
        'kiosk_restaurants': {},
        'roundup_weekly': app_period,
        'roundup_amounts': app_period,
        'roundup_donors': app_period,
        'settlement_exceptions': {'as_of': args.as_of.isoformat()},
    }

    with closing(sqlite3.connect(':memory:')) as db:
        db.row_factory = sqlite3.Row
        db.executescript((SQL_DIR / 'schema.sql').read_text(encoding='utf-8'))
        seed_database(db, args.seed)
        results = {name: export_query(db, name, parameters, args.output_dir)
                   for name, parameters in queries.items()}
        with closing(sqlite3.connect(args.output_dir / 'donations.sqlite')) as output_db:
            db.backup(output_db)

    monthly = [row for row in results['kiosk_monthly'] if row['region'] == 'All regions']
    weekly = results['roundup_weekly']
    write_findings(args.output_dir / 'findings.md', monthly, weekly, results['settlement_exceptions'], args.as_of)
    plot_kiosks(args.output_dir / 'kiosks.png', monthly)
    plot_roundups(args.output_dir / 'roundups.png', weekly)
    print(f'Report written to {args.output_dir.resolve()}')


if __name__ == '__main__':
    main()
