WITH weekly AS (
    SELECT
        week_start,
        COUNT(*) AS donation_count,
        SUM(amount_minor) AS total_minor,
        AVG(amount_minor) AS average_minor,
        COUNT(DISTINCT donor_id) AS active_donors,
        COUNT(*) FILTER (WHERE donation_number = 1) AS first_donations,
        COUNT(*) FILTER (WHERE donation_number > 1) AS repeat_donations
    FROM roundup_events
    WHERE week_start >= :period_start AND date(week_start, '+6 days') <= :period_end
    GROUP BY week_start
)
SELECT *,
       SUM(total_minor) OVER (ORDER BY week_start) AS cumulative_minor,
       total_minor - LAG(total_minor) OVER (ORDER BY week_start) AS weekly_change_minor
FROM weekly
ORDER BY week_start;
