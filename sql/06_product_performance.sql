-- ============================================================
-- 06 — Product Performance
-- Revenue, units, and margin by product and category.
-- ============================================================

SELECT
    p.category,
    p.name                              AS product_name,
    COUNT(o.order_id)                   AS n_orders,
    SUM(o.quantity)                     AS units_sold,
    ROUND(SUM(o.total_gbp), 2)          AS gross_revenue_gbp,
    ROUND(SUM(o.discount_gbp), 2)       AS total_discounts_gbp,
    ROUND(AVG(o.unit_price_gbp), 2)     AS avg_selling_price,
    ROUND(p.price_gbp, 2)               AS list_price,
    ROUND(
        100.0 * (p.price_gbp - p.cost_gbp) / NULLIF(p.price_gbp, 0),
    2)                                  AS gross_margin_pct,
    ROUND(
        SUM(o.total_gbp) - SUM(o.quantity * p.cost_gbp),
    2)                                  AS gross_profit_gbp
FROM products p
LEFT JOIN orders o ON p.product_id = o.product_id AND o.status = 'completed'
GROUP BY p.category, p.name, p.price_gbp, p.cost_gbp
ORDER BY gross_revenue_gbp DESC;
