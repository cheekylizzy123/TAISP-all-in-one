"""Admin mode only (?page=trash): everything deleted, newest first, with Restore."""
import streamlit as st

import admin
import trash
from ui import esc


def show():
    if not admin.is_on():
        st.info("This page is only for admins.")
        return
    st.title("Trash")
    st.caption("Deleted listings are moved here, not erased. Restore puts them back where they were.")
    done = st.session_state.pop("trash_flash", None)
    if done:
        st.success(done)
    items = trash.items()
    if not items:
        st.info("The trash is empty.")
        return
    for it in items:
        with st.container(border=True):
            a, b = st.columns([5, 1], vertical_alignment="center")
            a.html(f'<div class="hb"><b>{esc(it["title"])}</b><br><span class="muted">{esc(trash.KINDS[it["kind"]])} · deleted '
                   f'{esc(it["deleted_at"].replace("T", " "))}</span></div>')
            if b.button("Restore", key=f"restore-{it['id']}", width="stretch"):
                try:
                    trash.restore(it["id"])
                except trash.TrashError as e:
                    st.error(str(e))
                    continue
                st.session_state.trash_flash = f"Restored {it['title']}."
                st.rerun()
