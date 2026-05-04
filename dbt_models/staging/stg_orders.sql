-- ============================================================
-- dbt-style Staging Model: stg_orders
-- Cleans raw orders table and adds derived fields.
-- ============================================================

SELECT
    order_id,
    user_id,
    product_id,
    session_id,
    quantity,
    ROUND(unit_price_gbp, 2)        AS unit_price_gbp,
    ROUND(subtotal_gbp, 2)          AS subtotal_gbp,
    ROUND(discount_gbp, 2)          AS discount_gbp,
    ROUND(total_gbp, 2)             AS total_gbp,
    LOWER(status)                   AS status,
    DATE(created_at)                AS order_date,
    created_at                      AS order_timestamp
FROM orders
WHERE order_id IS NOT NULL
  AND user_id  IS NOT NULL
  AND total_gbp >= 0
