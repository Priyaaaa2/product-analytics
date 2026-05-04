-- ============================================================
-- 04 — Revenue Trends (MoM Growth + Moving Average)
-- ============================================================

WITH daily_revenue AS (
    SELECT
        DATE(o.created_at)          AS order_date,
        SUM(o.total_gbp)            AS revenue_gbp,
        COUNT(DISTINCT o.order_id)  AS n_orders,
        COUNT(DISTINCT o.user_id)   AS n_buyers,
        SUM(o.total_gbp) / COUNT(DISTINCT o.order_id) AS avg_order_value
    FROM orders o
    WHERE o.status = 'completed'
    GROUP BY 1
),

monthly_revenue AS (
    SELECT
        DATE(order_date, 'start of month') AS month,
        SUM(revenue_gbp)                   AS revenue_gbp,
        SUM(n_orders)                      AS n_orders,
        SUM(n_buyers)                      AS n_buyers,
        ROUND(SUM(revenue_gbp) / SUM(n_orders), 2) AS avg_order_value
    FROM daily_revenue
    GROUP BY 1
)

SELECT
    month,
    ROUND(revenue_gbp, 2)              AS revenue_gbp,
    n_orders,
    n_buyers,
    avg_order_value,
    LAG(revenue_gbp) OVER (ORDER BY month) AS prev_month_revenue,
    ROUND(
        100.0 * (revenue_gbp - LAG(revenue_gbp) OVER (ORDER BY month))
        / NULLIF(LAG(revenue_gbp) OVER (ORDER BY month), 0),
    2) AS mom_growth_pct
FROM monthly_revenue
ORDER BY month;
