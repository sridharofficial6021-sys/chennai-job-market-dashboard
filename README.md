# Chennai Fresher Job Market Dashboard

![tests](https://github.com/sridharofficial6021-sys/chennai-job-market-dashboard/actions/workflows/tests.yml/badge.svg)
![python](https://img.shields.io/badge/python-3.10%2B-blue) ![sql](https://img.shields.io/badge/SQL-SQLite%20%7C%20PostgreSQL-336791)

An end-to-end data analyst project: clean job postings with **pandas**, model them in a normalised **SQL**
database, answer ten business questions with **joins, CTEs, window functions and HAVING**, and explore the
results in an interactive **Streamlit** dashboard.

![dashboard](docs/screenshots/dashboard.png)

## Questions answered (sql/analysis.sql)

| # | Question | SQL techniques |
|---|---|---|
| 1 | Which skills appear in the most postings? | JOIN, GROUP BY, scalar subquery |
| 2 | Top 3 skills inside each role | CTE, `DENSE_RANK() OVER (PARTITION BY …)` |
| 3 | Share of postings open to freshers, per role | conditional aggregation `SUM(CASE …)` |
| 4 | On-site vs hybrid vs remote per role | pivot with `CASE` |
| 5 | Companies with 3+ postings | `HAVING` |
| 6 | Postings per day, change vs previous day, running total | `LAG`, running `SUM() OVER` |
| 7 | Skills most often asked together with Python | self-join on a bridge table |
| 8 | Average experience asked per role | `AVG`, `MAX` |
| 9 | Where postings were found | `COALESCE`, `NULLIF` |
| 10 | Which fresher postings match my skills best | `LEFT JOIN` to my skills, percentage |

## Data model

```mermaid
erDiagram
    companies ||--o{ postings : posts
    postings ||--o{ posting_skills : requires
    skills ||--o{ posting_skills : "is required by"
    companies { int company_id PK
                text company }
    postings  { int posting_id PK
                int company_id FK
                text title
                text role
                text city
                text mode
                int exp_min
                int exp_max
                date posted_on }
    skills    { int skill_id PK
                text skill }
    posting_skills { int posting_id FK
                     int skill_id FK }
```

Skills live in a bridge table because one posting asks for many skills and one skill appears in many
postings (many-to-many). Storing "Python; SQL; Git" in one text column would make Q1, Q2 and Q7 impossible
to write cleanly.

## Cleaning rules (jobmarket/clean.py)

- Titles mapped to 6 role categories with ordered regex rules
- 50+ skill aliases merged (`postgres` → PostgreSQL, `PowerBI` → Power BI, `sklearn` → scikit-learn)
- Experience text parsed: `0-1 years` → 0–1, `Fresher` → 0–0, `2+ yrs` → 2–2
- Work mode taken from the mode or the location (`Remote, India`)
- Duplicates removed by link (a reposted job keeps its link), else by company + title
- Bad dates and blank titles dropped; a load check confirms every table's row count

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
python -m jobmarket.sample_data            # SAMPLE data, made-up companies (see below)
python -m jobmarket build --my-skills "Python,SQL,Git,OOP,Data Structures,Excel,C"
python -m jobmarket query                  # list the 10 queries
python -m jobmarket query top_skills_per_role
streamlit run dashboard/app.py             # opens http://localhost:8501
pytest --cov
```

Open the database yourself with `sqlite3 jobmarket.db` or DB Browser for SQLite
(`sudo apt install sqlitebrowser`) and run any query from `sql/analysis.sql`.

## Use real data

The included generator creates **synthetic** postings with made-up company names so the project runs
anywhere; its numbers say nothing about the real market. For real insight, collect 150+ postings yourself
(for example from the daily job search's "ALL freshers job" sheet) into `data/raw/postings.csv` using the
columns in `data/raw/postings_template.csv`:

`company, title, location, mode, experience, skills, posted_on, source, link` (skills separated by `;`)

Then rerun `python -m jobmarket build` and the dashboard. Write your findings in this README.

## PostgreSQL

`sql/schema.sql` and `sql/analysis.sql` are standard SQL and run unchanged on PostgreSQL 13+. Load the
cleaned tables with `\copy` or pandas `to_sql`.

## Tests

36 tests: cleaning rules (roles, experience, aliases, modes, duplicates), all ten queries run, counts
cross-checked against direct SQL, mode columns add up, running total equals the total, CLI, and the
dashboard renders and filters (Streamlit `AppTest`).

## Licence

MIT
