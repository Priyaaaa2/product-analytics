-- ============================================================
-- dbt-style Staging Model: stg_events
-- Cleans and standardises the raw events table.
-- ============================================================

SELECT
    event_id,
    user_id,
    session_id,
    LOWER(event_type)       AS event_type,
    product_id,
    page,
    LOWER(device)           AS device,
    UPPER(country)          AS country,
    DATE(created_at)        AS event_date,
    created_at              AS event_timestamp
FROM events
WHERE event_id IS NOT NULL
  AND user_id  IS NOT NULL
  AND event_type IN (
      'page_view','product_view','add_to_cart','checkout_start','purchase'
  )
