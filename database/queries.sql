
-- HOOP HOUSE
-- CSC335 DATABASE SYSTEMS
-- SQL QUERIES




-- SECTION 1: STAFF DASHBOARD


-- Query 1: Count all customers

SELECT COUNT(*) AS total_customers
FROM users
WHERE role = 'customer';


-- Query 2: Count all gym sessions

SELECT COUNT(*) AS total_sessions
FROM gym_sessions;


-- Query 3: Count all teams

SELECT COUNT(*) AS total_teams
FROM teams;


-- Query 4: Count pending equipment requests

SELECT COUNT(*) AS pending_requests
FROM equipment_checkouts
WHERE status = 'requested';


-- ============================================
-- SECTION 2: GYM SESSIONS
-- ============================================

-- Query 5: Upcoming gym sessions

SELECT id, title, starts_at, capacity
FROM gym_sessions
WHERE starts_at >= datetime('now', 'localtime')
ORDER BY starts_at ASC
LIMIT 5;


-- Query 6: Session attendance and capacity

SELECT
    gs.id,
    gs.title,
    gs.starts_at,
    gs.capacity,
    COUNT(r.id) AS registered,
    gs.capacity - COUNT(r.id) AS available_spaces,
    CASE
        WHEN gs.capacity > 0 THEN
            ROUND(COUNT(r.id) * 100.0 / gs.capacity, 2)
        ELSE 0
    END AS percentage_full
FROM gym_sessions AS gs
LEFT JOIN registrations AS r
    ON gs.id = r.session_id
    AND r.status = 'registered'
GROUP BY gs.id, gs.title, gs.starts_at, gs.capacity
ORDER BY gs.starts_at ASC;


-- ============================================
-- SECTION 3: REGISTRATIONS
-- ============================================

-- Query 7: Display registration details

SELECT
    r.id AS registration_id,
    u.name AS customer_name,
    u.email,
    gs.title AS session_title,
    gs.starts_at,
    r.status
FROM registrations AS r
INNER JOIN users AS u
    ON r.user_id = u.id
INNER JOIN gym_sessions AS gs
    ON r.session_id = gs.id
ORDER BY gs.starts_at DESC;


-- Query 8: Count registrations by status

SELECT
    status,
    COUNT(*) AS total
FROM registrations
GROUP BY status;


-- ============================================
-- SECTION 4: TEAMS
-- ============================================

-- Query 9: Display teams and their captains

SELECT
    t.id,
    t.name AS team_name,
    u.name AS captain_name,
    t.max_players,
    t.description,
    t.recruiting
FROM teams AS t
INNER JOIN users AS u
    ON t.captain_id = u.id
ORDER BY t.name;


-- Query 10: Team membership totals

SELECT
    t.id,
    t.name AS team_name,
    t.max_players,
    COUNT(tm.user_id) AS total_members,
    t.max_players - COUNT(tm.user_id) AS open_positions
FROM teams AS t
LEFT JOIN team_memberships AS tm
    ON t.id = tm.team_id
GROUP BY t.id, t.name, t.max_players
ORDER BY total_members DESC;


-- Query 11: Display team join requests

SELECT
    tr.id AS request_id,
    t.name AS team_name,
    u.name AS customer_name,
    tr.status
FROM team_requests AS tr
INNER JOIN teams AS t
    ON tr.team_id = t.id
INNER JOIN users AS u
    ON tr.user_id = u.id
ORDER BY tr.id DESC;


-- ============================================
-- SECTION 5: LEAGUES
-- ============================================

-- Query 12: Display league enrollments

SELECT
    l.id AS league_id,
    l.name AS league_name,
    l.season,
    t.name AS team_name
FROM leagues AS l
LEFT JOIN league_teams AS lt
    ON l.id = lt.league_id
LEFT JOIN teams AS t
    ON lt.team_id = t.id
ORDER BY l.name, t.name;


-- Query 13: Count teams in each league

SELECT
    l.id,
    l.name AS league_name,
    l.season,
    COUNT(lt.team_id) AS total_teams
FROM leagues AS l
LEFT JOIN league_teams AS lt
    ON l.id = lt.league_id
GROUP BY l.id, l.name, l.season
ORDER BY total_teams DESC;


-- ============================================
-- SECTION 6: EQUIPMENT
-- ============================================

-- Query 14: Equipment inventory summary

SELECT
    COUNT(*) AS equipment_types,
    COALESCE(SUM(total_quantity), 0) AS total_equipment,
    COALESCE(SUM(available_quantity), 0) AS available_equipment,
    COALESCE(SUM(damaged_quantity), 0) AS damaged_equipment
FROM equipment;


-- Query 15: Equipment checkout history

SELECT
    ec.id AS checkout_id,
    u.name AS customer_name,
    e.name AS equipment_name,
    ec.quantity,
    ec.status,
    ec.requested_at,
    s.name AS staff_name
FROM equipment_checkouts AS ec
INNER JOIN users AS u
    ON ec.user_id = u.id
INNER JOIN equipment AS e
    ON ec.equipment_id = e.id
LEFT JOIN users AS s
    ON ec.staff_id = s.id
ORDER BY ec.requested_at DESC;


-- Query 16: Checkout totals by status

SELECT
    status,
    COUNT(*) AS total_checkouts,
    SUM(quantity) AS total_quantity
FROM equipment_checkouts
GROUP BY status;


-- ============================================
-- SECTION 7: REPORTS
-- ============================================

-- Query 17: Customers with active registrations,
-- team memberships, or team captain roles

SELECT
    u.id,
    u.name,
    u.email
FROM users AS u
WHERE u.role = 'customer'
AND (
    EXISTS (
        SELECT 1
        FROM registrations AS r
        WHERE r.user_id = u.id
        AND r.status = 'registered'
    )
    OR EXISTS (
        SELECT 1
        FROM team_memberships AS tm
        WHERE tm.user_id = u.id
    )
    OR EXISTS (
        SELECT 1
        FROM teams AS t
        WHERE t.captain_id = u.id
    )
)
ORDER BY u.name;


-- ============================================
-- SECTION 8: DATA MODIFICATION
-- Execute through Flask with bound parameters
-- and existing authorization/validation checks
-- ============================================

-- Query 18: Create or reactivate a registration
-- Requires customer_id and session_id parameters

INSERT INTO registrations (
    user_id,
    session_id,
    status
)
SELECT
    u.id,
    gs.id,
    'registered'
FROM users AS u
CROSS JOIN gym_sessions AS gs
WHERE u.id = :customer_id
AND u.role = 'customer'
AND gs.id = :session_id
AND gs.starts_at >= datetime('now', 'localtime')
AND (
    SELECT COUNT(*)
    FROM registrations AS r
    WHERE r.session_id = gs.id
    AND r.status = 'registered'
) < gs.capacity
ON CONFLICT(user_id, session_id)
DO UPDATE SET status = 'registered'
WHERE registrations.status = 'cancelled';


-- Query 19: Cancel a customer registration

UPDATE registrations
SET status = 'cancelled'
WHERE id = :registration_id
AND user_id = :customer_id
AND status = 'registered';


-- Query 20: Remove a non-captain team member

DELETE FROM team_memberships
WHERE team_id = :team_id
AND user_id = :customer_id
AND NOT EXISTS (
    SELECT 1
    FROM teams
    WHERE id = :team_id
    AND captain_id = :customer_id
);