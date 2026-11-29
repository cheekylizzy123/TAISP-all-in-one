"""Invite inbox (?page=invite-inbox): for the poster only, who's interested in their invites.

The only page that shows Telegram usernames, and only after the poster key checks out.
Opening it marks everything seen (the bell goes back to 0).
"""
import streamlit as st

import invites
import opportunities
import ownership
import ui
from ui import esc, icon

CSS = f"""<style>
  .hb .pagehead {{ display: flex; align-items: center; gap: 10px; margin-top: 18px; }}
  .hb .pagehead .ico {{ color: {ui.AMBER_TEXT}; width: 24px; height: 24px; }}
  .hb .pagehead h2 {{ font-size: 28px; }}
  .hb .ib-head {{ border-top: 6px solid {ui.AMBER}; margin: -16px -16px 8px; padding: 12px 16px 0; border-radius: 10px 10px 0 0; }}
  .hb .ib-head b {{ font-family: "Bricolage Grotesque", system-ui, sans-serif; font-size: 18px; }}
  .hb .person {{ display: grid; grid-template-columns: 1fr auto; gap: 2px 12px; padding: 10px 0; border-top: 1px solid {ui.BORDER}; }}
  .hb .person .tg {{ font-family: "JetBrains Mono", monospace; color: {ui.TEAL}; text-decoration: underline; }}
  .hb .person .msg {{ grid-column: 1 / -1; color: {ui.MUTED}; font-size: 14px; }}
  .hb .person .t {{ color: {ui.MUTED}; font-size: 12px; text-align: right; }}
  .hb .new {{ background: {ui.AMBER}; color: {ui.INK}; border-radius: 99px; font-size: 10px; font-weight: 700; padding: 1px 7px; margin-left: 6px; }}
</style>"""


NOBODY = '<p class="muted" style="margin:6px 0">Nobody yet. You’ll see people here when they click “I’m interested”.</p>'


def _claim_from_link():
    """?inv=<id>&key=<secret> from the private link: remember it in this browser, then tidy the URL."""
    iid, key = st.query_params.get("inv"), st.query_params.get("key")
    if iid and key:
        if invites.is_poster(iid, key):
            ownership.remember_invite(iid, key)
        else:
            st.warning("That invite link isn't valid (the invite may have been deleted).")
        for k in ("inv", "key"):
            st.query_params.pop(k, None)


def show():
    ui.page_style()
    _claim_from_link()
    keys = ownership.poster_keys()
    ui.top_bar(back=("Home", "./"), bell_count=0)  # opening the inbox marks everything seen
    st.html(CSS)
    st.html(f'<div class="hb"><div class="pagehead">{icon("bell")}<h2>Your invites</h2></div></div>')
    names = {o["slug"]: o["title"] for o in opportunities.list_all()} | {"other": "Other"}

    mine = [(iid, key, invites.for_poster(iid, key)) for iid, key in keys.items()]
    mine = [(iid, key, inv) for iid, key, inv in mine if inv]
    if not mine:
        st.info("You haven't posted an invite from this browser. Post one on Find teammates, or open the private "
                "invite link you were shown when you posted.")
        st.button("Find teammates →", on_click=lambda: (st.query_params.clear(), st.query_params.update(page="teammates")))
        return
    st.caption("Only you can see these Telegram usernames. Deleting an invite deletes them too.")
    for iid, key, inv in sorted(mine, key=lambda t: t[2].get("posted", ""), reverse=True):
        with st.container(border=True):
            people = inv.get("interested", [])
            rows = "".join(f"""<div class="person">
                <span><b>{esc(p["name"])}</b>{'<span class="new">NEW</span>' if not p.get("seen") else ""}
                  · <a class="tg" href="https://t.me/{esc(p["telegram"])}" rel="noopener">@{esc(p["telegram"])}</a></span>
                <span class="t">{esc(opportunities.ago(p.get("time")))}</span>
                {f'<span class="msg">“{esc(p["message"])}”</span>' if p.get("message") else ""}</div>""" for p in reversed(people))
            st.html(f"""<div class="hb"><div class="ib-head"><b>{esc(names.get(inv["hack_slug"], inv["hack_slug"]))}</b>
                <span class="muted"> · {esc(inv["who"])} · {'Team full' if inv.get("full") else f'{inv["spots"]} spots open'}</span></div>
              {rows or NOBODY}</div>""")
            a, b, c = st.columns(3)
            a.button("Reopen" if inv.get("full") else "Mark full", key=f"ibfull-{iid}", width="stretch",
                     on_click=invites.set_full, args=(iid, key, not inv.get("full")))
            if st.session_state.get("ib_del") == iid:
                if b.button("Confirm delete", key=f"ibdelc-{iid}", type="primary", width="stretch"):
                    invites.delete(iid, key)
                    ownership.forget_invite(iid)
                    st.session_state.pop("ib_del", None)
                    st.rerun()
            else:
                b.button("Delete", key=f"ibdel-{iid}", width="stretch", on_click=lambda i=iid: st.session_state.update(ib_del=i))
            with c.popover("🔗 Private link", width="stretch"):
                st.caption("Open your inbox for this invite on another device. Don't share it.")
                st.code(ownership.invite_link(iid, key), language=None)
        invites.mark_seen(iid, key)  # rendered with NEW badges; next visit they're seen
