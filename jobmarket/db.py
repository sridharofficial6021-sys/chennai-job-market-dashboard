"""Load the cleaned tables into SQLite and run the named queries in sql/analysis.sql."""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pandas as pd

from .clean import Tables

ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = ROOT / "sql"
DEFAULT_MY_SKILLS = ["Python", "SQL", "Git", "OOP", "Data Structures", "Excel", "C"]


def connect(path: Path | str) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def load(conn: sqlite3.Connection, tables: Tables, my_skills: list[str] | None = None) -> dict[str, int]:
    """Recreate the schema and insert every table. Returns row counts for a load check."""
    conn.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
    with conn:
        for name in ("companies", "skills", "postings", "posting_skills"):
            df: pd.DataFrame = getattr(tables, name)
            cols = ", ".join(df.columns)
            marks = ", ".join("?" for _ in df.columns)
            conn.executemany(f"INSERT INTO {name} ({cols}) VALUES ({marks})",
                             df.itertuples(index=False, name=None))
        conn.execute("DROP TABLE IF EXISTS my_skills")
        conn.execute("CREATE TABLE my_skills (skill TEXT PRIMARY KEY)")
        conn.executemany("INSERT INTO my_skills VALUES (?)", [(s,) for s in (my_skills or DEFAULT_MY_SKILLS)])
    counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ("companies", "skills", "postings", "posting_skills")}
    # Load check: every table must match the DataFrame it came from.
    for t, n in counts.items():
        expected = len(getattr(tables, t))
        if n != expected:
            raise RuntimeError(f"Load check failed for {t}: {n} rows in DB, {expected} expected")
    return counts


def named_queries(path: Path = SQL_DIR / "analysis.sql") -> dict[str, str]:
    """Split analysis.sql into {name: sql} using the '-- name: x' markers."""
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"^-- name: (\w+)\s*$", text, flags=re.MULTILINE)
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


def run(conn: sqlite3.Connection, name: str) -> pd.DataFrame:
    queries = named_queries()
    if name not in queries:
        raise KeyError(f"No query named '{name}'. Available: {', '.join(queries)}")
    return pd.read_sql_query(queries[name], conn)
