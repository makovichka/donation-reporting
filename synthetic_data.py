import math
import random
from datetime import date, timedelta
from sqlite3 import Connection

START = date(2025, 1, 1)
END = date(2025, 9, 30)
APP_START = date(2025, 3, 26)
APP_END = date(2025, 9, 24)
PROMPT_CHANGE = date(2025, 6, 20)
DEFAULT_AS_OF = date(2025, 10, 31)
SEED = 42


def build_restaurants() -> list[tuple[str, str]]:
    regions = ['Moscow'] * 21 + ['St Petersburg'] * 11 + ['Other regions'] * 16
    return [(f'R{number:03d}', region) for number, region in enumerate(regions, 1)]


def kiosk_days(restaurants, rng: random.Random):
    profiles = [
        (restaurant_id, rng.lognormvariate(math.log(420), 0.42), rng.uniform(0.008, 0.019),
         PROMPT_CHANGE + timedelta(days=rng.randint(0, 12)))
        for restaurant_id, _ in restaurants
    ]
    weekday_traffic = (0.87, 0.9, 0.96, 1.0, 1.12, 1.29, 1.18)
    month_traffic = (0.92, 0.94, 1.01, 1.03, 1.06, 1.04, 0.98, 1.01, 1.06, 1.09, 1.04, 1.2)
    for days_since_start in range((END - START).days + 1):
        day = START + timedelta(days=days_since_start)
        traffic = weekday_traffic[day.weekday()] * month_traffic[day.month - 1]
        for restaurant_id, daily_orders, base_rate, rollout_day in profiles:
            revised = day >= rollout_day
            orders = max(1, round(daily_orders * traffic * rng.uniform(0.82, 1.2)))
            rate = base_rate * (0.94 if revised else 1) * rng.uniform(0.8, 1.2)
            count = rng.binomialvariate(orders, rate)
            amounts = (1500, 3000, 5000, 10000) if revised else (1000, 2000, 5000, 10000)
            weights = (39, 38, 17, 6) if revised else (37, 36, 21, 6)
            gifts = rng.choices(amounts, weights=weights, k=count)
            yield restaurant_id, day.isoformat(), orders, gifts


def roundup_donations(rng: random.Random):
    period_length = (APP_END - APP_START).days + 1
    donor_profiles = sorted(
        (rng.randrange(period_length // 2), f'D{number:05d}', min(rng.paretovariate(2), 14))
        for number in range(1, 6801)
    )
    active_ids, active_weights = [], []
    next_donor = 0
    for days_since_start in range(period_length):
        day = APP_START + timedelta(days=days_since_start)
        day_key = day.isoformat()
        while next_donor < len(donor_profiles) and donor_profiles[next_donor][0] <= days_since_start:
            _, donor_id, weight = donor_profiles[next_donor]
            active_ids.append(donor_id)
            active_weights.append(weight)
            next_donor += 1
        app_orders = round(15_000 * (1.24 if day.weekday() >= 5 else 1) * rng.uniform(0.86, 1.14))
        app_rate = (0.0042 + 0.002 * min(days_since_start / 100, 1)) * rng.uniform(0.83, 1.19)
        donors = rng.choices(active_ids, weights=active_weights, k=rng.binomialvariate(app_orders, app_rate))
        for donor_id in donors:
            basket = round(rng.lognormvariate(math.log(580), 0.44))
            if rng.random() < 0.72:
                basket = basket // 10 * 10 + rng.choice((0, 5, 9, 9))
            increment = rng.choices((10, 50, 100, 500), weights=(47, 31, 19, 3))[0]
            top_up = -basket % increment
            if top_up:
                yield day_key, 'App round-up', None, donor_id, top_up * 100


def settlement_rows(db: Connection, rng: random.Random):
    missing_ranges = {'R007': (4, 8), 'R019': (7, 8), 'R031': (7, 9), 'R042': (6, 8)}
    partial_months = {('R014', 6): 0.8, ('R022', 8): 0.61, ('R022', 9): 0.45}
    expected_by_month = db.execute('''
        SELECT restaurant_id, date(donation_date, 'start of month') AS donation_month,
               SUM(amount_minor) AS collected_minor
        FROM donations
        WHERE channel = 'Kiosk'
        GROUP BY 1, 2
        ORDER BY 1, 2
    ''')
    for restaurant_id, month_key, collected in expected_by_month:
        month = date.fromisoformat(month_key)
        first_missing, last_missing = missing_ranges.get(restaurant_id, (0, 0))
        if first_missing <= month.month <= last_missing:
            continue

        next_month = (month.replace(day=28) + timedelta(days=4)).replace(day=1)
        settled_on = next_month.replace(day=rng.randint(6, 19))
        amount = round(collected * partial_months.get((restaurant_id, month.month), 1))
        if (restaurant_id, month.month) == ('R010', 9):
            settled_on = date(2025, 11, 5)
        elif rng.random() < 0.13:
            first_transfer = round(amount * rng.uniform(0.35, 0.71))
            yield restaurant_id, month_key, (settled_on - timedelta(days=3)).isoformat(), first_transfer
            amount -= first_transfer
        yield restaurant_id, month_key, settled_on.isoformat(), amount


def seed_database(db: Connection, seed: int = SEED) -> None:
    rng = random.Random(seed)
    restaurants = build_restaurants()
    checkouts = []
    kiosk_donations = []
    for restaurant_id, day, orders, gifts in kiosk_days(restaurants, rng):
        checkouts.append((restaurant_id, day, orders))
        kiosk_donations.extend((day, 'Kiosk', restaurant_id, None, amount) for amount in gifts)
    with db:
        db.executemany('INSERT INTO restaurants VALUES (?, ?)', restaurants)
        db.executemany('INSERT INTO kiosk_checkout_daily VALUES (?, ?, ?)', checkouts)
        insert_donation = (
            'INSERT INTO donations (donation_date, channel, restaurant_id, donor_id, amount_minor) '
            'VALUES (?, ?, ?, ?, ?)'
        )
        db.executemany(insert_donation, kiosk_donations)
        db.executemany(insert_donation, roundup_donations(rng))
        db.executemany(
            'INSERT INTO settlements (restaurant_id, donation_month, settled_on, amount_minor) '
            'VALUES (?, ?, ?, ?)',
            settlement_rows(db, rng),
        )
