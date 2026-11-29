"""TAISP Hall of Builds. Run: .venv/bin/streamlit run app.py

Routes: / home · ?page=hall Hackathon Wins (gallery) · ?page=open Open Projects · ?page=teammates[&hack=<slug>]
Find teammates · ?page=invite-inbox · ?e=<slug> exhibit · ?page=submit · ?page=mine your submissions.
"""
import streamlit as st

import exhibit_page
import gallery
import home_page
import inbox_page
import mine_page
import open_page
import ownership
import submit_page
import teammates_page
import ui

st.set_page_config(page_title="TAISP Archives", page_icon="🏛️", layout="wide")

ui.global_style()

slug = st.query_params.get("e")
page = st.query_params.get("page")

if slug:
    exhibit_page.show(slug)
elif page == "submit":
    submit_page.show()
elif page == "mine":
    mine_page.show()
elif page == "hall":
    gallery.show()
elif page == "open":
    open_page.show()
elif page == "teammates":
    teammates_page.show()
elif page == "invite-inbox":
    inbox_page.show()
else:
    home_page.show()

ownership.sync()  # keep the owner-keys cookie up to date

SCROLL_TOP_JS = """<script>
  const go = () => {
    try {
      parent.scrollTo(0, 0);
      parent.document.querySelectorAll('[data-testid="stMain"], [data-testid="stAppViewContainer"]').forEach((e) => e.scrollTop = 0);
    } catch (e) {}
  };
  // The exhibit frame grows as it loads, so check again for a moment.
  [0, 100, 300, 700, 1200, 2000].forEach((ms) => setTimeout(go, ms));
</script>"""

# Streamlit keeps the scroll position between "pages". When the page changes (opening an exhibit,
# publishing, finishing an edit), jump back to the top. Same-page reruns (e.g. posting a comment) don't.
route = (slug, page, st.session_state.get("editing"), st.query_params.get("ask"), st.query_params.get("reply"))
if st.session_state.get("_route") != route:
    st.session_state._route = route
    st.session_state._route_n = st.session_state.get("_route_n", 0) + 1
    # The counter makes the HTML differ each time, so Streamlit reloads the frame and the script runs again.
    st.iframe(f"<!-- route {st.session_state._route_n} -->" + SCROLL_TOP_JS, height=1)
