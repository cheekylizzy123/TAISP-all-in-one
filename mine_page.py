"""Your submissions: every exhibit this browser holds an owner key for, with View / Edit."""
import streamlit as st

import editor
import ownership
from exhibits import ROOT, latest_version


def _go(**params):
    st.query_params.clear()
    st.query_params.update(params)


def _edit(slug):
    # Open the exhibit straight into its edit screen (exhibit_page checks the key again).
    st.session_state.editing = slug
    st.session_state.pop("edit_es", None)
    editor.clear_widgets("ed")
    _go(e=slug)


def show():
    st.button("← Back to the Hall", on_click=_go, type="tertiary")
    left, right = st.columns([4, 1], vertical_alignment="bottom")
    left.title("Your submissions")
    left.caption("Exhibits you can edit from this browser. Your edit links are remembered here; "
                 "on another device, paste an edit link below.")
    right.button("Submit a build →", type="primary", on_click=_go, kwargs={"page": "submit"}, width="stretch")

    mine = ownership.my_exhibits()
    if not mine:
        st.info("No submissions in this browser yet. Submit a build, or paste an edit link below to add one you own.")
    else:
        cols = st.columns(3)
        for i, ex in enumerate(mine):
            with cols[i % 3]:
                _card(ex)

    with st.expander("Add a submission with its edit link", expanded=not mine):
        link = st.text_input("Edit link", key="claim_link")
        if st.button("Add", key="claim_btn"):
            ex = ownership.claim_from_link(link)
            if ex:
                st.session_state.pop("claim_link", None)
                st.toast(f"Added {ex['title']}", icon="✅")
                st.rerun()
            else:
                st.error("That link doesn't match any exhibit. Check you copied the whole link.")


def _card(ex):
    v = latest_version(ex)
    n_comments = len(ex.get("comments", [])) + sum(len(h.get("comments", [])) for ver in ex.get("versions", [])
                                                  for h in ver.get("hotspots", []))
    with st.container(border=True):
        shot = ROOT / v.get("screenshot", "")
        if v.get("screenshot") and shot.is_file():
            st.image(str(shot), width="stretch")
        st.subheader(ex["title"], anchor=False)
        n_v, n_p = len(ex.get("versions", [])), len(v.get("hotspots", []))
        st.caption(f"{ex.get('room', '')}  ·  {n_v} version{'s' if n_v != 1 else ''}  ·  {n_p} pins  ·  💬 {n_comments}")
        a, b = st.columns(2)
        a.button("View", key=f"view-{ex['slug']}", on_click=_go, kwargs={"e": ex["slug"]}, width="stretch")
        b.button("✏️ Edit", key=f"edit-{ex['slug']}", on_click=_edit, args=(ex["slug"],), type="primary", width="stretch")
