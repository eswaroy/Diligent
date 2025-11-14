-- Query 1: total orders by status
SELECT status, COUNT(*) AS orders_count
FROM orders
GROUP BY status
ORDER BY orders_count DESC;

-- Query 2: top categories by revenue
SELECT p.category,
       ROUND(SUM(oi.quantity * oi.unit_price), 2) AS category_revenue
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
GROUP BY p.category
ORDER BY category_revenue DESC
LIMIT 10;

-- Query 3: monthly revenue trend
SELECT substr(order_date, 1, 7) AS year_month,
       ROUND(SUM(total_amount), 2) AS revenue
FROM orders
GROUP BY year_month
ORDER BY year_month;

-- Query 4: average rating per product
SELECT p.product_id,
       p.name,
       COUNT(r.review_id) AS reviews_count,
       ROUND(AVG(r.rating), 2) AS avg_rating
FROM products p
LEFT JOIN reviews r ON r.product_id = p.product_id
GROUP BY p.product_id, p.name
HAVING reviews_count > 0
ORDER BY avg_rating DESC, reviews_count DESC
LIMIT 20;

-- COMPLEX_QUERY_START
-- Query 5: user lifetime value summary
SELECT
    u.user_id,
    u.name AS user_name,
    ROUND(SUM(oi.quantity * oi.unit_price), 2) AS total_spent,
    COUNT(DISTINCT o.order_id) AS orders_count,
    ROUND(SUM(oi.quantity * oi.unit_price) / NULLIF(COUNT(DISTINCT o.order_id), 0), 2) AS avg_order_value,
    MAX(o.order_date) AS last_order_date
FROM users u
JOIN orders o ON o.user_id = u.user_id
JOIN order_items oi ON oi.order_id = o.order_id
GROUP BY u.user_id, u.name
ORDER BY total_spent DESC
LIMIT 100;
-- COMPLEX_QUERY_END

