"""Home page (/): compact hero (logo, headline, three steps, robot), then opportunity feed + activity + doors."""
from datetime import datetime, timedelta

import streamlit as st

import invites
import opportunities
import ownership
import robot
import ui
from exhibits import all_comment_times
from ui import esc, icon


def activity():
    """Real counts for this browser: unseen interest in your invites, and comments (+ replies) on your exhibits
    in the last 7 days."""
    week_ago = (datetime.now() - timedelta(days=7)).isoformat(timespec="minutes")
    comments = sum(1 for ex in ownership.my_exhibits() for t in all_comment_times(ex) if t >= week_ago)
    return {"interest": invites.unseen_count(ownership.poster_keys()), "comments": comments}


# ---------------------------------------------------------------- hero (one self-contained frame: robot clicks never rerun)

def _hero_html():
    steps = [("01", "Spot a hackathon", "#feed", ui.ORANGE), ("02", "Find your team", "?page=teammates", ui.PEACH),
             ("03", "Learn from past builds", "?page=hall", ui.PURPLE)]
    pills = "".join(
        f'<a class="step" href="{href}" data-go="{href}"><span class="no" style="background:{bg};color:{"#fff" if bg == ui.PURPLE else ui.INK}">{n}</span>'
        f'{esc(label)}</a>' for n, label, href, bg in steps)
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Archivo+Black&family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<style>
  * {{ box-sizing: border-box; }}
  html, body {{ margin: 0; background: transparent; font-family: Inter, system-ui, sans-serif; color: {ui.INK}; }}
  .hero {{ margin: 4px 8px 10px 2px; background: #fff; border: 2px solid {ui.INK}; border-radius: 16px; box-shadow: 5px 5px 0 {ui.PURPLE};
           padding: 18px 22px; display: flex; align-items: center; gap: 20px; flex-wrap: wrap; }}
  .left {{ flex: 1 1 380px; min-width: 0; }}
  .biglogo {{ height: 46px; width: auto; display: block; }}
  .logo-text {{ display: inline-grid; place-items: center; height: 46px; padding: 0 14px; border-radius: 12px; background: {ui.PURPLE}; color: #fff;
               border: 2px solid {ui.INK}; font-family: "Archivo Black", sans-serif; font-size: 22px; letter-spacing: .05em; }}
  h1 {{ font-family: "Archivo Black", sans-serif; font-weight: 400; font-size: 28px; line-height: 1.15; margin: 12px 0 14px; }}
  .steps {{ display: flex; gap: 10px; flex-wrap: wrap; }}
  .step {{ display: inline-flex; align-items: center; gap: 8px; padding: 6px 14px 6px 6px; border: 2px solid {ui.INK}; border-radius: 99px;
           background: #fff; color: {ui.INK}; text-decoration: none; font-weight: 700; font-size: 14px; box-shadow: 2px 2px 0 {ui.INK}; }}
  .step:hover {{ background: {ui.LAVENDER}; }}
  .step:active {{ transform: translate(2px, 2px); box-shadow: none; }}
  .no {{ display: inline-grid; place-items: center; width: 30px; height: 30px; border-radius: 50%; border: 2px solid {ui.INK};
         font-family: "Archivo Black", sans-serif; font-size: 12px; }}
  {robot.CSS}
</style></head><body>
<section class="hero">
  <div class="left">{ui.logo_html("biglogo")}
    <h1>Everything TAISP, in one place.</h1>
    <div class="steps">{pills}</div>
  </div>
  {robot.robot_block(110)}
</section>
<script>
  // Links in this frame: #feed scrolls the page to the feed; ?page=... navigates the whole app (the frame's sandbox
  // blocks target=_top, but a function created in the parent page may navigate it).
  document.querySelectorAll("[data-go]").forEach((a) => a.addEventListener("click", (e) => {{
    e.preventDefault();
    const go = a.dataset.go, doc = parent.document;
    if (go === "#feed") {{
      const feed = doc.querySelector(".feed"), main = doc.querySelector('[data-testid="stMain"]');
      if (feed && main) main.scrollTo({{ top: main.scrollTop + feed.getBoundingClientRect().top - 90, behavior: "smooth" }});
      return;
    }}
    try {{ parent.Function("u", "window.location.assign(u)")(new URL(go, doc.baseURI).href); }} catch (err) {{ window.open(go, "_blank"); }}
  }}));
  {robot.JS}
</script></body></html>"""


# ---------------------------------------------------------------- feed + right column

def _feed_html(opps):
    cards = []
    for o in opps:
        n = invites.open_count(o["slug"])
        tg = o.get("telegram_post_url") or ""
        tg_link = f'<a class="tg" href="{esc(tg)}" rel="noopener">Open in Telegram ↗</a>' if tg.startswith("https://") else ""
        day, mon = opportunities.closes_parts(o)
        cards.append(f"""
        <article class="opp">
          <div class="date" aria-label="Closes {esc(day)} {esc(mon)}"><span>CLOSES</span><b>{esc(day)}</b><span>{esc(mon)}</span></div>
          <div class="body">
            <div class="opp-top"><span class="kind">{esc(opportunities.kind(o))}</span>
              <span class="muted when">posted {esc(opportunities.ago(o.get("posted")))}</span>
              {'<span class="chip chip-sample">Sample</span>' if o.get("sample") else ""}</div>
            <h3>{esc(o.get("title"))}</h3>
            <p class="details">{esc(o.get("details"))}</p>
            <div class="opp-foot">
              <span class="invites">{icon("people")} {n} open invite{"s" if n != 1 else ""}</span>
              {tg_link}
              <a class="btn-amber" href="?page=teammates&hack={esc(o['slug'])}">Find teammates →</a>
            </div>
          </div>
        </article>""")
    empty = '<p class="muted" style="padding:16px 18px">No open opportunities right now.</p>'
    return f"""<div class="hb"><section class="hb-card band-rust feed" id="feed">
      <h2 class="sec">{icon("flag")} Opportunity feed</h2>
      {''.join(cards) or empty}
    </section></div>"""


def _side_html(a):
    def row(ic, n, text, href):
        off = " off" if not n else ""
        inner = f'{icon(ic)}<span class="t">{esc(text)}</span><span class="badge">{n}</span>'
        return f'<a class="arow{off}" href="{esc(href)}">{inner}</a>' if n else f'<div class="arow{off}">{inner}</div>'

    def door(cls, ic, title, text, href, extra=""):
        return f"""<a class="door {cls}" href="{href}">
          <div class="dh">{icon(ic)}<h3>{esc(title)}</h3>{extra}</div>
          <p>{esc(text)} <span class="go">{icon("arrow")}</span></p></a>"""

    return f"""<div class="hb side">
      <section class="hb-card band-teal act">
        <h2 class="sec">{icon("pulse")} Your activity</h2>
        {row("people", a["interest"], "Invites", "?page=invite-inbox")}
        {row("bubble", a["comments"], "Comments", "?page=mine")}
      </section>
      {door("d-peach", "people", "Open Invites", "Scholars looking for teammates, by hackathon and skill", "?page=teammates")}
      {door("d-purple", "code", "Hackathon Wins", "Finished builds with code walkthroughs and versions", "?page=hall")}
      {door("d-white", "box", "Open Projects", "Still being built. Follow along or ask to join", "?page=open",
            '<span class="chip chip-sample soon">Coming soon</span>')}
    </div>"""


CSS = f"""<style>
  .hb .sec {{ font-size: 20px; display: flex; align-items: center; gap: 8px; padding: 14px 18px 6px; }}
  .hb .feed .sec .ico {{ color: {ui.MAROON}; width: 20px; height: 20px; }}
  .hb .opp {{ border-top: 2px solid {ui.LAVENDER}; padding: 14px 18px; display: flex; gap: 14px; align-items: flex-start; }}
  .hb .opp:first-of-type {{ border-top: 0; }}
  .hb .date {{ flex: none; width: 62px; text-align: center; background: {ui.ORANGE}; color: {ui.INK}; border: 2px solid {ui.INK};
               border-radius: 12px; box-shadow: 2px 2px 0 {ui.INK}; padding: 6px 0; line-height: 1.05;
               font-family: "JetBrains Mono", monospace; font-size: 10px; font-weight: 600; }}
  .hb .date b {{ display: block; font-family: "Archivo Black", system-ui, sans-serif; font-weight: 400; font-size: 24px; margin: 2px 0; }}
  .hb .body {{ flex: 1; min-width: 0; }}
  .hb .opp-top {{ display: flex; gap: 10px; align-items: center; flex-wrap: wrap; font-size: 12px; }}
  .hb .kind {{ font-family: "JetBrains Mono", monospace; font-weight: 600; letter-spacing: .06em; color: {ui.MAROON}; text-transform: uppercase; }}
  .hb .opp h3 {{ font-size: 18px; margin: 6px 0 2px; }}
  .hb .details {{ margin: 0 0 10px; color: {ui.MUTED}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .hb .opp-foot {{ display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }}
  .hb .invites {{ color: {ui.PEACH_TEXT}; font-size: 13px; font-weight: 700; display: inline-flex; gap: 6px; align-items: center; }}
  .hb .invites .ico {{ width: 16px; height: 16px; }}
  .hb .tg {{ font-size: 13px; color: {ui.MAROON}; }}
  .hb .opp-foot .btn-amber {{ margin-left: auto; }}
  .hb.side {{ display: grid; gap: 16px; }}
  .hb .act {{ padding-bottom: 8px; }}
  .hb .act .sec .ico, .hb .act .arow .ico {{ color: {ui.PURPLE}; }}
  .hb .arow {{ display: flex; align-items: center; gap: 10px; padding: 9px 18px; font-size: 15px; font-weight: 600; }}
  .hb a.arow:hover {{ background: {ui.PAGE}; }}
  .hb .arow .t {{ flex: 1; }}
  .hb .arow .badge {{ min-width: 28px; text-align: center; border-radius: 99px; padding: 2px 8px; font-weight: 700; font-size: 12px;
                      background: {ui.PURPLE}; color: #fff; border: 2px solid {ui.INK}; }}
  .hb .arow.off {{ opacity: .45; }}
  .hb .arow.off .badge {{ background: {ui.LAVENDER}; color: {ui.MUTED}; }}
  /* keycap doors */
  .hb .door {{ display: block; padding: 14px 18px; border: 2px solid {ui.INK}; border-radius: 16px; box-shadow: 0 5px 0 {ui.INK};
               transition: transform .06s, box-shadow .06s; }}
  .hb .door:hover {{ filter: brightness(1.03); }}
  .hb .door:active {{ transform: translateY(4px); box-shadow: 0 1px 0 {ui.INK}; }}
  .hb .door .dh {{ display: flex; align-items: center; gap: 8px; }}
  .hb .door h3 {{ font-size: 18px; color: inherit; }}
  .hb .door p {{ margin: 6px 0 0; font-size: 14px; line-height: 1.45; }}
  .hb .door .go .ico {{ width: 14px; height: 14px; vertical-align: -2px; }}
  .hb .d-peach {{ background: {ui.PEACH}; color: {ui.INK}; }}
  .hb .d-purple {{ background: {ui.PURPLE}; color: #fff; }}
  .hb .d-purple h3 {{ color: #fff; }}
  .hb .d-white {{ background: #fff; color: {ui.INK}; }}
  .hb .d-peach p, .hb .d-white p {{ color: {ui.INK}; }}
  .hb .door .soon {{ margin-left: auto; }}
</style>"""


def show():
    ui.page_style()
    a = activity()
    st.iframe(_hero_html(), height="content")
    st.html(CSS)
    left, right = st.columns([2.2, 1], gap="medium")
    with left:
        st.html(_feed_html(opportunities.list_open()))
    with right:
        st.html(_side_html(a))
