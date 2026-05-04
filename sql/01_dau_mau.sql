-- ============================================================
-- 01 — Daily Active Users (DAU) and Monthly Active Users (MAU)
-- DAU/MAU ratio is a key engagement health metric.
-- A ratio > 0.20 is considered healthy for consumer apps.
-- ============================================================

-- Daily Active Users
WITH daily_active AS (
    SELECT
        DATE(created_at)                              AS activity_date,
        COUNT(DISTINCT user_id)                       AS dau
    FROM events
    GROUP BY 1
),

-- Monthly Active Users (28-day rolling window)
monthly_active AS (
    SELECT
        d.activity_date,
        COUNT(DISTINCT e.user_id)                     AS mau_rolling_28d
    FROM daily_active d
    JOIN events e
        ON DATE(e.created_at) BETWEEN
            DATE(d.activity_date, '-27 days') AND d.activity_date
    GROUP BY d.activity_date
)

SELECT
    d.activity_date,
    d.dau,
    m.mau_rolling_28d,
    ROUND(CAST(d.dau AS FLOAT) / NULLIF(m.mau_rolling_28d, 0), 4) AS dau_mau_ratio
FROM daily_active d
JOIN monthly_active m USING (activity_date)
ORDER BY d.activity_date;
