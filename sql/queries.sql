-- Retail Sales Analysis: SQL queries (SQLite dialect)
-- Revenue = quantity * unit_price * (1 - discount)
-- Profit  = quantity * (unit_price * (1 - discount) - unit_cost)

-- 1. Overall KPIs
SELECT
    COUNT(DISTINCT o.order_id)                                        AS total_orders,
    COUNT(DISTINCT o.customer_id)                                     AS active_customers,
    ROUND(SUM(oi.quantity * p.unit_price * (1 - oi.discount)), 0)     AS revenue,
    ROUND(SUM(oi.quantity * (p.unit_price * (1 - oi.discount) - p.unit_cost)), 0) AS profit,
    ROUND(100.0 * SUM(oi.quantity * (p.unit_price * (1 - oi.discount) - p.unit_cost))
          / SUM(oi.quantity * p.unit_price * (1 - oi.discount)), 1)   AS profit_margin_pct
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
JOIN products p     ON p.product_id = oi.product_id;

-- 2. Monthly revenue with month-over-month growth (window function)
WITH monthly AS (
    SELECT strftime('%Y-%m', o.order_date) AS month,
           SUM(oi.quantity * p.unit_price * (1 - oi.discount)) AS revenue
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    JOIN products p     ON p.product_id = oi.product_id
    GROUP BY month
)
SELECT month,
       ROUND(revenue, 0) AS revenue,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY month))
             / LAG(revenue) OVER (ORDER BY month), 1) AS mom_growth_pct
FROM monthly
ORDER BY month;

-- 3. Category performance
SELECT p.category,
       ROUND(SUM(oi.quantity * p.unit_price * (1 - oi.discount)), 0) AS revenue,
       ROUND(SUM(oi.quantity * (p.unit_price * (1 - oi.discount) - p.unit_cost)), 0) AS profit,
       ROUND(100.0 * SUM(oi.quantity * (p.unit_price * (1 - oi.discount) - p.unit_cost))
             / SUM(oi.quantity * p.unit_price * (1 - oi.discount)), 1) AS margin_pct
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
GROUP BY p.category
ORDER BY revenue DESC;

-- 4. Top 10 products by profit
SELECT p.product_name, p.category,
       SUM(oi.quantity) AS units_sold,
       ROUND(SUM(oi.quantity * (p.unit_price * (1 - oi.discount) - p.unit_cost)), 0) AS profit
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
GROUP BY p.product_id
ORDER BY profit DESC
LIMIT 10;

-- 5. Region and customer segment revenue
SELECT c.region, c.segment,
       ROUND(SUM(oi.quantity * p.unit_price * (1 - oi.discount)), 0) AS revenue
FROM orders o
JOIN customers c    ON c.customer_id = o.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
JOIN products p     ON p.product_id = oi.product_id
GROUP BY c.region, c.segment
ORDER BY c.region, revenue DESC;

-- 6. Does discounting hurt profit? Margin by discount level
SELECT ROUND(oi.discount * 100) AS discount_pct,
       COUNT(*) AS line_items,
       ROUND(100.0 * SUM(oi.quantity * (p.unit_price * (1 - oi.discount) - p.unit_cost))
             / SUM(oi.quantity * p.unit_price * (1 - oi.discount)), 1) AS margin_pct
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
GROUP BY oi.discount
ORDER BY oi.discount;

-- 7. Repeat-customer rate
WITH per_customer AS (
    SELECT customer_id, COUNT(*) AS orders FROM orders GROUP BY customer_id
)
SELECT ROUND(100.0 * SUM(CASE WHEN orders > 1 THEN 1 ELSE 0 END) / COUNT(*), 1) AS repeat_customer_pct
FROM per_customer;

-- 8. Top 10 customers by lifetime revenue
SELECT c.customer_id, c.segment, c.region,
       COUNT(DISTINCT o.order_id) AS orders,
       ROUND(SUM(oi.quantity * p.unit_price * (1 - oi.discount)), 0) AS revenue
FROM customers c
JOIN orders o       ON o.customer_id = c.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
JOIN products p     ON p.product_id = oi.product_id
GROUP BY c.customer_id
ORDER BY revenue DESC
LIMIT 10;
