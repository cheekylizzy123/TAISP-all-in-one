"""Crunch Week Checker: see which weeks of the semester have too much work due.
Run it with:  streamlit run app.py
"""
import csv
import io
from datetime import datetime, timedelta
from pathlib import Path

import streamlit as st

# The sample file sits next to this script, so the app works from any folder.
SAMPLE_FILE = Path(__file__).parent / "data" / "sample_deadlines.csv"

# More than this many hours due in one week = a crunch week (about two evenings of work).
WEEKLY_LIMIT = 15


def read_deadlines(text):
    """Turn CSV text (task, module, due, hours) into a list of dictionaries.
    Rows with a bad date or bad hours are skipped instead of crashing the app."""
    deadlines = []
    for row in csv.DictReader(io.StringIO(text)):
        try:
            due = datetime.strptime(row["due"].strip(), "%Y-%m-%d").date()
            hours = float(row["hours"])
        except (KeyError, ValueError):
            continue
        deadlines.append({"task": row["task"], "module": row["module"], "due": due, "hours": hours})
    return deadlines


def monday_of(day):
    """Weeks start on Monday, like the NTU teaching calendar."""
    return day - timedelta(days=day.weekday())


st.title("📅 Crunch Week Checker")
uploaded = st.file_uploader("Your deadlines (CSV: task, module, due, hours)", type="csv")
if uploaded is None:
    text = SAMPLE_FILE.read_text(encoding="utf-8")
    st.caption("Showing the sample semester. Upload your own CSV to check yours.")
else:
    text = uploaded.getvalue().decode("utf-8")

deadlines = read_deadlines(text)
limit = st.slider("Hours you can handle per week", 5, 40, WEEKLY_LIMIT)

# Add up the hours due in each week.
weeks = {}
for item in deadlines:
    monday = monday_of(item["due"])
    weeks[monday] = weeks.get(monday, 0) + item["hours"]

# Chart labels start with a number ("01", "02", ...) so the weeks stay in date order.
labels = []
hours = []
for number, monday in enumerate(sorted(weeks), start=1):
    labels.append(f"{number:02d} · {monday:%d %b}")
    hours.append(weeks[monday])
st.bar_chart({"Week": labels, "Hours": hours}, x="Week", y="Hours")

# List every week over the limit, biggest task first.
for monday in sorted(weeks):
    if weeks[monday] > limit:
        st.error(f"Crunch week of {monday:%d %b}: {weeks[monday]:g} hours due")
        for item in sorted(deadlines, key=lambda d: d["hours"], reverse=True):
            if monday_of(item["due"]) == monday:
                st.write(f"- {item['module']} {item['task']}: {item['hours']:g} h, due {item['due']:%a %d %b}")
