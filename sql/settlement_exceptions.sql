WITH expected AS (
    SELECT
        restaurant_id,
        date(donation_date, 'start of month') AS donation_month,
        SUM(amount_minor) AS expected_minor
    FROM donations
    WHERE channel = 'Kiosk'
      AND donation_date <= :as_of
    GROUP BY 1, 2
), received AS (
    SELECT
        restaurant_id,
        donation_month,
        SUM(amount_minor) AS received_minor
    FROM settlements
    WHERE settled_on <= :as_of
    GROUP BY 1, 2
), exceptions AS (
    SELECT
        e.restaurant_id,
        e.donation_month,
        date(e.donation_month, '+1 month', '+14 days') AS due_date,
        e.expected_minor,
        COALESCE(r.received_minor, 0) AS received_minor,
        e.expected_minor - COALESCE(r.received_minor, 0) AS outstanding_minor,
        CASE WHEN r.received_minor IS NULL THEN 'missing' ELSE 'partial' END AS status
    FROM expected e
    LEFT JOIN received r
        ON e.restaurant_id = r.restaurant_id AND e.donation_month = r.donation_month
    WHERE date(e.donation_month, '+1 month', '+14 days') <= :as_of
      AND e.expected_minor > COALESCE(r.received_minor, 0)
)
SELECT
    *,
    COUNT(*) OVER (PARTITION BY restaurant_id) AS affected_months
FROM exceptions
ORDER BY affected_months DESC, restaurant_id, donation_month;
