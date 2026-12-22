"""Streamlit dashboard: streamlit run dashboard/app.py"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from jobmarket.db import connect, run  # noqa: E402

DB = Path(__file__).resolve().parents[1] / "jobmarket.db"
st.set_page_config(page_title="Chennai Fresher Job Market", layout="wide")

if not DB.exists():
    st.error("jobmarket.db not found. Run: python -m jobmarket build")
    st.stop()

conn = connect(DB)
postings = pd.read_sql_query(
    "SELECT p.*, c.company FROM postings p JOIN companies c USING (company_id)", conn, parse_dates=["posted_on"]
)

st.title("Chennai Fresher Job Market")
first, last = postings["posted_on"].min(), postings["posted_on"].max()
st.caption(f"{len(postings)} postings · {first:%d %b %Y} – {last:%d %b %Y}")

with st.sidebar:
    st.header("Filters")
    roles = st.multiselect("Role", sorted(postings["role"].unique()), default=sorted(postings["role"].unique()))
    modes = st.multiselect("Work mode", ["On-site", "Hybrid", "Remote"], default=["On-site", "Hybrid", "Remote"])
    fresher_only = st.checkbox("Fresher-eligible only (0 years minimum)")
view = postings[postings["role"].isin(roles) & postings["mode"].isin(modes)]
if fresher_only:
    view = view[view["exp_min"] == 0]

k1, k2, k3, k4 = st.columns(4)
k1.metric("Postings", len(view))
k2.metric("Fresher-eligible", f"{(view['exp_min'] == 0).mean():.0%}" if len(view) else "–")
k3.metric("Remote", f"{(view['mode'] == 'Remote').mean():.0%}" if len(view) else "–")
k4.metric("Companies", view["company"].nunique())

ids = tuple(view["posting_id"].tolist()) or (-1,)
marks = ",".join("?" * len(ids))
skills = pd.read_sql_query(
    f"SELECT s.skill, COUNT(*) AS postings FROM posting_skills ps JOIN skills s USING (skill_id) "
    f"WHERE ps.posting_id IN ({marks}) GROUP BY s.skill ORDER BY postings DESC LIMIT 12", conn, params=ids
)

left, right = st.columns(2)
left.plotly_chart(px.bar(skills.iloc[::-1], x="postings", y="skill", orientation="h", title="Most requested skills"),
                  use_container_width=True)
mode_role = view.groupby(["role", "mode"]).size().reset_index(name="postings")
right.plotly_chart(px.bar(mode_role, x="role", y="postings", color="mode", barmode="group",
                          title="Work mode by role"), use_container_width=True)

weekly = view.set_index("posted_on").resample("W-MON")["posting_id"].count().reset_index(name="postings")
st.plotly_chart(px.line(weekly, x="posted_on", y="postings", markers=True, title="Postings per week"),
                use_container_width=True)

st.subheader("Best matches for my skills (fresher roles)")
st.dataframe(run(conn, "my_skill_match"), use_container_width=True, hide_index=True)
