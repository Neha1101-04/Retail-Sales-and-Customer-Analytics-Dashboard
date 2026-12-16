-- =====================================================================
-- 01_schema_and_load.sql
-- Creates the database, tables (with keys + indexes) and loads the CSVs.
-- Run from the project root so the relative paths below resolve:
--   mysql --local-infile=1 -u root -p < sql/01_schema_and_load.sql
-- =====================================================================

DROP DATABASE IF EXISTS retail_analytics;
CREATE DATABASE retail_analytics CHARACTER SET utf8mb4;
USE retail_analytics;

-- ---------- Dimension tables ----------
CREATE TABLE customers (
    customer_id    VARCHAR(10)  PRIMARY KEY,
    customer_name  VARCHAR(100) NOT NULL,
    segment        VARCHAR(20)  NOT NULL,
    state          VARCHAR(40)  NOT NULL,
    region         VARCHAR(10)  NOT NULL,
    signup_date    DATE         NOT NULL
);

CREATE TABLE products (
    product_id     VARCHAR(10)   PRIMARY KEY,
    category       VARCHAR(30)   NOT NULL,
    sub_category   VARCHAR(30)   NOT NULL,
    product_name   VARCHAR(80)   NOT NULL,
    unit_price     DECIMAL(10,2) NOT NULL,
    unit_cost      DECIMAL(10,2) NOT NULL
);

-- ---------- Fact tables ----------
CREATE TABLE orders (
    order_id       VARCHAR(10) PRIMARY KEY,
    customer_id    VARCHAR(10) NOT NULL,
    order_date     DATE        NOT NULL,
    ship_date      DATE        NULL,          -- NULL = not yet shipped
    ship_mode      VARCHAR(20) NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    INDEX idx_order_date (order_date)
);

CREATE TABLE order_items (
    order_item_id  INT          PRIMARY KEY,
    order_id       VARCHAR(10)  NOT NULL,
    product_id     VARCHAR(10)  NOT NULL,
    quantity       INT          NOT NULL,
    discount       DECIMAL(4,2) NOT NULL,     -- 0.20 = 20% off
    FOREIGN KEY (order_id)   REFERENCES orders(order_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id),
    INDEX idx_items_order (order_id)
);

-- ---------- Load CSVs ----------
LOAD DATA LOCAL INFILE 'data/raw/customers.csv'   INTO TABLE customers
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE 'data/raw/products.csv'    INTO TABLE products
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE 'data/raw/orders.csv'      INTO TABLE orders
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 LINES
  (order_id, customer_id, order_date, @ship_date, ship_mode)
  SET ship_date = NULLIF(TRIM(@ship_date), '');       -- empty string -> NULL

LOAD DATA LOCAL INFILE 'data/raw/order_items.csv' INTO TABLE order_items
  FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 LINES;

-- ---------- Sanity check ----------
SELECT 'customers' AS tbl, COUNT(*) AS row_count FROM customers
UNION ALL SELECT 'products',    COUNT(*) FROM products
UNION ALL SELECT 'orders',      COUNT(*) FROM orders
UNION ALL SELECT 'order_items', COUNT(*) FROM order_items;
