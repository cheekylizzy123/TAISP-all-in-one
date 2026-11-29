"""TAISP Hall of Builds. Run: .venv/bin/streamlit run app.py

Routes: ?e=<slug> exhibit page, ?page=submit submit flow, otherwise the gallery.
"""
import streamlit as st

import exhibit_page
import gallery

st.set_page_config(page_title="Hall of Builds", page_icon="🏛️", layout="wide")

slug = st.query_params.get("e")
page = st.query_params.get("page")

if slug:
    exhibit_page.show(slug)
elif page == "submit":
    st.info("The submit flow is coming next.")
else:
    gallery.show()
