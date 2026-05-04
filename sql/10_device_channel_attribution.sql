-- ============================================================
-- 10 — Device & Channel Revenue Attribution
-- ============================================================

SELECT
    u.acquisition_channel,
    u.device,
    COUNT(DISTINCT u.user_id)               AS n_users,
    COUNT(DISTINCT o.order_id)              AS n_orders,
    ROUND(SUM(o.total_gbp), 2)             AS revenue_gbp,
    ROUND(AVG(o.total_gbp), 2)             AS avg_order_value,
    ROUND(
        100.0 * COUNT(DISTINCT CASE WHEN o.order_id IS NOT NULL THEN u.user_id END)
        / COUNT(DISTINCT u.user_id), 2
    )                                       AS buyer_conversion_pct
FROM users u
LEFT JOIN orders o ON u.user_id = o.user_id AND o.status = 'completed'
GROUP BY u.acquisition_channel, u.device
ORDER BY revenue_gbp DESC;
