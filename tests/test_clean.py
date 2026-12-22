import pandas as pd
import pytest

from jobmarket.clean import clean, normalise_mode, normalise_skill, parse_experience, role_category


@pytest.mark.parametrize("title, role", [
    ("Python Developer - Fresher", "Python Developer"),
    ("Junior Data Analyst", "Data Analyst"),
    ("AI/ML Engineer Trainee", "AI/ML"),
    ("Backend Developer Trainee", "Backend"),
    ("Graduate Engineer Trainee", "Graduate / Trainee"),
    ("Embedded Software Engineer", "Software Engineer"),
])
def test_role_category(title, role):
    assert role_category(title) == role


@pytest.mark.parametrize("text, expected", [
    ("0-1 years", (0, 1)), ("Fresher", (0, 0)), ("2+ yrs", (2, 2)), ("", (0, 0)), ("1 - 3 Years", (1, 3)),
])
def test_parse_experience(text, expected):
    assert parse_experience(text) == expected


def test_skill_aliases():
    assert normalise_skill(" postgres ") == "PostgreSQL"
    assert normalise_skill("PowerBI") == "Power BI"
    assert normalise_skill("sklearn") == "scikit-learn"
    assert normalise_skill("") is None


def test_mode_uses_location_too():
    assert normalise_mode("", "Remote, India") == "Remote"
    assert normalise_mode("Hybrid", "Chennai") == "Hybrid"
    assert normalise_mode("", "Chennai") == "On-site"


def raw(**over):
    row = {"company": "Acme", "title": "Python Developer", "location": "Chennai", "mode": "On-site",
           "experience": "0-1 years", "skills": "Python; SQL; python", "posted_on": "2026-12-01",
           "source": "Lever", "link": "https://x.example/1"}
    row.update(over)
    return row


def test_clean_builds_bridge_table_and_dedupes():
    df = pd.DataFrame([
        raw(), raw(company=" acme ", posted_on="2026-12-03"),
        raw(company="Bluefin", title="Data Analyst", skills="SQL, Excel", link="https://x.example/2"),
    ])
    t = clean(df)
    assert t.dropped_duplicates == 1
    assert len(t.postings) == 2
    assert set(t.skills["skill"]) == {"Python", "SQL", "Excel"}
    assert len(t.posting_skills) == 4          # duplicate 'python' inside one posting counted once
    assert t.postings.loc[t.postings["title"] == "Python Developer", "posted_on"].item() == "2026-12-03"


def test_clean_rejects_missing_columns():
    with pytest.raises(ValueError):
        clean(pd.DataFrame([{"company": "x"}]))


def test_clean_drops_bad_dates_and_blank_titles():
    t = clean(pd.DataFrame([raw(posted_on="not a date"), raw(title=""), raw(company="Ok")]))
    assert len(t.postings) == 1


def test_without_links_company_and_title_decide_duplicates():
    t = clean(pd.DataFrame([raw(link=""), raw(company="ACME", link="")]))
    assert t.dropped_duplicates == 1
