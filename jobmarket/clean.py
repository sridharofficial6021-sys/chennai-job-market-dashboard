"""Clean raw job postings into four tidy tables (companies, postings, skills, posting_skills)."""

from __future__ import annotations

import re
from dataclasses import dataclass

import pandas as pd

RAW_COLUMNS = ["company", "title", "location", "mode", "experience", "skills", "posted_on", "source", "link"]

# Order matters: the first matching pattern wins.
ROLE_RULES = [
    ("AI/ML", r"\b(ai|ml|machine learning|data scien|nlp|gen ?ai|deep learning)\b"),
    ("Data Analyst", r"\b(analyst|analytics|bi developer|power bi|reporting|mis)\b"),
    ("Backend", r"\b(backend|back end|back-end|django|fastapi|api developer|node)\b"),
    ("Python Developer", r"\bpython\b"),
    ("Graduate / Trainee", r"\b(trainee|graduate|get|fresher|associate|intern)\b"),
]
DEFAULT_ROLE = "Software Engineer"

SKILL_ALIASES = {
    "py": "Python", "python3": "Python", "postgres": "PostgreSQL", "postgresql": "PostgreSQL",
    "mysql": "MySQL", "ms sql": "SQL Server", "mssql": "SQL Server", "sql server": "SQL Server",
    "js": "JavaScript", "javascript": "JavaScript", "reactjs": "React", "react.js": "React",
    "node.js": "Node.js", "nodejs": "Node.js", "powerbi": "Power BI", "power bi": "Power BI",
    "ms excel": "Excel", "advanced excel": "Excel", "excel": "Excel", "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn", "scikit-learn": "scikit-learn",
    "ml": "Machine Learning", "machine learning": "Machine Learning",
    "dsa": "Data Structures", "data structures": "Data Structures", "oops": "OOP", "oop": "OOP",
    "git": "Git", "github": "Git", "rest": "REST API", "rest api": "REST API", "restful api": "REST API",
    "aws": "AWS", "docker": "Docker", "django": "Django", "fastapi": "FastAPI", "flask": "Flask",
    "pandas": "Pandas", "numpy": "NumPy", "sql": "SQL", "java": "Java", "c++": "C++", "c": "C",
    "tableau": "Tableau", "linux": "Linux", "nlp": "NLP", "genai": "GenAI", "gen ai": "GenAI",
}

MODE_MAP = {"wfo": "On-site", "office": "On-site", "onsite": "On-site", "on-site": "On-site",
            "on site": "On-site", "hybrid": "Hybrid", "remote": "Remote", "wfh": "Remote",
            "work from home": "Remote"}


@dataclass
class Tables:
    companies: pd.DataFrame
    postings: pd.DataFrame
    skills: pd.DataFrame
    posting_skills: pd.DataFrame
    dropped_duplicates: int


def role_category(title: str) -> str:
    t = title.lower()
    for role, pattern in ROLE_RULES:
        if re.search(pattern, t):
            return role
    return DEFAULT_ROLE


def normalise_skill(raw: str) -> str | None:
    s = raw.strip().strip(".").lower()
    if not s:
        return None
    return SKILL_ALIASES.get(s, raw.strip().strip(".").title() if len(s) > 3 else raw.strip().upper())


def parse_experience(text: str) -> tuple[int, int]:
    """'0-1 years' -> (0, 1); 'Fresher' -> (0, 0); '2+ yrs' -> (2, 2); blank -> (0, 0)."""
    t = str(text or "").lower()
    if not t.strip() or "fresher" in t:
        return 0, 0
    nums = [int(n) for n in re.findall(r"\d+", t)]
    if not nums:
        return 0, 0
    return (nums[0], nums[1]) if len(nums) > 1 else (nums[0], nums[0])


def normalise_mode(text: str, location: str = "") -> str:
    t = f"{text} {location}".lower()
    for key in ("hybrid", "remote", "work from home", "wfh"):
        if key in t:
            return MODE_MAP[key]
    return "On-site"


def clean(raw: pd.DataFrame) -> Tables:
    missing = set(RAW_COLUMNS) - set(raw.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    df = raw[RAW_COLUMNS].copy().fillna("")
    for col in ("company", "title", "location"):
        df[col] = df[col].astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
    df = df[(df["company"] != "") & (df["title"] != "")]
    df["posted_on"] = pd.to_datetime(df["posted_on"], errors="coerce", format="mixed")
    df = df[df["posted_on"].notna()]

    # The same job reposted keeps its link; without a link, fall back to company + title.
    link = df["link"].astype(str).str.strip().str.lower().str.rstrip("/")
    df["dedupe_key"] = link.where(link != "", df["company"].str.lower() + "|" + df["title"].str.lower())
    before = len(df)
    df = df.sort_values("posted_on").drop_duplicates("dedupe_key", keep="last")
    dropped = before - len(df)

    df["role"] = df["title"].map(role_category)
    exp = df["experience"].map(parse_experience)
    df["exp_min"] = [e[0] for e in exp]
    df["exp_max"] = [e[1] for e in exp]
    df["mode"] = [normalise_mode(m, loc) for m, loc in zip(df["mode"], df["location"], strict=True)]
    df["city"] = df["location"].str.split(",").str[0].str.strip().replace("", "Unknown")

    companies = (df[["company"]].drop_duplicates().sort_values("company").reset_index(drop=True))
    companies.insert(0, "company_id", range(1, len(companies) + 1))
    df = df.merge(companies, on="company").sort_values("posted_on").reset_index(drop=True)
    df.insert(0, "posting_id", range(1, len(df) + 1))

    pairs = []
    for pid, skills in zip(df["posting_id"], df["skills"], strict=True):
        seen = set()
        for part in re.split(r"[;,|/]", str(skills)):
            name = normalise_skill(part)
            if name and name not in seen:
                seen.add(name)
                pairs.append((pid, name))
    ps = pd.DataFrame(pairs, columns=["posting_id", "skill"])
    skills_tbl = pd.DataFrame({"skill": sorted(ps["skill"].unique())})
    skills_tbl.insert(0, "skill_id", range(1, len(skills_tbl) + 1))
    ps = ps.merge(skills_tbl, on="skill")[["posting_id", "skill_id"]]

    postings = df[["posting_id", "company_id", "title", "role", "city", "mode",
                   "exp_min", "exp_max", "posted_on", "source", "link"]].copy()
    postings["posted_on"] = postings["posted_on"].dt.strftime("%Y-%m-%d")
    return Tables(companies, postings, skills_tbl, ps, dropped)
