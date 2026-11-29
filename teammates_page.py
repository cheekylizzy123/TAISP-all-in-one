"""Find teammates (?page=teammates[&hack=<slug>]): open invites, skill filter, post an invite, "I'm interested".

Privacy: this page only ever reads invites.list_public(), so Telegram usernames can't reach it.
"""
import streamlit as st

import invites
import opportunities
import ownership
import ui
from ui import esc, icon

OTHER = "other"

CSS = f"""<style>
  .hb .inv-head {{ border-top: 6px solid {ui.AMBER}; margin: -16px -16px 10px; padding: 12px 16px 0; border-radius: 10px 10px 0 0; }}
  .hb .inv-who {{ font-family: "Bricolage Grotesque", system-ui, sans-serif; font-weight: 800; font-size: 18px; }}
  .hb .inv-year {{ color: {ui.MUTED}; font-size: 13px; }}
  .hb .hack-chip {{ background: #fbf0d4; color: {ui.AMBER_TEXT}; }}
  .hb .inv-row {{ margin-top: 8px; font-size: 14px; }}
  .hb .inv-row b {{ font-family: "JetBrains Mono", monospace; font-size: 11px; letter-spacing: .06em; color: {ui.AMBER_TEXT}; display: block; margin-bottom: 4px; }}
  .hb .sk {{ display: inline-block; background: #f3efe6; border: 1px solid {ui.BORDER}; border-radius: 99px; padding: 2px 9px; margin: 0 4px 4px 0; font-size: 12.5px; }}
  .hb .inv-meta {{ margin-top: 8px; display: flex; gap: 12px; font-size: 13px; color: {ui.MUTED}; flex-wrap: wrap; }}
  .hb .full {{ color: {ui.RUST}; font-weight: 700; }}
  .hb .notice {{ display: flex; gap: 8px; align-items: center; color: {ui.MUTED}; font-size: 14px; margin: 14px 2px 4px; }}
  .hb .notice .ico {{ color: {ui.AMBER_TEXT}; }}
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
    ui.page_style()
    ui.top_bar(back=("Home", "./"), bell_count=invites.unseen_count(ownership.poster_keys()))
    st.html(CSS)
    names = _hack_names()
    hack = st.query_params.get("hack")
    if hack not in names:
        hack = None

    st.html(f"""<div class="hb"><div class="pagehead">{icon("people")}<h2>Find teammates</h2></div>
      <div class="notice">{icon("bubble")} We only share your Telegram username with the poster you choose.</div>
      {f'<div class="filterline">Showing invites for <b>{esc(names[hack])}</b> · <a href="?page=teammates">Show all</a></div>' if hack else ""}
    </div>""")

    flash = st.session_state.pop("tm_flash", None)
    if flash:
        st.success(flash)

    post_area(names)

    items = invites.list_public(hack)
    all_skills = sorted({s for i in items for s in invites.skills(i["have"]) + invites.skills(i["need"])}, key=str.lower)
    skill = st.pills("Skill", all_skills, selection_mode="single", default=None, key="tm_skill") if all_skills else None
    if skill:
        items = [i for i in items if skill.lower() in (x.lower() for x in invites.skills(i["have"]) + invites.skills(i["need"]))]

    if not items:
        st.info("No open invites here yet. Be the first: post one above.")
        return
    mine = ownership.poster_keys()
    cols = st.columns(2, gap="medium")
    for n, inv in enumerate(items):
        with cols[n % 2]:
            card(inv, names, mine)


# ---------------------------------------------------------------- one invite card

def card(inv, names, mine):
    with st.container(border=True):
        have = "".join(f'<span class="sk">{esc(s)}</span>' for s in invites.skills(inv["have"]))
        need = "".join(f'<span class="sk">{esc(s)}</span>' for s in invites.skills(inv["need"]))
        spots = f'<span class="full">Team full</span>' if inv.get("full") else f'{inv["spots"]} spot{"s" if inv["spots"] != 1 else ""} open'
        st.html(f"""<div class="hb"><div class="inv-head">
          <span class="inv-who">{esc(inv["who"])}</span> <span class="inv-year">· {esc(inv["year"])}</span>
          <div style="margin-top:6px"><span class="chip hack-chip">{esc(names.get(inv["hack_slug"], inv["hack_slug"]))}</span>
          {'<span class="chip chip-sample">Sample</span>' if inv.get("sample") else ""}</div></div>
          <div class="inv-row"><b>BRINGS</b>{have}</div>
          <div class="inv-row"><b>LOOKING FOR</b>{need}</div>
          <div class="inv-meta"><span>{spots}</span><span>{icon("clock")} posted {esc(opportunities.ago(inv["posted"]))}</span></div>
        </div>""")
        iid = inv["id"]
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
        ok = st.checkbox("Your Telegram username will be shared only with the person who posted this invite.")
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
        elif not err and not ok:
            err = "Tick the box to agree to share your Telegram username with the poster."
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
        iid, key = st.session_state.pop("tm_posted")
        with st.container(border=True):
            st.markdown("**Your invite is live.** People who click *I'm interested* show up behind the bell. "
                        "To open your inbox on another device, keep this private link (shown only once):")
            st.code(ownership.invite_link(iid, key), language=None)
    if not st.session_state.get("tm_post_open"):
        st.button("＋ Post an open invite", on_click=lambda: st.session_state.update(tm_post_open=True))
        return
    opts = [o["slug"] for o in opportunities.list_open()] + [OTHER]
    with st.form("post-invite"):
        st.markdown("**Post an open invite**")
        hack = st.selectbox("Hackathon", opts, index=None, format_func=lambda s: names.get(s, s))
        c1, c2 = st.columns(2)
        who = c1.text_input("Your name", max_chars=60)
        year = c2.text_input("Year / course", max_chars=60)
        have = st.text_input("I bring (skills, comma-separated)", max_chars=200)
        need = st.text_input("Looking for (skills or roles, comma-separated)", max_chars=200)
        spots = st.number_input("Spots open", min_value=1, max_value=4, value=None, step=1)
        a, b, _ = st.columns([1, 1, 3])
        go = a.form_submit_button("Post invite", type="primary", width="stretch")
        cancel = b.form_submit_button("Cancel", width="stretch")
    if cancel:
        st.session_state.pop("tm_post_open", None)
        st.rerun()
    if go:
        missing = [n for n, v in [("the hackathon", hack), ("your name", who.strip()), ("year / course", year.strip()),
                                  ("what you bring", have.strip()), ("who you're looking for", need.strip()),
                                  ("spots open", spots)] if not v]
        if missing:
            st.error("Add " + ", ".join(missing) + ".")
            return
        iid, key = invites.post(hack, who.strip(), year.strip(), have.strip(), need.strip(), int(spots))
        ownership.remember_invite(iid, key)
        st.session_state.pop("tm_post_open", None)
        st.session_state.tm_posted = (iid, key)
        st.rerun()
