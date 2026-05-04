-- ============================================================
-- 08 — New vs Returning User Revenue Split
-- ============================================================

WITH user_first_order AS (
    SELECT user_id, MIN(DATE(created_at)) AS first_order_date
    FROM orders
    WHERE status = 'completed'
    GROUP BY user_id
),

order_labelled AS (
    SELECT
        o.*,
        DATE(o.created_at, 'start of month')    AS month,
        CASE
            WHEN DATE(o.created_at) = fo.first_order_date THEN 'new'
            ELSE 'returning'
        END                                      AS user_type
    FROM orders o
    JOIN user_first_order fo ON o.user_id = fo.user_id
    WHERE o.status = 'completed'
)

SELECT
    month,
    user_type,
    COUNT(DISTINCT user_id)             AS n_buyers,
    COUNT(DISTINCT order_id)            AS n_orders,
    ROUND(SUM(total_gbp), 2)            AS revenue_gbp,
    ROUND(AVG(total_gbp), 2)            AS avg_order_value
FROM order_labelled
GROUP BY 1, 2
ORDER BY 1, 2;
