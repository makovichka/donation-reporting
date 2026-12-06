SELECT donor_id,
       COUNT(*) AS donation_count,
       SUM(amount_minor) AS total_minor,
       ROW_NUMBER() OVER (ORDER BY SUM(amount_minor) DESC, donor_id) AS rank_by_amount,
       ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC, donor_id) AS rank_by_count
FROM roundup_events
WHERE week_start >= :period_start AND date(week_start, '+6 days') <= :period_end
GROUP BY donor_id
ORDER BY rank_by_amount;
