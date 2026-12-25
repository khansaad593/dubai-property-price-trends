-- Median price per sqm and sales by month and registration type.
WITH ranked AS (
    SELECT month, registration, price_sqm, amount,
           ROW_NUMBER() OVER (PARTITION BY month, registration ORDER BY price_sqm) AS rn,
           COUNT(*)     OVER (PARTITION BY month, registration) AS n
    FROM flats)
SELECT month, registration, MAX(n) AS sales, ROUND(SUM(amount) / 1e6, 1) AS value_aed_m,
       ROUND(AVG(CASE WHEN rn IN ((n + 1) / 2, (n + 2) / 2) THEN price_sqm END)) AS median_price_sqm
FROM ranked GROUP BY month, registration ORDER BY month, registration;
