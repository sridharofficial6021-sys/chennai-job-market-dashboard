import pandas as pd
import pytest

from jobmarket.__main__ import main
from jobmarket.clean import clean
from jobmarket.db import connect, load, named_queries, run
from jobmarket.sample_data import make


@pytest.fixture
def conn(tmp_path):
    csv = make(tmp_path / "postings.csv")
    c = connect(tmp_path / "t.db")
    load(c, clean(pd.read_csv(csv, dtype=str)))
    yield c
    c.close()


def test_ten_named_queries_exist():
    assert len(named_queries()) == 10


@pytest.mark.parametrize("name", list(named_queries()))
def test_every_query_runs_and_returns_rows(conn, name):
    assert len(run(conn, name)) > 0


def test_top_skills_counts_match_bridge_table(conn):
    top = run(conn, "top_skills")
    first = top.iloc[0]
    direct = conn.execute(
        "SELECT COUNT(*) FROM posting_skills ps JOIN skills s USING (skill_id) WHERE s.skill = ?", (first.skill,)
    ).fetchone()[0]
    assert first.postings == direct
    assert top["postings"].is_monotonic_decreasing


def test_top_skills_per_role_has_at_most_three_ranks(conn):
    df = run(conn, "top_skills_per_role")
    assert df["skill_rank"].max() <= 3


def test_fresher_share_is_a_percentage(conn):
    df = run(conn, "fresher_share")
    assert df["fresher_pct"].between(0, 100).all()
    assert df["postings"].sum() == conn.execute("SELECT COUNT(*) FROM postings").fetchone()[0]


def test_mode_columns_add_up(conn):
    df = run(conn, "mode_by_role")
    assert (df["on_site"] + df["hybrid"] + df["remote"] == df["total"]).all()


def test_running_total_ends_at_total(conn):
    df = run(conn, "daily_postings")
    assert df["running_total"].iloc[-1] == conn.execute("SELECT COUNT(*) FROM postings").fetchone()[0]


def test_unknown_query(conn):
    with pytest.raises(KeyError):
        run(conn, "nope")


def test_cli_build_and_query(tmp_path, capsys):
    csv = make(tmp_path / "p.csv")
    db = tmp_path / "cli.db"
    assert main(["build", "--input", str(csv), "--db", str(db), "--my-skills", "Python,SQL"]) == 0
    assert "duplicates dropped: 6" in capsys.readouterr().out
    assert main(["query", "top_skills", "--db", str(db)]) == 0
    assert "pct_of_postings" in capsys.readouterr().out
    assert main(["build", "--input", str(tmp_path / "missing.csv"), "--db", str(db)]) == 2
