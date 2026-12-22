-- 1. Validate Power BI KPI measures

SELECT
    COUNT(*) AS total_transactions,
    ROUND(SUM(actual_worth)::numeric, 2) AS total_sales_value,
    ROUND(AVG(actual_worth)::numeric, 2) AS average_property_price,
    ROUND(AVG(meter_sale_price)::numeric, 2) AS average_price_per_sqm
FROM transactions
WHERE year BETWEEN 2000 AND 2026;


-- 2. Check for duplicates and missing values

SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT transaction_id) AS unique_transactions,
    COUNT(transaction_id) - COUNT(DISTINCT transaction_id)
        AS duplicate_ids,
    COUNT(*) - COUNT(transaction_id) AS missing_ids,
    COUNT(*) - COUNT(actual_worth) AS missing_prices,
    COUNT(*) - COUNT(meter_sale_price) AS missing_price_per_sqm
FROM transactions
WHERE year BETWEEN 2000 AND 2026;


-- 3. Check for invalid values

SELECT
    COUNT(*) FILTER (WHERE actual_worth <= 0)
        AS invalid_prices,
    COUNT(*) FILTER (WHERE meter_sale_price <= 0)
        AS invalid_price_per_sqm,
    COUNT(*) FILTER (WHERE procedure_area <= 0)
        AS invalid_property_sizes,
    COUNT(*) FILTER (WHERE procedure_area IS NULL)
        AS missing_property_sizes
FROM transactions
WHERE year BETWEEN 2000 AND 2026;