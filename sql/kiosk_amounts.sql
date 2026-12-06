WITH restaurant_amounts AS (
    SELECT r.region, date(d.donation_date, 'start of month') AS month, d.amount_minor,
           COUNT(*) AS donation_count
    FROM donations d
    JOIN restaurants r ON r.restaurant_id = d.restaurant_id
    WHERE d.channel = 'Kiosk'
    GROUP BY r.region, month, d.amount_minor
), regional_and_national AS (
    SELECT region, month, amount_minor, donation_count
    FROM restaurant_amounts
    UNION ALL
    SELECT 'All regions', month, amount_minor, SUM(donation_count)
    FROM restaurant_amounts
    GROUP BY month, amount_minor
)
SELECT *, 100.0 * donation_count / SUM(donation_count) OVER (PARTITION BY region, month) AS donation_share_pct
FROM regional_and_national
ORDER BY region, month, amount_minor;
