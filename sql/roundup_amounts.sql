WITH bands(label, minimum, maximum) AS (
    VALUES ('Under 10', 0, 1000), ('10–24', 1000, 2500), ('25–49', 2500, 5000),
           ('50–99', 5000, 10000), ('100+', 10000, NULL)
), breakdown AS (
    SELECT e.week_start, b.label, b.minimum,
           COUNT(*) AS donation_count, SUM(e.amount_minor) AS total_minor
    FROM roundup_events e
    JOIN bands b ON e.amount_minor >= b.minimum AND (b.maximum IS NULL OR e.amount_minor < b.maximum)
    WHERE e.week_start >= :period_start AND date(e.week_start, '+6 days') <= :period_end
    GROUP BY e.week_start, b.label, b.minimum
)
SELECT
    *,
    100.0 * donation_count / SUM(donation_count) OVER (PARTITION BY week_start) AS count_share_pct,
    100.0 * total_minor / SUM(total_minor) OVER (PARTITION BY week_start) AS value_share_pct
FROM breakdown
ORDER BY week_start, minimum;
