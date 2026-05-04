-- ============================================================
-- dbt-style Mart: dim_users
-- One row per user, enriched with RFM scores and segments.
-- ============================================================

WITH last_activity AS (
    SELECT user_id, MAX(DATE(created_at)) AS last_seen_date
    FROM events
    GROUP BY user_id
),

order_summary AS (
    SELECT
        user_id,
        COUNT(DISTINCT order_id)         AS lifetime_orders,
        COALESCE(SUM(total_gbp), 0)      AS lifetime_value_gbp,
        MIN(DATE(created_at))            AS first_order_date,
        MAX(DATE(created_at))            AS last_order_date
    FROM orders
    WHERE status = 'completed'
    GROUP BY user_id
)

SELECT
    u.user_id,
    u.email,
    u.country,
    u.acquisition_channel,
    u.device,
    u.is_premium,
    u.age_group,
    DATE(u.signup_date)                 AS signup_date,
    la.last_seen_date,
    COALESCE(os.lifetime_orders, 0)     AS lifetime_orders,
    COALESCE(os.lifetime_value_gbp, 0)  AS lifetime_value_gbp,
    os.first_order_date,
    os.last_order_date,
    CASE
        WHEN COALESCE(os.lifetime_orders, 0) = 0 THEN 'Never Purchased'
        WHEN COALESCE(os.lifetime_orders, 0) = 1 THEN 'One-Time Buyer'
        WHEN COALESCE(os.lifetime_orders, 0) <= 3 THEN 'Repeat Buyer'
        ELSE 'Loyal Customer'
    END                                 AS purchase_segment,
    CASE
        WHEN JULIANDAY('now') - JULIANDAY(la.last_seen_date) > 30 THEN 1
        ELSE 0
    END                                 AS is_churned
FROM users u
LEFT JOIN last_activity la USING (user_id)
LEFT JOIN order_summary os USING (user_id)
