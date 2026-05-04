-- ============================================================
-- 03 — Cohort Retention Analysis
-- Groups users by signup month (cohort) and tracks
-- what % return in subsequent months (Week 0, 1, 2, …).
-- ============================================================

WITH user_cohorts AS (
    SELECT
        user_id,
        DATE(signup_date, 'start of month') AS cohort_month
    FROM users
),

user_activity AS (
    SELECT
        e.user_id,
        DATE(e.created_at, 'start of month') AS activity_month
    FROM events e
    GROUP BY 1, 2
),

cohort_data AS (
    SELECT
        uc.cohort_month,
        ua.activity_month,
        COUNT(DISTINCT ua.user_id)                                AS active_users,
        -- Period index (0 = month of signup, 1 = 1 month later, …)
        CAST(
            (JULIANDAY(ua.activity_month) - JULIANDAY(uc.cohort_month)) / 30.0
        AS INTEGER)                                               AS period_number
    FROM user_cohorts uc
    JOIN user_activity ua USING (user_id)
    WHERE ua.activity_month >= uc.cohort_month
    GROUP BY 1, 2
),

cohort_sizes AS (
    SELECT cohort_month, COUNT(*) AS cohort_size
    FROM user_cohorts
    GROUP BY 1
)

SELECT
    cd.cohort_month,
    cs.cohort_size,
    cd.period_number,
    cd.active_users,
    ROUND(100.0 * cd.active_users / cs.cohort_size, 2) AS retention_pct
FROM cohort_data cd
JOIN cohort_sizes cs USING (cohort_month)
WHERE cd.period_number <= 5
ORDER BY cd.cohort_month, cd.period_number;
