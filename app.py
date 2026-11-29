"""TAISP Hall of Builds. Run: .venv/bin/streamlit run app.py

Routes: ?e=<slug> exhibit page. (Gallery and submit flow come next.)
"""
import streamlit as st

import exhibit_page

st.set_page_config(page_title="Hall of Builds", page_icon="🏛️", layout="wide")

exhibit_page.show(st.query_params.get("e", "senior-memory"))
