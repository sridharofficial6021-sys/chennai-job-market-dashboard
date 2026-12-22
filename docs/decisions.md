# Design decisions (interview answers)

**WHERE vs HAVING?** WHERE filters rows before grouping; HAVING filters groups after aggregation (Q5 keeps
companies whose COUNT(*) is 3 or more).

**RANK vs DENSE_RANK vs ROW_NUMBER?** With ties 10, 10, 8: ROW_NUMBER gives 1,2,3; RANK gives 1,1,3;
DENSE_RANK gives 1,1,2. Q2 uses DENSE_RANK so tied skills share a place and "top 3" means three levels.

**Why a bridge table for skills?** Many-to-many relationship; it keeps one fact per row, avoids LIKE
'%Python%' searches, and allows the self-join in Q7.

**How were duplicates handled?** A reposted job keeps its URL, so the link is the key; without a link,
company + title (case-insensitive). The latest posting is kept, and the number dropped is reported.

**How did you handle dirty skill names?** An alias dictionary maps variants to one canonical name before
loading, so "postgres", "PostgreSQL" and "postgresql" count as one skill.

**Why SQLite?** Zero setup for anyone cloning the repo; the SQL is standard, so it runs on PostgreSQL.

**Why is week grouping done in Python?** SQLite and PostgreSQL use different date functions
(`strftime` vs `date_trunc`); doing it in pandas keeps every SQL file portable.

**How do you know the numbers are right?** A load check compares row counts after insert, and tests
recompute Q1's top value with a direct query and check that Q4's columns sum to the total.
