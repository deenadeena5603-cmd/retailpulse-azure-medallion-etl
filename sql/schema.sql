-- Azure SQL Database Star Schema for RetailPulse Gold Layer

CREATE TABLE IF NOT EXISTS dim_customer (
    customer_id VARCHAR(32) PRIMARY KEY,
    name        VARCHAR(200) NOT NULL,
    email       VARCHAR(255),
    region      VARCHAR(64),
    signup_date DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_product (
    product_id   VARCHAR(32) PRIMARY KEY,
    product_name VARCHAR(200) NOT NULL,
    category     VARCHAR(100),
    unit_price   DECIMAL(10, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_sales (
    order_id     VARCHAR(32) PRIMARY KEY,
    order_date   DATE NOT NULL,
    customer_id  VARCHAR(32) NOT NULL,
    product_id   VARCHAR(32) NOT NULL,
    quantity     INT NOT NULL,
    unit_price   DECIMAL(10, 2) NOT NULL,
    total_amount DECIMAL(12, 2) NOT NULL
);

CREATE TABLE IF NOT EXISTS agg_daily_revenue (
    order_date    DATE PRIMARY KEY,
    order_count   INT NOT NULL,
    total_units   INT NOT NULL,
    total_revenue DECIMAL(14, 2) NOT NULL
);
