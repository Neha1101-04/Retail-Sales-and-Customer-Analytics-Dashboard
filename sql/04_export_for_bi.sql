-- =====================================================================
-- 04_export_for_bi.sql
-- Exports the cleaned model to CSV for Excel / Power BI (if you are not connecting live to MySQL).
-- Easiest way: run each SELECT in MySQL Workbench and use "Export result set".
-- Or from a terminal:  mysql -u root -p -B retail_analytics < sql/04_export_for_bi.sql > out.tsv
-- =====================================================================
USE retail_analytics;

-- Flat fact table used by the Excel workbook and (optionally) Power BI
SELECT * FROM vw_sales ORDER BY order_date, order_id, order_item_id;
