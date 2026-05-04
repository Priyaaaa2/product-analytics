-- ============================================================
-- 02 — Funnel Conversion Rate
-- Tracks users moving from page_view → purchase.
-- ============================================================

WITH funnel AS (
    SELECT
        DATE(created_at, 'start of month') AS month,
        COUNT(DISTINCT CASE WHEN event_type = 'page_view'       THEN user_id END) AS visitors,
        COUNT(DISTINCT CASE WHEN event_type = 'product_view'    THEN user_id END) AS product_viewers,
        COUNT(DISTINCT CASE WHEN event_type = 'add_to_cart'     THEN user_id END) AS cart_adders,
        COUNT(DISTINCT CASE WHEN event_type = 'checkout_start'  THEN user_id END) AS checkout_starters,
        COUNT(DISTINCT CASE WHEN event_type = 'purchase'        THEN user_id END) AS purchasers
    FROM events
    GROUP BY 1
)

SELECT
    month,
    visitors,
    product_viewers,
    cart_adders,
    checkout_starters,
    purchasers,
    -- Step-over-step conversion
    ROUND(100.0 * product_viewers    / NULLIF(visitors, 0), 2)           AS pv_to_view_pct,
    ROUND(100.0 * cart_adders        / NULLIF(product_viewers, 0), 2)    AS view_to_cart_pct,
    ROUND(100.0 * checkout_starters  / NULLIF(cart_adders, 0), 2)        AS cart_to_checkout_pct,
    ROUND(100.0 * purchasers         / NULLIF(checkout_starters, 0), 2)  AS checkout_to_purchase_pct,
    -- Overall conversion: visitor → purchase
    ROUND(100.0 * purchasers         / NULLIF(visitors, 0), 2)           AS overall_conversion_pct
FROM funnel
ORDER BY month;
