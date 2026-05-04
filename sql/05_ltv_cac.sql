-- ============================================================
-- 05 — Customer LTV and CAC by Acquisition Channel
-- LTV = total revenue per user over their lifetime
-- CAC is simulated based on channel cost assumptions
-- ============================================================

-- Simulated CAC per channel (£)
WITH channel_cac AS (
    SELECT 'organic'      AS acquisition_channel, 0.00  AS cac_gbp
    UNION ALL SELECT 'paid_search',  18.50
    UNION ALL SELECT 'social_media', 12.00
    UNION ALL SELECT 'email',         3.20
    UNION ALL SELECT 'referral',      5.00
    UNION ALL SELECT 'direct',        0.00
),

user_revenue AS (
    SELECT
        u.user_id,
        u.acquisition_channel,
        u.signup_date,
        COALESCE(SUM(o.total_gbp), 0) AS lifetime_revenue,
        COUNT(DISTINCT o.order_id)     AS n_orders,
        MIN(DATE(o.created_at))        AS first_order_date,
        MAX(DATE(o.created_at))        AS last_order_date
    FROM users u
    LEFT JOIN orders o ON u.user_id = o.user_id AND o.status = 'completed'
    GROUP BY 1, 2, 3
),

channel_summary AS (
    SELECT
        ur.acquisition_channel,
        COUNT(ur.user_id)                       AS n_customers,
        ROUND(AVG(ur.lifetime_revenue), 2)      AS avg_ltv,
        ROUND(SUM(ur.lifetime_revenue), 2)      AS total_revenue,
        ROUND(AVG(ur.n_orders), 2)              AS avg_orders_per_user,
        cc.cac_gbp
    FROM user_revenue ur
    JOIN channel_cac cc USING (acquisition_channel)
    GROUP BY ur.acquisition_channel, cc.cac_gbp
)

SELECT
    acquisition_channel,
    n_customers,
    avg_ltv,
    total_revenue,
    avg_orders_per_user,
    cac_gbp,
    ROUND(avg_ltv / NULLIF(cac_gbp, 0), 2) AS ltv_to_cac_ratio
FROM channel_summary
ORDER BY avg_ltv DESC;
