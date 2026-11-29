"""Find teammates (?page=teammates[&hack=<slug>]): open invites, skill filter, post an invite, "I'm interested".

Privacy: this page only ever reads invites.list_public(), so Telegram usernames can't reach it.
"""
import streamlit as st

import admin
import invites
import opportunities
import ownership
import trash
import ui
from ui import esc, icon

OTHER = "other"

CSS = f"""<style>
  .hb .inv-head {{ border-top: 6px solid {ui.AMBER}; margin: -16px -16px 10px; padding: 12px 16px 0; border-radius: 10px 10px 0 0; }}
  .hb .inv-who {{ font-family: "Archivo Black", system-ui, sans-serif; font-size: 18px; }}
  .hb .inv-year {{ color: {ui.MUTED}; font-size: 13px; }}
  .hb .hack-chip {{ background: #fbf0d4; color: {ui.AMBER_TEXT}; }}
  .hb .inv-row {{ margin-top: 8px; font-size: 14px; }}
  .hb .inv-row b {{ font-family: "JetBrains Mono", monospace; font-size: 11px; letter-spacing: .06em; color: {ui.AMBER_TEXT}; display: block; margin-bottom: 4px; }}
  .hb .sk {{ display: inline-block; background: #fff; border: 1px solid {ui.INK}; color: {ui.INK}; border-radius: 99px; padding: 3px 11px; margin: 0 4px 4px 0; font-size: 13px; }}
  .hb .inv-meta {{ margin-top: 8px; display: flex; gap: 12px; font-size: 13px; color: {ui.MUTED}; flex-wrap: wrap; }}
  .hb .full {{ color: {ui.RUST}; font-weight: 700; }}
  .hb .filterline {{ font-size: 14px; margin: 6px 2px 0; }}
  .hb .filterline a {{ color: {ui.AMBER_TEXT}; text-decoration: underline; }}
  .hb .pagehead {{ display: flex; align-items: center; gap: 10px; margin-top: 18px; }}
  .hb .pagehead .ico {{ color: {ui.AMBER_TEXT}; width: 24px; height: 24px; }}
  .hb .pagehead h2 {{ font-size: 28px; }}
</style>"""


def _go(**params):
    st.query_params.clear()
    st.query_params.update(params)


def _hack_names():
    names = {o["slug"]: o["title"] for o in opportunities.list_all()}
    names[OTHER] = "Other"
    return names


def show():
    st.html(CSS)
    names = _hack_names()
    hack = st.query_params.get("hack")
    if hack not in names:
        hack = None

    st.html(f"""<div class="hb"><div class="pagehead">{icon("people")}<h2>Find teammates</h2></div>
      {f'<div class="filterline">Showing invites for <b>{esc(names[hack])}</b> · <a href="?page=teammates">Show all</a></div>' if hack else ""}
    </div>""")

    flash = st.session_state.pop("tm_flash", None)
    if flash:
        st.success(flash)

    if admin.is_on():
        demo_box()
    post_area(names)

    items = invites.list_public(hack)
    opps = {o["slug"]: o for o in opportunities.list_all()}
    c1, c2 = st.columns([3, 1.3])
    skill = c1.pills("Skill", invites.SKILLS, selection_mode="single", default=None, key="tm_skill")
    level = c2.pills("Difficulty", opportunities.DIFFICULTIES, selection_mode="single", default=None, key="tm_diff")
    if skill:
        items = [i for i in items if skill in i["have"] + i["need"]]
    if level:
        items = [i for i in items if opportunities.difficulty(opps.get(i["hack_slug"], {})) == level]

    if not items:
        st.info("No open invites here yet. Be the first: post one above.")
        return
    mine = ownership.poster_keys()
    cols = st.columns(2, gap="medium")
    for n, inv in enumerate(items):
        with cols[n % 2]:
            card(inv, names, mine, opps)


# ---------------------------------------------------------------- one invite card

