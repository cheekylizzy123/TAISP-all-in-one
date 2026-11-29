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
