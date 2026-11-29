"""Exhibit page: the HTML exhibit plus the discussion form (the only part that needs Streamlit)."""
import streamlit as st

from exhibits import TAGS, add_comment, load_exhibit, render_exhibit_html


def _back():
    st.query_params.clear()


def show(slug):
    st.button("← Back to the Hall", on_click=_back, type="tertiary")
    ex = load_exhibit(slug)
    if ex is None:
        st.error(f"No exhibit called '{slug}'.")
        return

    # After posting, reopen the exhibit on the thread that was just posted to.
    init = st.session_state.pop("exhibit_init", None) if st.session_state.get("exhibit_init_slug") == slug else None
    # Our own template; exhibit content goes in as escaped JSON data, never as raw HTML.
    st.iframe(render_exhibit_html(ex, init), height="content")
    discussion_form(ex)


def discussion_form(ex):
    threads = [("General discussion", None, None)]
    for v in ex.get("versions", []):
        for h in v.get("hotspots", []):
            threads.append((f"{v.get('label') or v['id']}  ·  #{h['n']} {h['label']}", v["id"], h["n"]))

    with st.container(border=True):
        st.subheader("Join the discussion")
        st.caption("Comments appear in Builder mode, under the hotspot they're about.")
        with st.form(f"comment-{ex['slug']}", clear_on_submit=True):
            c1, c2 = st.columns([2, 1])
            pick = c1.selectbox("Thread", range(len(threads)), format_func=lambda i: threads[i][0])
            who = c2.text_input("Your name", max_chars=60)
            tag = st.segmented_control("Tag", TAGS, default="Question")
            text = st.text_area("Comment", max_chars=1000, placeholder="What did you learn, what would you change, what's unclear?")
            if st.form_submit_button("Post comment", type="primary"):
                if not who.strip() or not text.strip():
                    st.warning("Add your name and a comment.")
                    return
                _, version_id, hotspot_n = threads[pick]
                add_comment(ex["slug"], version_id, hotspot_n, who.strip(), tag or "Question", text.strip())
                st.session_state.exhibit_init_slug = ex["slug"]
                st.session_state.exhibit_init = {
                    "mode": "builder", "version": version_id, "hotspot": hotspot_n,
                    "thread": "general" if hotspot_n is None else "hotspot",
                }
                st.toast("Comment posted", icon="✅")
                st.rerun()