def card(inv, names, mine, opps):
    with st.container(border=True):
        have = "".join(f'<span class="sk">{esc(s)}</span>' for s in inv["have"])
        need = "".join(f'<span class="sk">{esc(s)}</span>' for s in inv["need"])
        who_line = " ".join(x for x in (inv.get("year"), inv.get("major")) if x)
        spots = f'<span class="full">Team full</span>' if inv.get("full") else f'{inv["spots"]} spot{"s" if inv["spots"] != 1 else ""} open'
        st.html(f"""<div class="hb"><div class="inv-head">
          <span class="inv-who">{esc(inv["who"])}</span> <span class="inv-year">· {esc(who_line)}</span>
          <div style="margin-top:6px;display:flex;gap:6px;flex-wrap:wrap;align-items:center"><span class="chip hack-chip">{esc(names.get(inv["hack_slug"], inv["hack_slug"]))}</span>
          {opportunities.difficulty_badge(opps.get(inv["hack_slug"], {}))}</div></div>
          <div class="inv-row"><b>BRINGS</b>{have}</div>
          <div class="inv-row"><b>LOOKING FOR</b>{need}</div>
          <div class="inv-meta"><span>{spots}</span><span>{icon("clock")} posted {esc(opportunities.ago(inv["posted"]))}</span></div>
        </div>""")
        iid = inv["id"]
        admin.delete_control(f"inv-{iid}", f"{inv['who']}'s invite", lambda: trash.trash_invite(iid))
        if iid in mine and invites.is_poster(iid, mine[iid]):
            a, b, c = st.columns(3)
            a.button("Your inbox", key=f"inbox-{iid}", width="stretch", on_click=_go, kwargs={"page": "invite-inbox"})
            b.button("Reopen" if inv.get("full") else "Mark full", key=f"full-{iid}", width="stretch",
                     on_click=invites.set_full, args=(iid, mine[iid], not inv.get("full")))
            _delete_button(c, iid, mine[iid])
        elif inv.get("full"):
            pass  # "Team full" is shown; no button
        elif ownership.has_sent(iid):
            st.button("Sent ✓", key=f"sent-{iid}", disabled=True, width="stretch")
        elif st.session_state.get("tm_open") == iid:
            interest_form(inv)
        else:
            st.button("I'm interested", key=f"int-{iid}", type="primary", width="stretch",
                      on_click=lambda i=iid: st.session_state.update(tm_open=i))


def _delete_button(col, iid, key):
    if st.session_state.get("tm_del") == iid:
        if col.button("Confirm delete", key=f"delc-{iid}", type="primary", width="stretch"):
            invites.delete(iid, key)
            ownership.forget_invite(iid)
            st.session_state.pop("tm_del", None)
            st.session_state.tm_flash = "Invite deleted, along with the Telegram usernames people shared with you."
            st.rerun()
    else:
        col.button("Delete", key=f"del-{iid}", width="stretch", on_click=lambda: st.session_state.update(tm_del=iid))


def interest_form(inv):
    with st.form(f"interest-{inv['id']}"):
        name = st.text_input("Your name", max_chars=60)
        tg = st.text_input("Your Telegram username", max_chars=33)
        msg = st.text_input("One-line message (optional)", max_chars=140)
        st.caption("Your Telegram username will be shared only with the person who posted this invite.")
        a, b = st.columns(2)
        send = a.form_submit_button("Send", type="primary", width="stretch")
        cancel = b.form_submit_button("Cancel", width="stretch")
    if cancel:
        st.session_state.pop("tm_open", None)
        st.rerun()
    if send:
        _, err = invites.clean_telegram(tg)
        if not name.strip():
            err = "Add your name."
        if not err:
            err = invites.add_interest(inv["id"], name, tg, msg)
        if err:
            st.error(err)
            return
        ownership.mark_sent(inv["id"])
        st.session_state.pop("tm_open", None)
        st.session_state.tm_flash = f"Sent! {inv['who']} will see your Telegram username and can message you."
        st.rerun()


# ---------------------------------------------------------------- post an open invite

