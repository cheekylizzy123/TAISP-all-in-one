"""Home page (/): opportunity feed (left) + your activity and three doors (right)."""
from datetime import datetime, timedelta

import streamlit as st

import invites
import opportunities
import ownership
import ui
from ui import esc, icon


def activity():
    """Real counts for this browser: unseen interest in your invites, recent comments and open WHYs on your exhibits."""
    mine = ownership.my_exhibits()
    week_ago = (datetime.now() - timedelta(days=7)).isoformat(timespec="minutes")
    comments = sum(1 for ex in mine for c in ex.get("comments", []) if c.get("time", "") >= week_ago)
    comments += sum(1 for ex in mine for v in ex.get("versions", []) for h in v.get("hotspots", [])
                    for c in h.get("comments", []) if c.get("time", "") >= week_ago)
    open_whys = [(ex, w) for ex in mine for v in ex.get("versions", []) for h in v.get("hotspots", [])
                 for w in h.get("whys", []) if not str(w.get("answer") or "").strip()]
    return {
        "interest": invites.unseen_count(ownership.poster_keys()),
        "comments": comments,
        "whys": len(open_whys),
        "why_link": f"?e={open_whys[0][0]['slug']}" if open_whys else "?page=mine",
    }


def _feed_html(opps):
    cards = []
    for o in opps:
        n = invites.open_count(o["slug"])
        tg = o.get("telegram_post_url") or ""
        tg_link = f'<a class="tg" href="{esc(tg)}" rel="noopener">Open in Telegram ↗</a>' if tg.startswith("https://") else ""
        cards.append(f"""
        <div class="opp">
          <div class="opp-top"><span class="kind">{esc(o.get("kind"))}</span>
            <span class="muted when">posted {esc(opportunities.ago(o.get("posted")))}</span>
            {'<span class="chip chip-sample">Sample</span>' if o.get("sample") else ""}</div>
          <h3>{esc(o.get("title"))}</h3>
          <p class="details">{esc(o.get("details"))}</p>
          <div class="opp-foot">
            <span class="chip chip-deadline">Closes {esc(opportunities.closes_label(o))}</span>
            <span class="invites">{icon("people")} {n} open invite{"s" if n != 1 else ""}</span>
            {tg_link}
            <a class="btn-amber" href="?page=teammates&hack={esc(o['slug'])}">Find teammates →</a>
          </div>
        </div>""")
    empty = '<p class="muted" style="padding:16px 18px">No open opportunities right now.</p>'
    return f"""<div class="hb"><section class="hb-card band-rust feed">
      <h2 class="sec">{icon("flag")} Opportunity feed</h2>
      {''.join(cards) or empty}
    </section></div>"""


def _side_html(a):
    def row(ic, n, text, href):
        off = " off" if not n else ""
        inner = f'{icon(ic)}<span class="t">{esc(text)}</span><span class="badge">{n}</span>'
        return f'<a class="arow{off}" href="{esc(href)}">{inner}</a>' if n else f'<div class="arow{off}">{inner}</div>'

    def door(band, ic, title, text, href, extra=""):
        return f"""<a class="door hb-card band-{band}" href="{href}">
          <div class="dh">{icon(ic)}<h3>{esc(title)}</h3>{extra}</div>
          <p>{esc(text)} <span class="go">{icon("arrow")}</span></p></a>"""

    return f"""<div class="hb side">
      <section class="hb-card band-teal act">
        <h2 class="sec">{icon("pulse")} Your activity</h2>
        {row("people", a["interest"], "people interested in your invite", "?page=invite-inbox")}
        {row("bubble", a["comments"], "new comments on your exhibits", "?page=mine")}
        {row("question", a["whys"], "WHY questions waiting for you", a["why_link"])}
      </section>
      {door("amber", "people", "Open Invites", "Scholars looking for teammates, by hackathon and skill", "?page=teammates")}
      {door("teal", "code", "Hackathon Submissions", "Finished builds with code walkthroughs and versions", "?page=hall")}
      {door("teal", "box", "Open Projects", "Still being built. Follow along or ask to join", "?page=open",
            '<span class="chip chip-sample soon">Coming soon</span>')}
    </div>"""


CSS = f"""<style>
  .hb .sec {{ font-size: 20px; display: flex; align-items: center; gap: 8px; padding: 14px 18px 6px; }}
  .hb .feed .sec .ico {{ color: {ui.RUST}; width: 20px; height: 20px; }}
  .hb .opp {{ border-top: 1px solid {ui.BORDER}; padding: 14px 18px; }}
  .hb .opp:first-of-type {{ border-top: 0; }}
  .hb .opp-top {{ display: flex; gap: 10px; align-items: center; flex-wrap: wrap; font-size: 12px; }}
  .hb .kind {{ font-family: "JetBrains Mono", monospace; font-weight: 600; letter-spacing: .06em; color: {ui.RUST}; }}
  .hb .opp h3 {{ font-size: 19px; margin: 6px 0 2px; }}
  .hb .details {{ margin: 0 0 10px; color: {ui.MUTED}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .hb .opp-foot {{ display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }}
  .hb .invites {{ color: {ui.AMBER_TEXT}; font-size: 13px; font-weight: 600; display: inline-flex; gap: 6px; align-items: center; }}
  .hb .invites .ico {{ width: 16px; height: 16px; }}
  .hb .tg {{ font-size: 13px; color: {ui.RUST}; }}
  .hb .opp-foot .btn-amber {{ margin-left: auto; }}
  .hb.side {{ display: grid; gap: 14px; }}
  .hb .act {{ padding-bottom: 8px; }}
  .hb .act .sec .ico, .hb .act .arow .ico {{ color: {ui.TEAL}; }}
  .hb .arow {{ display: flex; align-items: center; gap: 10px; padding: 9px 18px; font-size: 14px; }}
  .hb a.arow:hover {{ background: #f3f7f8; }}
  .hb .arow .t {{ flex: 1; }}
  .hb .arow .badge {{ min-width: 26px; text-align: center; border-radius: 99px; padding: 2px 8px; font-weight: 700; font-size: 12px;
                      background: {ui.TEAL}; color: #fff; }}
  .hb .arow.off {{ opacity: .45; }}
  .hb .arow.off .badge {{ background: {ui.BORDER}; color: {ui.MUTED}; }}
  .hb .door {{ display: block; padding: 14px 18px; transition: transform .12s, box-shadow .12s; }}
  .hb .door:hover {{ transform: translateY(-2px); box-shadow: 0 6px 16px rgba(43,36,25,.08); }}
  .hb .door .dh {{ display: flex; align-items: center; gap: 8px; }}
  .hb .door h3 {{ font-size: 18px; }}
  .hb .door p {{ margin: 6px 0 0; color: {ui.MUTED}; font-size: 14px; line-height: 1.45; }}
  .hb .door .go .ico {{ width: 14px; height: 14px; vertical-align: -2px; }}
  .hb .band-amber .dh .ico, .hb .band-amber .go .ico {{ color: {ui.AMBER_TEXT}; }}
  .hb .band-teal .dh .ico, .hb .band-teal .go .ico {{ color: {ui.TEAL}; }}
  .hb .door .soon {{ margin-left: auto; }}
</style>"""


def show():
    ui.page_style()
    a = activity()
    ui.top_bar(bell_count=a["interest"])
    st.html(CSS)
    left, right = st.columns([2.2, 1], gap="medium")
    with left:
        st.html(_feed_html(opportunities.list_open()))
    with right:
        st.html(_side_html(a))
