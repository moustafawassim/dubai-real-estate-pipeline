SELECT
    COUNT(transaction_id) AS total_transactions,
    SUM(actual_worth) AS total_sales_value,
    AVG(actual_worth) AS average_property_price,
    AVG(meter_sale_price) AS average_price_per_sqm
FROM transactions;

'Top 10 areas by transaction volume'

SELECT
    area_name_en,
    COUNT(*) AS total_transactions,
    ROUND(AVG(meter_sale_price)::numeric, 2) AS avg_price_per_sqm
FROM transactions
GROUP BY area_name_en
HAVING COUNT(*) >= 100
ORDER BY avg_price_per_sqm DESC
LIMIT 10;

-- 3. Top 10 areas by transaction volume

SELECT
    area_name_en,
    COUNT(*) AS total_transactions,
    ROUND(SUM(actual_worth)::numeric, 2) AS total_sales_value
FROM transactions
GROUP BY area_name_en
ORDER BY total_transactions DESC
LIMIT 10;

-- 4. Annual property price trends

SELECT
    year,
    COUNT(*) AS total_transactions,
    ROUND(AVG(actual_worth)::numeric, 2) AS avg_property_price,
    ROUND(AVG(meter_sale_price)::numeric, 2) AS avg_price_per_sqm
FROM transactions
GROUP BY year
ORDER BY year ASC;

-- 5. Off-plan vs ready properties

SELECT
    reg_type_en,
    COUNT(*) AS total_transactions,
    ROUND(SUM(actual_worth)::numeric, 2) AS total_sales_value,
    ROUND(AVG(actual_worth)::numeric, 2) AS avg_property_price,
    ROUND(AVG(meter_sale_price)::numeric, 2) AS avg_price_per_sqm
FROM transactions
GROUP BY reg_type_en
ORDER BY total_transactions DESC;

-- 6. Metro proximity analysis

SELECT
    near_metro,
    COUNT(*) AS total_transactions,
    ROUND(AVG(actual_worth)::numeric, 2) AS avg_property_price,
    ROUND(AVG(meter_sale_price)::numeric, 2) AS avg_price_per_sqm
FROM transactions
GROUP BY near_metro
ORDER BY avg_price_per_sqm DESC;

-- 7. Year-over-year price growth

WITH yearly_prices AS (
    SELECT
        year,
        AVG(meter_sale_price) AS avg_price
    FROM transactions
    GROUP BY year
),
previous_prices AS (
    SELECT
        year,
        avg_price,
        LAG(avg_price) OVER (ORDER BY year) AS prev_price,
        LAG(year) OVER (ORDER BY year) AS prev_year
    FROM yearly_prices
)
SELECT
    year,
    ROUND(avg_price::numeric, 2) AS avg_price,
    ROUND(prev_price::numeric, 2) AS prev_price,
    CASE WHEN year = prev_year + 1 THEN
        ROUND(((avg_price - prev_price) /
        NULLIF(prev_price, 0) * 100)::numeric, 2)
    END AS yoy_growth
FROM previous_prices
ORDER BY year;

-- 8. Top 3 most expensive areas per year

WITH area_prices AS (
    SELECT
        year,
        area_name_en,
        COUNT(*) AS total_transactions,
        AVG(meter_sale_price) AS avg_price
    FROM transactions
    GROUP BY year, area_name_en
    HAVING COUNT(*) >= 100
),
ranked_areas AS (
    SELECT *,
        RANK() OVER (
            PARTITION BY year
            ORDER BY avg_price DESC
        ) AS area_rank
    FROM area_prices
)
SELECT *
FROM ranked_areas
WHERE area_rank <= 3
ORDER BY year, area_rank;