def post_area(names):
    if st.session_state.get("tm_posted"):
        st.session_state.pop("tm_posted")
        st.success("Your invite is live. When someone clicks “I'm interested”, the bell at the top lights up.")
    if not st.session_state.get("tm_post_open"):
        st.button("＋ Post an open invite", on_click=lambda: st.session_state.update(tm_post_open=True))
        return
    opts = [o["slug"] for o in opportunities.list_open()]
    with st.form("post-invite"):
        st.markdown("**Post an open invite**")
        hack = st.selectbox("Hackathon", opts, index=None, format_func=lambda s: names.get(s, s))
        c1, c2, c3 = st.columns([2, 1, 1])
        who = c1.text_input("Your name", max_chars=60)
        major = c2.selectbox("Major", invites.MAJORS, index=None)
        year = c3.selectbox("Year", invites.YEARS, index=None)
        have = st.pills("I bring", invites.SKILLS, selection_mode="multi", default=None)
        need = st.pills("Looking for", invites.SKILLS, selection_mode="multi", default=None)
        spots = st.number_input("Spots open", min_value=1, max_value=4, value=None, step=1)
        a, b, _ = st.columns([1, 1, 3])
        go = a.form_submit_button("Post invite", type="primary", width="stretch")
        cancel = b.form_submit_button("Cancel", width="stretch")
    if cancel:
        st.session_state.pop("tm_post_open", None)
        st.rerun()
    if go:
        missing = [n for n, v in [("the hackathon", hack), ("your name", who.strip()), ("your major", major), ("your year", year),
                                  ("at least one tag under I bring", have), ("at least one tag under Looking for", need),
                                  ("spots open", spots)] if not v]
        if missing:
            st.error("Add " + ", ".join(missing) + ".")
            return
        iid, key = invites.post(hack, who.strip(), major, year, list(have), list(need), int(spots))
        ownership.remember_invite(iid, key)
        st.session_state.pop("tm_post_open", None)
        st.session_state.tm_posted = (iid, key)
        st.rerun()


# ---------------------------------------------------------------- admin: save / revert the demo state

def demo_box():
    """Admin mode only. Rehearse the demo (send "I'm interested", post or delete invites), then put it all back."""
    saved = invites.demo_saved_at()
    with st.container(border=True):
        st.markdown("**Demo state** (admin only)")
        st.caption(f"Saved {saved:%d %b, %H:%M}. Revert puts every invite back exactly as it was then: interest sent since "
                   "is removed, deleted invites come back, invites posted since go to the Trash, and this browser's "
                   "“Sent ✓” marks are cleared." if saved else "No demo state saved yet.")
        a, b = st.columns(2)
        if st.session_state.get("tm_demo_confirm") == "revert":
            a.markdown("**Revert all invites to the demo state?**")
            if a.button("Yes, revert", key="tm_demo_yes", type="primary", width="stretch"):
                ids = invites.revert_demo()
                ownership.unmark_sent(ids)
                for k in ("tm_demo_confirm", "tm_open", "tm_del"):
                    st.session_state.pop(k, None)
                st.session_state.tm_flash = "Invites are back to the demo state."
                st.rerun()
            if a.button("Cancel", key="tm_demo_no", width="stretch"):
                st.session_state.pop("tm_demo_confirm", None)
                st.rerun()
        else:
            a.button("↩ Revert to demo state", key="tm_demo_revert", width="stretch", disabled=saved is None,
                     on_click=lambda: st.session_state.update(tm_demo_confirm="revert"))
        if st.session_state.get("tm_demo_confirm") == "save":
            b.markdown("**Save the current invites as the demo state?**")
            if b.button("Yes, save", key="tm_demo_save_yes", type="primary", width="stretch"):
                invites.save_demo()
                st.session_state.pop("tm_demo_confirm", None)
                st.session_state.tm_flash = "Saved the current invites as the demo state."
                st.rerun()
            if b.button("Cancel", key="tm_demo_save_no", width="stretch"):
                st.session_state.pop("tm_demo_confirm", None)
                st.rerun()
        else:
            b.button("Save current as demo state", key="tm_demo_save", width="stretch",
                     on_click=lambda: st.session_state.update(tm_demo_confirm="save"))
