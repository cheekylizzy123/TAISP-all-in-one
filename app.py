"""TAISP Hall of Builds. Run: .venv/bin/streamlit run app.py

Routes: ?e=<slug> exhibit page. (Gallery and submit flow come next.)
"""
import streamlit as st

from exhibits import load_exhibit, render_exhibit_html

st.set_page_config(page_title="Hall of Builds", page_icon="🏛️", layout="wide")

slug = st.query_params.get("e", "senior-memory")
ex = load_exhibit(slug)
if ex is None:
    st.error(f"No exhibit called '{slug}'.")
    st.stop()

# Our own template; exhibit content goes in as escaped JSON data, never as raw HTML.
st.iframe(render_exhibit_html(ex), height="content")
