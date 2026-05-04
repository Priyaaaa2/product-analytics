-- ============================================================
-- 07 — RFM User Segmentation (Recency, Frequency, Monetary)
-- Classic segmentation used in every analytics team.
-- ============================================================

WITH reference_date AS (SELECT DATE('now') AS ref_date),

user_rfm AS (
    SELECT
        u.user_id,
        u.acquisition_channel,
        u.country,
        u.is_premium,
        -- Recency: days since last order
        JULIANDAY((SELECT ref_date FROM reference_date)) -
            JULIANDAY(MAX(o.created_at))                        AS recency_days,
        -- Frequency: number of orders
        COUNT(DISTINCT o.order_id)                              AS frequency,
        -- Monetary: total spend
        COALESCE(SUM(o.total_gbp), 0)                          AS monetary_value
    FROM users u
    LEFT JOIN orders o ON u.user_id = o.user_id AND o.status = 'completed'
    GROUP BY 1, 2, 3, 4
),

rfm_scored AS (
    SELECT *,
        NTILE(5) OVER (ORDER BY recency_days ASC)      AS r_score,  -- lower recency = better
        NTILE(5) OVER (ORDER BY frequency ASC)         AS f_score,
        NTILE(5) OVER (ORDER BY monetary_value ASC)    AS m_score
    FROM user_rfm
),

segmented AS (
    SELECT *,
        (r_score + f_score + m_score) AS rfm_total,
        CASE
            WHEN (r_score + f_score + m_score) >= 13 THEN 'Champions'
            WHEN (r_score + f_score + m_score) >= 10 THEN 'Loyal Customers'
            WHEN (r_score + f_score + m_score) >= 7  THEN 'Potential Loyalists'
            WHEN r_score >= 4 AND (f_score + m_score) <= 4 THEN 'New Customers'
            WHEN r_score <= 2 AND (f_score + m_score) >= 8 THEN 'At Risk'
            WHEN r_score <= 2 THEN 'Lost'
            ELSE 'Needs Attention'
        END AS segment
    FROM rfm_scored
)

SELECT
    segment,
    COUNT(*)                            AS n_users,
    ROUND(AVG(recency_days), 1)         AS avg_recency_days,
    ROUND(AVG(frequency), 2)            AS avg_orders,
    ROUND(AVG(monetary_value), 2)       AS avg_spend_gbp,
    ROUND(SUM(monetary_value), 2)       AS total_revenue_gbp
FROM segmented
GROUP BY segment
ORDER BY total_revenue_gbp DESC;
