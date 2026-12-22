import shutil
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from jobmarket.clean import clean
from jobmarket.db import connect, load
from jobmarket.sample_data import make

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def app_copy(tmp_path):
    """Copy the project into tmp so the dashboard finds a fresh jobmarket.db next to it."""
    proj = tmp_path / "proj"
    shutil.copytree(ROOT / "dashboard", proj / "dashboard")
    shutil.copytree(ROOT / "jobmarket", proj / "jobmarket")
    shutil.copytree(ROOT / "sql", proj / "sql")
    csv = make(tmp_path / "p.csv")
    conn = connect(proj / "jobmarket.db")
    load(conn, clean(pd.read_csv(csv, dtype=str)))
    conn.close()
    return proj


def test_dashboard_renders_kpis(app_copy):
    at = AppTest.from_file(str(app_copy / "dashboard" / "app.py"), default_timeout=60).run()
    assert not at.exception
    assert at.title[0].value == "Chennai Fresher Job Market"
    assert at.metric[0].value == "180"
    at.checkbox[0].check().run()
    assert int(at.metric[0].value) < 180
