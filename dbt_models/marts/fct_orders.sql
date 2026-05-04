-- ============================================================
-- dbt-style Mart: fct_orders
-- Core fact table for revenue reporting.
-- ============================================================

SELECT
    o.order_id,
    o.user_id,
    o.product_id,
    o.session_id,
    o.quantity,
    o.unit_price_gbp,
    o.subtotal_gbp,
    o.discount_gbp,
    o.total_gbp,
    o.status,
    DATE(o.created_at)                          AS order_date,
    DATE(o.created_at, 'start of month')        AS order_month,
    strftime('%W', o.created_at)                AS order_week,
    strftime('%Y', o.created_at)                AS order_year,
    -- Enriched from users
    u.acquisition_channel,
    u.country,
    u.device,
    u.is_premium,
    u.age_group,
    -- Enriched from products
    p.name                                      AS product_name,
    p.category                                  AS product_category,
    p.cost_gbp,
    ROUND(o.total_gbp - (o.quantity * p.cost_gbp), 2) AS gross_profit_gbp,
    -- New vs Returning
    CASE
        WHEN DATE(o.created_at) = (
            SELECT MIN(DATE(o2.created_at))
            FROM orders o2
            WHERE o2.user_id = o.user_id AND o2.status = 'completed'
        ) THEN 'new'
        ELSE 'returning'
    END                                         AS user_type
FROM orders o
LEFT JOIN users    u ON o.user_id    = u.user_id
LEFT JOIN products p ON o.product_id = p.product_id
WHERE o.status = 'completed'
