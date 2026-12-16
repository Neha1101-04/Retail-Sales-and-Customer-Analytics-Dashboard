-- =====================================================================
-- 02_cleaning_and_views.sql
-- Data quality checks, fixes, and the reporting view used everywhere else.
-- =====================================================================
USE retail_analytics;

-- ---------------------------------------------------------------------
-- 1. DATA QUALITY AUDIT (run BEFORE fixing anything)
-- ---------------------------------------------------------------------

-- 1a. Duplicate order lines: same product appearing twice in one order
SELECT COUNT(*) AS duplicate_rows_found
FROM (
    SELECT order_id, product_id, COUNT(*) AS n
    FROM order_items
    GROUP BY order_id, product_id
    HAVING COUNT(*) > 1
) d;

-- 1b. Customer names with stray spaces or ALL-CAPS casing.
--     GOTCHA: MySQL's default collation is case-INSENSITIVE, so  name = UPPER(name)  is
--     always TRUE. COLLATE utf8mb4_bin forces a case-sensitive comparison. Likewise,
--     PAD SPACE collations ignore trailing spaces, so lengths are compared instead of strings.
SELECT COUNT(*) AS messy_names_found
FROM customers
WHERE CHAR_LENGTH(customer_name) <> CHAR_LENGTH(TRIM(customer_name))
   OR customer_name COLLATE utf8mb4_bin = UPPER(customer_name) COLLATE utf8mb4_bin;

-- 1c. Orders without a ship date (not yet shipped at data cut-off)
SELECT COUNT(*) AS orders_without_ship_date
FROM orders
WHERE ship_date IS NULL;

-- 1d. Referential integrity: order lines pointing to missing orders/products (expect 0)
SELECT
    SUM(o.order_id   IS NULL) AS orphan_orders,
    SUM(p.product_id IS NULL) AS orphan_products
FROM order_items oi
LEFT JOIN orders   o ON o.order_id   = oi.order_id
LEFT JOIN products p ON p.product_id = oi.product_id;

-- 1e. Impossible values: ship date before order date, non-positive quantity (expect 0)
SELECT
    (SELECT COUNT(*) FROM orders      WHERE ship_date < order_date) AS ship_before_order,
    (SELECT COUNT(*) FROM order_items WHERE quantity <= 0)          AS bad_quantity;

-- ---------------------------------------------------------------------
-- 2. FIXES
-- ---------------------------------------------------------------------

-- 2a. Remove duplicate order lines, keeping the earliest order_item_id.
--     (Self-join delete: any row that has a "twin" with a smaller id is removed.)
DELETE oi
FROM order_items oi
JOIN order_items keep
  ON  keep.order_id   = oi.order_id
  AND keep.product_id = oi.product_id
  AND keep.order_item_id < oi.order_item_id;

-- 2b. Standardise customer names: trim, then Proper Case ("  ANIL NAIR " -> "Anil Nair").
UPDATE customers
SET customer_name = CONCAT(
        UPPER(LEFT(SUBSTRING_INDEX(TRIM(customer_name), ' ', 1), 1)),
        LOWER(SUBSTRING(SUBSTRING_INDEX(TRIM(customer_name), ' ', 1), 2)),
        ' ',
        UPPER(LEFT(SUBSTRING_INDEX(TRIM(customer_name), ' ', -1), 1)),
        LOWER(SUBSTRING(SUBSTRING_INDEX(TRIM(customer_name), ' ', -1), 2))
    )
WHERE CHAR_LENGTH(customer_name) <> CHAR_LENGTH(TRIM(customer_name))
   OR customer_name COLLATE utf8mb4_bin = UPPER(customer_name) COLLATE utf8mb4_bin;

-- 2c. Missing ship dates are legitimate (unshipped orders) -> keep NULL, handle in queries.

-- ---------------------------------------------------------------------
-- 3. RE-CHECK (all should now be 0)
-- ---------------------------------------------------------------------
SELECT
    (SELECT COUNT(*) FROM (SELECT 1 FROM order_items GROUP BY order_id, product_id HAVING COUNT(*) > 1) x) AS duplicates_left,
    (SELECT COUNT(*) FROM customers WHERE CHAR_LENGTH(customer_name) <> CHAR_LENGTH(TRIM(customer_name)) OR customer_name COLLATE utf8mb4_bin = UPPER(customer_name) COLLATE utf8mb4_bin) AS messy_names_left;

-- ---------------------------------------------------------------------
-- 4. REPORTING VIEW: one row per order line with calculated money columns
--    sales  = quantity * unit_price * (1 - discount)
--    cost   = quantity * unit_cost
--    profit = sales - cost
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_sales AS
SELECT
    oi.order_item_id,
    o.order_id,
    o.order_date,
    YEAR(o.order_date)                         AS order_year,
    QUARTER(o.order_date)                      AS order_quarter,
    MONTH(o.order_date)                        AS order_month,
    DATE_FORMAT(o.order_date, '%Y-%m')         AS year_month_key,
    o.ship_date,
    o.ship_mode,
    DATEDIFF(o.ship_date, o.order_date)        AS days_to_ship,
    c.customer_id,
    c.customer_name,
    c.segment,
    c.state,
    c.region,
    p.product_id,
    p.product_name,
    p.category,
    p.sub_category,
    oi.quantity,
    oi.discount,
    p.unit_price,
    p.unit_cost,
    ROUND(oi.quantity * p.unit_price * (1 - oi.discount), 2)                       AS sales,
    ROUND(oi.quantity * p.unit_cost, 2)                                            AS cost,
    ROUND(oi.quantity * p.unit_price * (1 - oi.discount) - oi.quantity * p.unit_cost, 2) AS profit
FROM order_items oi
JOIN orders    o ON o.order_id    = oi.order_id
JOIN customers c ON c.customer_id = o.customer_id
JOIN products  p ON p.product_id  = oi.product_id;

SELECT COUNT(*) AS rows_in_vw_sales, ROUND(SUM(sales)) AS total_sales, ROUND(SUM(profit)) AS total_profit FROM vw_sales;
