-- Median price per sqm in Q1 and Q2 for the same area, room count and registration type.
-- Only groups with at least 20 sales in both quarters are compared.
WITH ranked AS (
    SELECT area, rooms, registration, quarter, price_sqm,
           ROW_NUMBER() OVER (PARTITION BY area, rooms, registration, quarter ORDER BY price_sqm) AS rn,
           COUNT(*)     OVER (PARTITION BY area, rooms, registration, quarter) AS n
    FROM flats),
medians AS (
    SELECT area, rooms, registration, quarter, MAX(n) AS n,
           AVG(CASE WHEN rn IN ((n + 1) / 2, (n + 2) / 2) THEN price_sqm END) AS med
    FROM ranked GROUP BY area, rooms, registration, quarter)
SELECT a.area, a.rooms, a.registration, a.n AS sales_q1, b.n AS sales_q2,
       ROUND(a.med) AS median_q1, ROUND(b.med) AS median_q2, ROUND(b.med / a.med - 1, 4) AS change
FROM medians a JOIN medians b USING (area, rooms, registration)
WHERE a.quarter = 'Q1' AND b.quarter = 'Q2' AND a.n >= 20 AND b.n >= 20
ORDER BY a.n + b.n DESC;
