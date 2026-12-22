-- Analytical Gold Views for RetailPulse (SQLite & Azure SQL compatible)

CREATE VIEW IF NOT EXISTS vw_customer_lifetime_value AS
SELECT
    c.customer_id,
    c.name,
    c.region,
    COUNT(f.order_id) AS total_orders,
    COALESCE(SUM(f.total_amount), 0) AS lifetime_value
FROM dim_customer c
LEFT JOIN fact_sales f ON c.customer_id = f.customer_id
GROUP BY c.customer_id, c.name, c.region;

CREATE VIEW IF NOT EXISTS vw_product_performance AS
SELECT
    p.product_id,
    p.product_name,
    p.category,
    COALESCE(SUM(f.quantity), 0) AS units_sold,
    COALESCE(SUM(f.total_amount), 0) AS total_revenue
FROM dim_product p
LEFT JOIN fact_sales f ON p.product_id = f.product_id
GROUP BY p.product_id, p.product_name, p.category;

CREATE VIEW IF NOT EXISTS vw_regional_sales AS
SELECT
    c.region,
    COUNT(f.order_id) AS order_count,
    COALESCE(SUM(f.total_amount), 0) AS total_revenue
FROM dim_customer c
LEFT JOIN fact_sales f ON c.customer_id = f.customer_id
GROUP BY c.region;
