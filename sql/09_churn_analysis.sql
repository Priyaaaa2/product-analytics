-- ============================================================
-- 09 — Churn Analysis
-- Defines churned users as those with no activity in 30+ days.
-- ============================================================

WITH last_activity AS (
    SELECT
        user_id,
        MAX(DATE(created_at)) AS last_seen_date
    FROM events
    GROUP BY user_id
),

user_churn AS (
    SELECT
        u.user_id,
        u.acquisition_channel,
        u.country,
        u.is_premium,
        DATE(u.signup_date)              AS signup_date,
        la.last_seen_date,
        JULIANDAY('now') - JULIANDAY(la.last_seen_date) AS days_since_last_seen,
        CASE
            WHEN JULIANDAY('now') - JULIANDAY(la.last_seen_date) > 30 THEN 1
            ELSE 0
        END AS is_churned
    FROM users u
    LEFT JOIN last_activity la USING (user_id)
)

SELECT
    acquisition_channel,
    COUNT(*)                            AS total_users,
    SUM(is_churned)                     AS churned_users,
    COUNT(*) - SUM(is_churned)          AS active_users,
    ROUND(100.0 * SUM(is_churned) / COUNT(*), 2) AS churn_rate_pct,
    ROUND(AVG(days_since_last_seen), 1) AS avg_days_since_seen
FROM user_churn
GROUP BY acquisition_channel
ORDER BY churn_rate_pct ASC;
