WITH orders AS (
    SELECT restaurant_id, SUM(completed_orders) AS order_count
    FROM kiosk_checkout_daily
    GROUP BY restaurant_id
), receipts AS (
    SELECT restaurant_id, COUNT(*) AS donation_count, SUM(amount_minor) AS total_minor
    FROM donations
    WHERE channel = 'Kiosk'
    GROUP BY restaurant_id
)
SELECT r.restaurant_id, r.region, o.order_count,
       COALESCE(d.donation_count, 0) AS donation_count,
       COALESCE(d.total_minor, 0) AS total_minor,
       1000.0 * COALESCE(d.donation_count, 0) / NULLIF(o.order_count, 0) AS donations_per_1000_orders
FROM restaurants r
JOIN orders o ON o.restaurant_id = r.restaurant_id
LEFT JOIN receipts d ON d.restaurant_id = r.restaurant_id
ORDER BY total_minor DESC, r.restaurant_id;
