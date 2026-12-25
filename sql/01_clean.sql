-- One row per market sale of a residential flat.
CREATE TABLE cleaning_log (step TEXT, rows_left INTEGER);
INSERT INTO cleaning_log SELECT 'Raw export', COUNT(*) FROM raw;

CREATE TABLE deduped AS SELECT DISTINCT * FROM raw;
INSERT INTO cleaning_log SELECT 'Exact duplicate rows removed', COUNT(*) FROM deduped;

CREATE TABLE sales AS SELECT * FROM deduped WHERE type = 'Sales';
INSERT INTO cleaning_log SELECT 'Sales only (no mortgages or gifts)', COUNT(*) FROM sales;

CREATE TABLE market AS
SELECT * FROM sales
WHERE subtype IN ('Sell - Pre registration', 'Sale', 'Delayed Sell', 'Sale On Payment Plan');
INSERT INTO cleaning_log SELECT 'Market sales only (no developer registrations or lease-to-own)', COUNT(*) FROM market;

CREATE TABLE flats_all AS
SELECT date, SUBSTR(date, 1, 7) AS month,
       CASE WHEN SUBSTR(date, 6, 2) <= '03' THEN 'Q1' ELSE 'Q2' END AS quarter,
       registration, TRIM(area) AS area, rooms, amount, size_sqm, amount / size_sqm AS price_sqm
FROM market
WHERE property_subtype = 'Flat' AND usage = 'Residential' AND rooms IS NOT NULL AND size_sqm > 0;
INSERT INTO cleaning_log SELECT 'Residential flats with a room count', COUNT(*) FROM flats_all;

-- Trim the extreme 0.5% at each end within off-plan and ready.
CREATE TABLE flats AS
SELECT date, month, quarter, registration, area, rooms, amount, size_sqm, price_sqm
FROM (SELECT *, PERCENT_RANK() OVER (PARTITION BY registration ORDER BY price_sqm) AS p FROM flats_all)
WHERE p BETWEEN 0.005 AND 0.995;
INSERT INTO cleaning_log SELECT 'Extreme 0.5% of price per sqm removed at each end', COUNT(*) FROM flats;
