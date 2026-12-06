PRAGMA foreign_keys = ON;

CREATE TABLE restaurants (
    restaurant_id TEXT PRIMARY KEY,
    region TEXT NOT NULL
);

CREATE TABLE donations (
    donation_id INTEGER PRIMARY KEY,
    donation_date TEXT NOT NULL,
    channel TEXT NOT NULL CHECK (channel IN ('Kiosk', 'App round-up')),
    restaurant_id TEXT REFERENCES restaurants (restaurant_id),
    donor_id TEXT,
    amount_minor INTEGER NOT NULL CHECK (amount_minor > 0),
    CHECK (
        (channel = 'Kiosk' AND restaurant_id IS NOT NULL AND donor_id IS NULL)
        OR (channel = 'App round-up' AND restaurant_id IS NULL AND donor_id IS NOT NULL)
    )
);

CREATE TABLE kiosk_checkout_daily (
    restaurant_id TEXT NOT NULL REFERENCES restaurants (restaurant_id),
    checkout_date TEXT NOT NULL,
    completed_orders INTEGER NOT NULL CHECK (completed_orders > 0),
    PRIMARY KEY (restaurant_id, checkout_date)
);

CREATE TABLE settlements (
    settlement_id INTEGER PRIMARY KEY,
    restaurant_id TEXT NOT NULL REFERENCES restaurants (restaurant_id),
    donation_month TEXT NOT NULL,
    settled_on TEXT NOT NULL,
    amount_minor INTEGER NOT NULL CHECK (amount_minor > 0)
);

CREATE VIEW roundup_events AS
SELECT donor_id, amount_minor,
       date(donation_date, 'weekday 0', '-6 days') AS week_start,
       ROW_NUMBER() OVER (PARTITION BY donor_id ORDER BY donation_date, donation_id) AS donation_number
FROM donations
WHERE channel = 'App round-up';
