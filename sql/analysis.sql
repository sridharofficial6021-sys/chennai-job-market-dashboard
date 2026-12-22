-- Ten business questions about the Chennai fresher job market.
-- Each block starts with "-- name: <id>" so the Python code (and you) can run them one by one.
-- Standard SQL: runs in SQLite 3.25+ and PostgreSQL (week bucketing is done in Python for portability).

-- name: top_skills
-- Q1. Which 10 skills appear in the most postings?
SELECT s.skill,
       COUNT(*) AS postings,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM postings), 1) AS pct_of_postings
FROM posting_skills ps
JOIN skills s ON s.skill_id = ps.skill_id
GROUP BY s.skill
ORDER BY postings DESC, s.skill
LIMIT 10;

-- name: top_skills_per_role
-- Q2. Top 3 skills inside each role (window function ranks skills within a role).
WITH role_skill AS (
    SELECT p.role, s.skill, COUNT(*) AS postings
    FROM postings p
    JOIN posting_skills ps ON ps.posting_id = p.posting_id
    JOIN skills s ON s.skill_id = ps.skill_id
    GROUP BY p.role, s.skill
),
ranked AS (
    SELECT role, skill, postings,
           DENSE_RANK() OVER (PARTITION BY role ORDER BY postings DESC) AS skill_rank
    FROM role_skill
)
SELECT role, skill_rank, skill, postings
FROM ranked
WHERE skill_rank <= 3
ORDER BY role, skill_rank, skill;

-- name: fresher_share
-- Q3. What share of postings in each role is open to freshers (minimum experience 0)?
SELECT role,
       COUNT(*) AS postings,
       SUM(CASE WHEN exp_min = 0 THEN 1 ELSE 0 END) AS fresher_postings,
       ROUND(100.0 * SUM(CASE WHEN exp_min = 0 THEN 1 ELSE 0 END) / COUNT(*), 1) AS fresher_pct
FROM postings
GROUP BY role
ORDER BY fresher_pct DESC;

-- name: mode_by_role
-- Q4. On-site vs hybrid vs remote, per role.
SELECT role,
       SUM(CASE WHEN mode = 'On-site' THEN 1 ELSE 0 END) AS on_site,
       SUM(CASE WHEN mode = 'Hybrid'  THEN 1 ELSE 0 END) AS hybrid,
       SUM(CASE WHEN mode = 'Remote'  THEN 1 ELSE 0 END) AS remote,
       COUNT(*) AS total
FROM postings
GROUP BY role
ORDER BY total DESC;

-- name: top_hiring_companies
-- Q5. Companies with 3 or more postings (HAVING filters after grouping).
SELECT c.company, COUNT(*) AS postings, MIN(p.posted_on) AS first_seen, MAX(p.posted_on) AS last_seen
FROM postings p
JOIN companies c ON c.company_id = p.company_id
GROUP BY c.company
HAVING COUNT(*) >= 3
ORDER BY postings DESC, c.company;

-- name: daily_postings
-- Q6. Postings per day with the change from the previous day (LAG).
WITH daily AS (
    SELECT posted_on, COUNT(*) AS postings FROM postings GROUP BY posted_on
)
SELECT posted_on,
       postings,
       postings - LAG(postings) OVER (ORDER BY posted_on) AS change_vs_prev_day,
       SUM(postings) OVER (ORDER BY posted_on) AS running_total
FROM daily
ORDER BY posted_on;

-- name: skills_with_python
-- Q7. Which skills are most often asked together with Python? (self-join on the bridge table)
SELECT s2.skill AS paired_skill, COUNT(*) AS postings
FROM posting_skills a
JOIN skills s1 ON s1.skill_id = a.skill_id AND s1.skill = 'Python'
JOIN posting_skills b ON b.posting_id = a.posting_id AND b.skill_id <> a.skill_id
JOIN skills s2 ON s2.skill_id = b.skill_id
GROUP BY s2.skill
ORDER BY postings DESC, s2.skill
LIMIT 10;

-- name: experience_by_role
-- Q8. Average minimum and maximum experience asked, per role.
SELECT role,
       ROUND(AVG(exp_min), 2) AS avg_min_years,
       ROUND(AVG(exp_max), 2) AS avg_max_years,
       MAX(exp_max) AS highest_asked
FROM postings
GROUP BY role
ORDER BY avg_min_years;

-- name: postings_by_source
-- Q9. Where were postings found, and how many link directly to the company?
SELECT COALESCE(NULLIF(source, ''), 'Unknown') AS source,
       COUNT(*) AS postings
FROM postings
GROUP BY COALESCE(NULLIF(source, ''), 'Unknown')
ORDER BY postings DESC;

-- name: my_skill_match
-- Q10. For each posting, what share of its skills do I already have? (my skills are in the my_skills table)
WITH per_posting AS (
    SELECT p.posting_id, c.company, p.title, p.role,
           COUNT(*) AS skills_asked,
           SUM(CASE WHEN m.skill IS NOT NULL THEN 1 ELSE 0 END) AS skills_matched
    FROM postings p
    JOIN companies c ON c.company_id = p.company_id
    JOIN posting_skills ps ON ps.posting_id = p.posting_id
    JOIN skills s ON s.skill_id = ps.skill_id
    LEFT JOIN my_skills m ON m.skill = s.skill
    WHERE p.exp_min = 0
    GROUP BY p.posting_id, c.company, p.title, p.role
)
SELECT company, title, role, skills_asked, skills_matched,
       ROUND(100.0 * skills_matched / skills_asked, 0) AS match_pct
FROM per_posting
ORDER BY match_pct DESC, skills_asked DESC
LIMIT 15;
