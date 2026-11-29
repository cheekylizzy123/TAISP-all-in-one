"""Your submissions: every exhibit this browser holds an owner key for, with View / Edit."""
import streamlit as st

import editor
import invites
import opportunities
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
    st.button("← Back to the Hall", on_click=_go, kwargs={"page": "hall"}, type="tertiary")
    left, right = st.columns([4, 1], vertical_alignment="bottom")
    left.title("Your submissions")
    left.caption("Everything you've submitted from this browser, plus any exhibit you've added with an edit link.")
    right.button("Submit a build →", type="primary", on_click=_go, kwargs={"page": "submit"}, width="stretch")

    mine = ownership.my_exhibits()
    if not mine:
        st.info("No submissions here yet. Submit a build, or paste an edit link a teammate sent you below.")
    else:
        cols = st.columns(3)
        for i, ex in enumerate(mine):
            with cols[i % 3]:
                _card(ex)

    my_invites = [inv for iid, key in ownership.poster_keys().items() if (inv := invites.for_poster(iid, key))]
    if my_invites:
        st.subheader("Your invites", anchor=False)
        names = {o["slug"]: o["title"] for o in opportunities.list_all()} | {"other": "Other"}
        for inv in my_invites:
            new = sum(1 for p in inv.get("interested", []) if not p.get("seen"))
            c1, c2 = st.columns([4, 1], vertical_alignment="center")
            c1.markdown(f"**{names.get(inv['hack_slug'], inv['hack_slug'])}** · looking for {inv['need']}"
                        + (" · Team full" if inv.get("full") else "") + f" · {len(inv.get('interested', []))} interested"
                        + (f" (**{new} new**)" if new else ""))
            c2.button("Open inbox", key=f"mi-{inv['id']}", on_click=_go, kwargs={"page": "invite-inbox"}, width="stretch")

    with st.expander("Got an edit link from a teammate, or submitted on another device? Paste it here", expanded=not mine):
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
        shot = ROOT / (v.get("screenshot") or "")
        if v.get("screenshot") and shot.is_file():
            st.image(str(shot), width="stretch")
        elif v.get("diagram", {}).get("nodes"):
            st.graphviz_chart(editor._dot(v["diagram"]), width="stretch")
        st.subheader(ex["title"], anchor=False)
        n_v, n_p = len(ex.get("versions", [])), len(v.get("hotspots", []))
        st.caption(f"{ex.get('room', '')}  ·  {n_v} version{'s' if n_v != 1 else ''}  ·  {n_p} pins  ·  💬 {n_comments}")
        who = ownership.who_am_i(ex)
        if who and who != "owner":
            st.caption(f"You're editing as **{who}**")
        a, b, c = st.columns(3)
        a.button("View", key=f"view-{ex['slug']}", on_click=_go, kwargs={"e": ex["slug"]}, width="stretch")
        b.button("✏️ Edit", key=f"edit-{ex['slug']}", on_click=_edit, args=(ex["slug"],), type="primary", width="stretch")
        with c.popover("🔗 Link", width="stretch"):
            st.caption("Your private edit link. Open it on another device to edit there. "
                       "For teammates' links: Edit → Team edit links.")
            st.code(ownership.edit_link(ex["slug"], ownership.keys()[ex["slug"]]), language=None)
