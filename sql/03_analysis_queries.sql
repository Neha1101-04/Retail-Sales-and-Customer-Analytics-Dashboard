-- =====================================================================
-- 03_analysis_queries.sql
-- 12 business questions answered in SQL (MySQL 8+ / MariaDB 10.5+).
-- All queries read from the vw_sales view created in 02_cleaning_and_views.sql.
-- Concepts per query are listed in the header so you can find them fast.
-- =====================================================================
USE retail_analytics;

-- ---------------------------------------------------------------------
-- Q1. Headline KPIs                                  [aggregation, COUNT DISTINCT]
-- ---------------------------------------------------------------------
SELECT
    COUNT(DISTINCT order_id)                          AS total_orders,
    COUNT(DISTINCT customer_id)                       AS active_customers,
    ROUND(SUM(sales))                                 AS total_sales,
    ROUND(SUM(profit))                                AS total_profit,
    ROUND(SUM(profit) / SUM(sales) * 100, 1)          AS profit_margin_pct,
    ROUND(SUM(sales) / COUNT(DISTINCT order_id))      AS avg_order_value
FROM vw_sales;

-- ---------------------------------------------------------------------
-- Q2. Year-over-year growth                          [CTE, LAG window function]
-- ---------------------------------------------------------------------
WITH yearly AS (
    SELECT order_year, SUM(sales) AS sales, SUM(profit) AS profit
    FROM vw_sales
    GROUP BY order_year
)
SELECT
    order_year,
    ROUND(sales)  AS sales,
    ROUND(profit) AS profit,
    ROUND((sales - LAG(sales) OVER (ORDER BY order_year))
          / LAG(sales) OVER (ORDER BY order_year) * 100, 1) AS sales_yoy_pct
FROM yearly
ORDER BY order_year;

-- ---------------------------------------------------------------------
-- Q3. Monthly sales, MoM growth and running total    [LAG, SUM() OVER running total]
-- ---------------------------------------------------------------------
WITH monthly AS (
    SELECT year_month_key, SUM(sales) AS sales
    FROM vw_sales
    GROUP BY year_month_key
)
SELECT
    year_month_key,
    ROUND(sales)                                                        AS sales,
    ROUND((sales - LAG(sales) OVER (ORDER BY year_month_key))
          / LAG(sales) OVER (ORDER BY year_month_key) * 100, 1)         AS mom_growth_pct,
    ROUND(SUM(sales) OVER (ORDER BY year_month_key))                    AS cumulative_sales
FROM monthly
ORDER BY year_month_key;

-- ---------------------------------------------------------------------
-- Q4. Seasonality: which calendar months are strongest?   [GROUP BY, window share-of-total]
-- ---------------------------------------------------------------------
SELECT
    order_month,
    ROUND(SUM(sales))                                         AS sales,
    ROUND(SUM(sales) / SUM(SUM(sales)) OVER () * 100, 1)      AS pct_of_total_sales
FROM vw_sales
GROUP BY order_month
ORDER BY order_month;

-- ---------------------------------------------------------------------
-- Q5. Category & sub-category profitability          [multi-column GROUP BY, margin %]
-- ---------------------------------------------------------------------
SELECT
    category,
    sub_category,
    ROUND(SUM(sales))                              AS sales,
    ROUND(SUM(profit))                             AS profit,
    ROUND(SUM(profit) / SUM(sales) * 100, 1)       AS margin_pct
FROM vw_sales
GROUP BY category, sub_category
ORDER BY margin_pct DESC;

-- ---------------------------------------------------------------------
-- Q6. Top 3 products by profit inside EACH category  [CTE, RANK() PARTITION BY]
-- ---------------------------------------------------------------------
WITH product_profit AS (
    SELECT
        category, product_name,
        SUM(profit) AS profit,
        RANK() OVER (PARTITION BY category ORDER BY SUM(profit) DESC) AS rnk
    FROM vw_sales
    GROUP BY category, product_name
)
SELECT category, rnk AS `rank`, product_name, ROUND(profit) AS profit
FROM product_profit
WHERE rnk <= 3
ORDER BY category, rnk;

-- ---------------------------------------------------------------------
-- Q7. Region and state performance                    [GROUP BY, window RANK over states]
-- ---------------------------------------------------------------------
SELECT
    region, state,
    ROUND(SUM(sales))                             AS sales,
    ROUND(SUM(profit) / SUM(sales) * 100, 1)      AS margin_pct,
    RANK() OVER (ORDER BY SUM(sales) DESC)        AS sales_rank
FROM vw_sales
GROUP BY region, state
ORDER BY sales_rank;

-- ---------------------------------------------------------------------
-- Q8. Does discounting destroy profit?               [CASE bucketing, conditional analysis]
-- ---------------------------------------------------------------------
SELECT
    CASE
        WHEN discount = 0    THEN '0%  (no discount)'
        WHEN discount <= 0.10 THEN '5-10%'
        WHEN discount <= 0.20 THEN '15-20%'
        ELSE '25%+'
    END                                              AS discount_band,
    COUNT(*)                                         AS order_lines,
    ROUND(SUM(sales))                                AS sales,
    ROUND(SUM(profit))                               AS profit,
    ROUND(SUM(profit) / SUM(sales) * 100, 1)         AS margin_pct
