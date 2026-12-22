"""Generate SAMPLE (synthetic) postings so the project runs before you collect real ones.

Every company name here is made up. Replace data/raw/postings.csv with postings you collected yourself
(for example, an export of the "ALL freshers job" tab) before drawing any conclusion.
"""

from __future__ import annotations

import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

COMPANIES = ["Acme Analytics", "Bluefin Labs", "Coral Systems", "Delta Fintech", "Evergreen AI",
             "Fusion Tech", "Granite Software", "Harbor Data", "Indigo Cloud", "Jasper Robotics",
             "Kestrel Health Tech", "Lotus Payments", "Maple Logistics IT", "Nimbus Retail Tech"]
TEMPLATES = [
    ("Python Developer - Fresher", "Python; OOP; SQL; Git; Django", "0-1 years"),
    ("Junior Python Developer", "Python; Flask; REST API; MySQL; Git", "0-2 years"),
    ("Backend Developer Trainee", "Python; FastAPI; PostgreSQL; Docker; REST API", "0-1 years"),
    ("Backend Engineer", "Python; Django; PostgreSQL; AWS; Docker", "2-4 years"),
    ("Junior Data Analyst", "SQL; Excel; Power BI; Python", "0-1 years"),
    ("Data Analyst", "SQL; Power BI; Excel; Tableau", "1-3 years"),
    ("MIS / Reporting Analyst", "Excel; SQL; Power BI", "Fresher"),
    ("AI/ML Engineer Trainee", "Python; Machine Learning; Pandas; NumPy; scikit-learn", "0-1 years"),
    ("Machine Learning Engineer", "Python; Machine Learning; NLP; AWS; Docker", "2-5 years"),
    ("Graduate Engineer Trainee", "C; Data Structures; OOP; SQL", "Fresher"),
    ("Software Engineer Trainee", "Java; Data Structures; SQL; Git", "0-1 years"),
    ("Associate Software Engineer", "Java; Python; SQL; Data Structures; Git", "0-2 years"),
]
MODES = ["On-site", "On-site", "On-site", "Hybrid", "Hybrid", "Remote"]
SOURCES = ["Company careers page", "Greenhouse", "Lever", "Workday", "Naukri", "LinkedIn"]


def make(path: Path = Path("data/raw/postings.csv"), n: int = 180, seed: int = 42) -> Path:
    rnd = random.Random(seed)
    rows = []
    start = date(2026, 11, 23)
    for _ in range(n):
        title, skills, exp = rnd.choice(TEMPLATES)
        company = rnd.choice(COMPANIES)
        mode = rnd.choice(MODES)
        loc = "Chennai, Tamil Nadu" if mode != "Remote" else "Remote, India"
        skill_list = skills.split("; ")
        if rnd.random() < 0.3:
            skill_list = [s.lower() if rnd.random() < 0.5 else s for s in skill_list]  # messy case
        rows.append({
            "company": company if rnd.random() > 0.1 else f"  {company} ",
            "title": title, "location": loc, "mode": mode, "experience": exp,
            "skills": ", ".join(skill_list) if rnd.random() < 0.3 else "; ".join(skill_list),
            "posted_on": (start + timedelta(days=rnd.randint(0, 27))).isoformat(),
            "source": rnd.choice(SOURCES),
            "link": f"https://careers.example.com/{company.split()[0].lower()}/{rnd.randint(1000, 9999)}",
        })
    rows += rows[:6]  # deliberate duplicates
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


if __name__ == "__main__":
    print("wrote", make())
