WITH kiosk_donations AS (
    SELECT restaurant_id, donation_date, COUNT(*) AS donation_count, SUM(amount_minor) AS total_minor
    FROM donations
    WHERE channel = 'Kiosk'
    GROUP BY restaurant_id, donation_date
), restaurant_month AS (
    SELECT
        c.restaurant_id,
        r.region,
        date(c.checkout_date, 'start of month') AS month,
        SUM(c.completed_orders) AS orders,
        SUM(COALESCE(d.donation_count, 0)) AS donation_count,
        SUM(COALESCE(d.total_minor, 0)) AS total_minor
    FROM kiosk_checkout_daily c
    JOIN restaurants r ON r.restaurant_id = c.restaurant_id
    LEFT JOIN kiosk_donations d
        ON d.restaurant_id = c.restaurant_id AND d.donation_date = c.checkout_date
    GROUP BY c.restaurant_id, r.region, month
), regional_and_national AS (
    SELECT region, month, SUM(orders) AS orders, SUM(donation_count) AS donation_count,
           SUM(total_minor) AS total_minor
    FROM restaurant_month
    GROUP BY region, month
    UNION ALL
    SELECT 'All regions', month, SUM(orders), SUM(donation_count), SUM(total_minor)
    FROM restaurant_month
    GROUP BY month
)
SELECT *,
    1000.0 * donation_count / NULLIF(orders, 0) AS donations_per_1000_orders,
    1.0 * total_minor / NULLIF(donation_count, 0) AS average_minor
FROM regional_and_national
ORDER BY region, month;