FROM vw_sales
GROUP BY discount_band
ORDER BY MIN(discount);

-- ---------------------------------------------------------------------
-- Q9. Loss-making products: where is discounting hurting most?  [HAVING, multi-column group]
-- ---------------------------------------------------------------------
SELECT
    category, sub_category, product_name,
    ROUND(SUM(sales))                                AS sales,
    ROUND(SUM(profit))                               AS profit,
    ROUND(AVG(discount) * 100, 1)                    AS avg_discount_pct
FROM vw_sales
WHERE discount >= 0.20
GROUP BY category, sub_category, product_name
HAVING SUM(profit) < 0
ORDER BY profit;

-- ---------------------------------------------------------------------
-- Q10. Customer value segmentation (RFM scoring)      [multiple CTEs, NTILE, CASE]
--      Recency = days since last order, Frequency = # orders, Monetary = total sales
-- ---------------------------------------------------------------------
WITH snapshot AS (
    SELECT MAX(order_date) AS snap_date FROM vw_sales
),
rfm_base AS (
    SELECT
        customer_id,
        DATEDIFF((SELECT snap_date FROM snapshot), MAX(order_date)) AS recency_days,
        COUNT(DISTINCT order_id)                                    AS frequency,
        SUM(sales)                                                  AS monetary
    FROM vw_sales
    GROUP BY customer_id
),
rfm_scored AS (
    SELECT *,
        NTILE(4) OVER (ORDER BY recency_days DESC) AS r_score,   -- 4 = most recent
        NTILE(4) OVER (ORDER BY frequency)         AS f_score,   -- 4 = most frequent
        NTILE(4) OVER (ORDER BY monetary)          AS m_score    -- 4 = highest spend
    FROM rfm_base
)
SELECT
    CASE
        WHEN r_score >= 3 AND f_score >= 3 AND m_score >= 3 THEN 'Champions'
        WHEN f_score >= 3 AND m_score >= 3                  THEN 'Loyal high-spenders'
        WHEN r_score >= 3                                   THEN 'Recent / promising'
        WHEN r_score = 1 AND m_score >= 3                   THEN 'At risk (big spenders gone quiet)'
        ELSE 'Low value / lapsed'
    END                          AS customer_segment,
    COUNT(*)                     AS customers,
    ROUND(SUM(monetary))         AS total_sales,
    ROUND(AVG(monetary))         AS avg_sales_per_customer
FROM rfm_scored
GROUP BY customer_segment
ORDER BY total_sales DESC;

-- ---------------------------------------------------------------------
-- Q11. Pareto: what share of sales comes from the top 20% of customers?
--                                                     [CTE, ROW_NUMBER, cumulative SUM window]
-- ---------------------------------------------------------------------
WITH cust_sales AS (
    SELECT customer_id, SUM(sales) AS sales FROM vw_sales GROUP BY customer_id
),
ranked AS (
    SELECT
        customer_id, sales,
        ROW_NUMBER() OVER (ORDER BY sales DESC)  AS rn,
        COUNT(*) OVER ()                         AS n_customers,
        SUM(sales) OVER (ORDER BY sales DESC)    AS running_sales,
        SUM(sales) OVER ()                       AS total_sales
    FROM cust_sales
)
SELECT
    ROUND(MAX(rn) / MAX(n_customers) * 100) AS top_pct_of_customers,
    ROUND(MAX(running_sales) / MAX(total_sales) * 100, 1) AS pct_of_total_sales
FROM ranked
WHERE rn <= n_customers * 0.20;

-- ---------------------------------------------------------------------
-- Q12. Repeat-purchase rate and shipping performance  [subquery, conditional aggregation]
-- ---------------------------------------------------------------------
-- 12a. How many customers ordered more than once?
SELECT
    COUNT(*)                                             AS customers,
    SUM(order_cnt > 1)                                   AS repeat_customers,
    ROUND(SUM(order_cnt > 1) / COUNT(*) * 100, 1)        AS repeat_rate_pct
FROM (
    SELECT customer_id, COUNT(DISTINCT order_id) AS order_cnt
    FROM vw_sales
    GROUP BY customer_id
) t;

-- 12b. Average days to ship by ship mode (unshipped orders excluded automatically: AVG ignores NULL)
SELECT
    ship_mode,
    COUNT(DISTINCT order_id)             AS orders,
    ROUND(AVG(days_to_ship), 1)          AS avg_days_to_ship,
    ROUND(SUM(ship_date IS NULL) / COUNT(*) * 100, 2) AS pct_lines_unshipped
FROM vw_sales
GROUP BY ship_mode
ORDER BY avg_days_to_ship;
