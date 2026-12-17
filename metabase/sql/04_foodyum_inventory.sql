-- Dashboard 4: FoodYum Grocery Inventory (PostgreSQL Cleaning & Provenance Audit)
-- Source table: foodyum_products

-- KPIs: 1,700 Cleaned Rows | 170 Assumed 2022 | 25 Dash Brands -> Unknown | Suffix-Parsed Weights
SELECT
    COUNT(*) AS "Product SKUs Retained",
    SUM(CASE WHEN year_provenance LIKE 'Assumed%' THEN 1 ELSE 0 END) AS "Assumed 2022 Fallback",
    SUM(brand_was_placeholder) AS "Unknown Brand Placeholders",
    SUM(weight_had_suffix) AS "Gram Suffixes Stripped"
FROM foodyum_products;

-- Chart 1: SKUs by Category & Year Provenance (Observed vs. Assumed 2022)
SELECT
    product_type AS "Category",
    SUM(CASE WHEN year_provenance LIKE 'Observed%' THEN 1 ELSE 0 END) AS "Observed Year",
    SUM(CASE WHEN year_provenance LIKE 'Assumed%' THEN 1 ELSE 0 END) AS "Assumed 2022 Fallback"
FROM foodyum_products
GROUP BY product_type
ORDER BY COUNT(*) DESC;

-- Table 2: Category Pricing, Weight & Units Summary (1,700 Cleaned Rows)
SELECT
    product_type AS "Category",
    COUNT(*) AS "SKUs",
    ROUND(AVG(price_usd), 2) AS "Avg Price ($)",
    ROUND(AVG(weight_grams), 1) AS "Avg Wt (g)",
    ROUND(AVG(avg_units_sold), 1) AS "Avg Units"
FROM foodyum_products
GROUP BY product_type
ORDER BY COUNT(*) DESC;
