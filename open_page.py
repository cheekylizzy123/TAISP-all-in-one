"""Open Projects (?page=open): placeholder until HOME_SPEC step 4 is built."""
import streamlit as st

import invites
import ownership
import ui


def show():
    ui.page_style()
    ui.top_bar(back=("Home", "./"), bell_count=invites.unseen_count(ownership.poster_keys()))
    st.html(f"""<div class="hb" style="margin-top:18px"><div class="hb-card band-teal" style="padding:28px">
      <span class="muted" style="font-family:'JetBrains Mono',monospace;font-size:12px;letter-spacing:.08em">OPEN PROJECTS</span>
      <h2 style="margin-top:6px">Coming soon</h2>
      <p class="muted" style="margin:8px 0 0;line-height:1.55">Projects that are still being built, so you can follow along or ask to join.
      Until then, see finished builds in <a href="?page=hall" style="color:{ui.TEAL};text-decoration:underline">Hackathon Submissions</a>.</p>
    </div></div>""")
