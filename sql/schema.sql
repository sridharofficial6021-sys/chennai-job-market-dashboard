-- Star-like schema: one row per posting, skills in a bridge table (many-to-many).
-- Works in SQLite and PostgreSQL.
DROP TABLE IF EXISTS posting_skills;
DROP TABLE IF EXISTS postings;
DROP TABLE IF EXISTS skills;
DROP TABLE IF EXISTS companies;

CREATE TABLE companies (
    company_id INTEGER PRIMARY KEY,
    company    TEXT NOT NULL UNIQUE
);

CREATE TABLE skills (
    skill_id INTEGER PRIMARY KEY,
    skill    TEXT NOT NULL UNIQUE
);

CREATE TABLE postings (
    posting_id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(company_id),
    title      TEXT NOT NULL,
    role       TEXT NOT NULL,
    city       TEXT NOT NULL,
    mode       TEXT NOT NULL CHECK (mode IN ('On-site', 'Hybrid', 'Remote')),
    exp_min    INTEGER NOT NULL DEFAULT 0,
    exp_max    INTEGER NOT NULL DEFAULT 0,
    posted_on  DATE NOT NULL,
    source     TEXT,
    link       TEXT
);

CREATE TABLE posting_skills (
    posting_id INTEGER NOT NULL REFERENCES postings(posting_id),
    skill_id   INTEGER NOT NULL REFERENCES skills(skill_id),
    PRIMARY KEY (posting_id, skill_id)
);

CREATE INDEX idx_postings_role ON postings(role);
CREATE INDEX idx_postings_posted ON postings(posted_on);
CREATE INDEX idx_ps_skill ON posting_skills(skill_id);
