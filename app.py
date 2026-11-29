"""TAISP Hall of Builds. Run: .venv/bin/streamlit run app.py

For now this opens one exhibit (?e=<slug>, default: senior-memory).
The gallery comes in build step 3.
"""
import streamlit as st

from exhibits import add_sticky, load_exhibit, render_exhibit_html

st.set_page_config(page_title="Hall of Builds", page_icon="🏛️", layout="wide")

slug = st.query_params.get("e", "senior-memory")
ex = load_exhibit(slug)
if ex is None:
    st.error(f"No exhibit called '{slug}'.")
    st.stop()

# Our own template; exhibit content goes in as escaped JSON data, never as raw HTML.
st.iframe(render_exhibit_html(ex), height="content")

# Sticky-note form: the one part of the exhibit page that needs Streamlit.
st.subheader("Leave a peer note")
st.caption("Peer notes show up on the code panel in Builder mode.")
hotspots = ex.get("hotspots", [])
with st.form("sticky", clear_on_submit=True):
    who = st.text_input("Your name")
    hs = st.selectbox(
        "Which hotspot?",
        options=[h["n"] for h in hotspots],
        format_func=lambda n: f"{n}. " + next(h["label"] for h in hotspots if h["n"] == n),
    )
    text = st.text_area("Your note", max_chars=400)
    if st.form_submit_button("Pin it"):
        if not who.strip() or not text.strip():
            st.warning("Add your name and a note.")
        else:
            add_sticky(slug, who.strip(), hs, text.strip())
            st.rerun()
