USE niramoy_db;

SHOW TABLES LIKE 'activity_logs';
DESCRIBE activity_logs;
SELECT COUNT(*) AS total_activity_records
FROM activity_logs;

SELECT
    al.id AS activity_id,
    al.user_id,
    COALESCE(NULLIF(al.username, ''), u.username) AS username,
    COALESCE(NULLIF(al.email, ''), u.email) AS email,
    COALESCE(
        NULLIF(al.full_name, ''),
        NULLIF(up.full_name, ''),
        NULLIF(CONCAT_WS(' ', u.first_name, u.last_name), ''),
        COALESCE(NULLIF(al.username, ''), u.username)
    ) AS full_name,
    COALESCE(NULLIF(al.user_role, ''), UPPER(up.role)) AS user_role,
    al.action,
    al.description,
    al.related_table,
    al.related_record_id,
    al.ip_address,
    al.user_agent,
    al.created_at AS timestamp
FROM activity_logs AS al
LEFT JOIN auth_user AS u ON u.id = al.user_id
LEFT JOIN user_profiles AS up ON up.user_id = u.id
ORDER BY al.created_at DESC, al.id DESC;

-- C. Activity filtering.
-- Replace the example user ID and dates with the desired values.
SELECT * FROM activity_logs WHERE user_id = 1 ORDER BY created_at DESC;

SELECT * FROM activity_logs
WHERE UPPER(user_role) = 'USER'
ORDER BY created_at DESC;

SELECT * FROM activity_logs
WHERE UPPER(user_role) = 'DIETITIAN'
ORDER BY created_at DESC;

SELECT * FROM activity_logs
WHERE UPPER(user_role) = 'ADMIN'
ORDER BY created_at DESC;

SELECT * FROM activity_logs
WHERE action IN ('LOGIN', 'GOOGLE_LOGIN')
ORDER BY created_at DESC;

SELECT * FROM activity_logs
WHERE action = 'LOGOUT'
ORDER BY created_at DESC;

SELECT * FROM activity_logs
WHERE action IN ('REGISTER', 'GOOGLE_REGISTER')
ORDER BY created_at DESC;

SELECT * FROM activity_logs
WHERE created_at >= NOW() - INTERVAL 7 DAY
ORDER BY created_at DESC;

SELECT * FROM activity_logs
WHERE created_at >= NOW() - INTERVAL 30 DAY
ORDER BY created_at DESC;

SELECT * FROM activity_logs
WHERE created_at >= '2026-01-01 00:00:00'
  AND created_at < '2026-02-01 00:00:00'
ORDER BY created_at DESC;

-- D. Activity statistics.
SELECT COUNT(*) AS total_activities FROM activity_logs;

SELECT
    user_id,
    username,
    user_role,
    COUNT(*) AS activity_count
FROM activity_logs
GROUP BY user_id, username, user_role
ORDER BY activity_count DESC;

SELECT UPPER(user_role) AS user_role, COUNT(*) AS activity_count
FROM activity_logs
GROUP BY UPPER(user_role)
ORDER BY activity_count DESC;

SELECT action, COUNT(*) AS activity_count
FROM activity_logs
GROUP BY action
ORDER BY activity_count DESC;

SELECT DATE(created_at) AS activity_date, COUNT(*) AS activity_count
FROM activity_logs
GROUP BY DATE(created_at)
ORDER BY activity_date DESC;

SELECT user_id, username, COUNT(*) AS activity_count
FROM activity_logs
GROUP BY user_id, username
ORDER BY activity_count DESC
LIMIT 20;

SELECT * FROM activity_logs
ORDER BY created_at DESC, id DESC
LIMIT 50;

-- E. Security and administrative audit.
SELECT * FROM activity_logs
WHERE UPPER(user_role) = 'ADMIN'
ORDER BY created_at DESC;

SELECT * FROM activity_logs
WHERE action IN ('USER_ACTIVATE', 'USER_DEACTIVATE')
ORDER BY created_at DESC;

SELECT * FROM activity_logs
WHERE action IN ('DIETITIAN_APPROVE', 'DIETITIAN_REJECT')
ORDER BY created_at DESC;

SELECT * FROM activity_logs
WHERE action LIKE '%ROLE%'
ORDER BY created_at DESC;

-- Failed sign-in events omit the submitted email and credentials; repeated IPs can be reviewed.
SELECT ip_address, COUNT(*) AS failed_attempts, MAX(created_at) AS latest_attempt
FROM activity_logs
WHERE action = 'LOGIN_FAILED'
  AND ip_address IS NOT NULL
  AND created_at >= NOW() - INTERVAL 1 HOUR
GROUP BY ip_address
HAVING COUNT(*) >= 5
ORDER BY failed_attempts DESC, latest_attempt DESC;

-- F. Data integrity checks.
-- Historical rows whose auth_user records were removed; identity snapshots remain in activity_logs.
SELECT al.id, al.user_id, al.username, al.email, al.user_role, al.action, al.created_at
FROM activity_logs AS al
LEFT JOIN auth_user AS u ON u.id = al.user_id
WHERE al.user_id IS NOT NULL
  AND u.id IS NULL
ORDER BY al.created_at DESC;

SELECT u.id AS user_id, u.username, u.email
FROM auth_user AS u
LEFT JOIN activity_logs AS al ON al.user_id = u.id
WHERE al.id IS NULL
ORDER BY u.id;

SELECT
    user_id,
    action,
    related_table,
    related_record_id,
    description,
    created_at,
    COUNT(*) AS duplicate_count
FROM activity_logs
GROUP BY user_id, action, related_table, related_record_id, description, created_at
HAVING COUNT(*) > 1
ORDER BY duplicate_count DESC, created_at DESC;

SELECT
    COUNT(*) AS total_records,
    SUM(CASE WHEN created_at IS NULL THEN 1 ELSE 0 END) AS missing_timestamps
FROM activity_logs;
