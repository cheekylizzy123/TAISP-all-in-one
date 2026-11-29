"""TAISP Hall of Builds. Run: .venv/bin/streamlit run app.py

Routes: ?e=<slug> exhibit page, ?page=submit submit flow, ?page=mine your submissions, otherwise the gallery.
"""
import streamlit as st

import exhibit_page
import gallery
import mine_page
import ownership
import submit_page

st.set_page_config(page_title="Hall of Builds", page_icon="🏛️", layout="wide")

slug = st.query_params.get("e")
page = st.query_params.get("page")

if slug:
    exhibit_page.show(slug)
elif page == "submit":
    submit_page.show()
elif page == "mine":
    mine_page.show()
else:
    gallery.show()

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
route = (slug, page, st.session_state.get("editing"), st.query_params.get("ask"))
if st.session_state.get("_route") != route:
    st.session_state._route = route
    st.session_state._route_n = st.session_state.get("_route_n", 0) + 1
    # The counter makes the HTML differ each time, so Streamlit reloads the frame and the script runs again.
    st.iframe(f"<!-- route {st.session_state._route_n} -->" + SCROLL_TOP_JS, height=1)
