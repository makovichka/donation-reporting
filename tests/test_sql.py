import sqlite3
import unittest
from pathlib import Path

SQL_DIR = Path(__file__).resolve().parents[1] / 'sql'


class DonationQueriesTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.executescript((SQL_DIR / 'schema.sql').read_text(encoding='utf-8'))
        self.db.executemany('INSERT INTO restaurants VALUES (?, ?)', [
            ('R001', 'Moscow'), ('R002', 'St Petersburg'), ('R003', 'Moscow'),
        ])

    def donate(self, *rows):
        self.db.executemany(
            'INSERT INTO donations (donation_date, channel, restaurant_id, donor_id, amount_minor) '
            'VALUES (?, ?, ?, ?, ?)', rows,
        )

    def query(self, name, **parameters):
        sql = (SQL_DIR / f'{name}.sql').read_text(encoding='utf-8')
        return self.db.execute(sql, parameters).fetchall()

    def test_kiosk_conversion_keeps_orders_on_zero_donation_days(self):
        self.db.executemany('INSERT INTO kiosk_checkout_daily VALUES (?, ?, ?)', [
            ('R001', '2025-01-01', 100), ('R001', '2025-01-02', 900), ('R002', '2025-01-01', 2000),
        ])
        self.donate(
            ('2025-01-01', 'Kiosk', 'R001', None, 1000),
            ('2025-01-01', 'Kiosk', 'R001', None, 2000),
            ('2025-01-01', 'App round-up', None, 'D001', 5000),
        )
        rows = {r['region']: r for r in self.query('kiosk_monthly')}
        self.assertEqual(rows['All regions']['orders'], 3000)
        self.assertAlmostEqual(rows['All regions']['donations_per_1000_orders'], 2 / 3)
        self.assertEqual(rows['Moscow']['donations_per_1000_orders'], 2)
        self.assertEqual(rows['Moscow']['average_minor'], 1500)
        self.assertIsNone(rows['St Petersburg']['average_minor'])

    def test_complete_weeks_and_first_donation_rank(self):
        self.donate(
            ('2025-03-26', 'App round-up', None, 'D001', 100),
            ('2025-03-31', 'App round-up', None, 'D001', 200),
            ('2025-04-04', 'App round-up', None, 'D002', 500),
            ('2025-04-04', 'App round-up', None, 'D002', 2000),
            ('2025-04-06', 'App round-up', None, 'D003', 4000),
            ('2025-04-07', 'App round-up', None, 'D003', 500),
        )
        params = {'period_start': '2025-03-26', 'period_end': '2025-04-09'}
        weekly = self.query('roundup_weekly', **params)
        self.assertEqual(len(weekly), 1)
        week = weekly[0]
        self.assertEqual(week['week_start'], '2025-03-31')
        self.assertEqual((week['donation_count'], week['active_donors']), (4, 3))
        self.assertEqual((week['first_donations'], week['repeat_donations']), (2, 2))
        bands = self.query('roundup_amounts', **params)
        self.assertEqual([r['label'] for r in bands], ['Under 10', '10–24', '25–49'])
        self.assertAlmostEqual(sum(r['value_share_pct'] for r in bands), 100)
        self.assertEqual(self.query('roundup_donors', **params)[0]['donor_id'], 'D003')

    def test_settlements_sum_split_payments_and_use_the_cutoff(self):
        self.donate(
            ('2025-01-03', 'Kiosk', 'R001', None, 1000),
            ('2025-01-08', 'Kiosk', 'R001', None, 2100),
            ('2025-01-10', 'Kiosk', 'R002', None, 4000),
            ('2025-01-15', 'Kiosk', 'R003', None, 2000),
            ('2025-02-01', 'Kiosk', 'R003', None, 3000),
            ('2025-01-12', 'App round-up', None, 'D001', 1000),
        )
        self.db.executemany(
            'INSERT INTO settlements (restaurant_id, donation_month, settled_on, amount_minor) '
            'VALUES (?, ?, ?, ?)', [
                ('R001', '2025-01-01', '2025-02-10', 1000),
                ('R001', '2025-01-01', '2025-02-12', 2100),
                ('R002', '2025-01-01', '2025-02-15', 1000),
                ('R002', '2025-01-01', '2025-02-18', 3000),
            ],
        )
        self.assertEqual(self.query('settlement_exceptions', as_of='2025-02-14'), [])
        due = self.query('settlement_exceptions', as_of='2025-02-15')
        self.assertEqual([(r['restaurant_id'], r['status'], r['outstanding_minor']) for r in due], [
            ('R002', 'partial', 3000), ('R003', 'missing', 2000),
        ])
        paid = self.query('settlement_exceptions', as_of='2025-02-18')
        self.assertEqual([r['restaurant_id'] for r in paid], ['R003'])
