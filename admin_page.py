"""Admin only, not linked anywhere (?page=admin): "Add to feed", a form that writes data/opportunities/<slug>.json.

Turned on by ADMIN_KEY in .env; the admin types that key once per session. Without ADMIN_KEY the page is off.
"""
import hmac
import json
import os
import re
from datetime import datetime

import streamlit as st

import agent  # noqa: F401  (loads .env)
import opportunities


def _slug(title):
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:48] or "opportunity"
    slug, i = base, 2
    while (opportunities.OPP_DIR / f"{slug}.json").exists():
        slug, i = f"{base}-{i}", i + 1
    return slug


def show():
    st.title("Add to feed")
    secret = os.getenv("ADMIN_KEY", "")
    if not secret:
        st.info("The admin page is off. Set ADMIN_KEY in .env to turn it on.")
        return
    if not st.session_state.get("admin_ok"):
        with st.form("admin-key"):
            key = st.text_input("Admin key", type="password")
            if st.form_submit_button("Unlock", type="primary"):
                if hmac.compare_digest(key.encode(), secret.encode()):
                    st.session_state.admin_ok = True
                    st.rerun()
                st.error("That key is wrong.")
        return

    done = st.session_state.pop("admin_added", None)
    if done:
        st.success(f"Added “{done}” to the opportunity feed.")
    with st.form("add-opp", clear_on_submit=True):
        c1, c2 = st.columns(2)
        kind = c1.selectbox("Type", opportunities.KINDS, index=None)
        difficulty = c2.selectbox("Difficulty", opportunities.DIFFICULTIES, index=None)
        title = st.text_input("Title", max_chars=80)
        picked = st.pills("Tracks (optional)", opportunities.TRACKS, selection_mode="multi", default=None)
        details = st.text_input("One-line details", max_chars=160)
        c1, c2 = st.columns(2)
        closes = c1.date_input("Closes", value=None)
        url = c2.text_input("Link (optional)", max_chars=300)
        tg = st.text_input("Telegram post link (optional)", max_chars=300)
        if st.form_submit_button("Add to feed", type="primary"):
            missing = [n for n, v in [("the type", kind), ("the difficulty", difficulty), ("a title", title.strip()),
                                      ("details", details.strip()), ("the closing date", closes)] if not v]
            bad = [n for n, v in [("link", url), ("Telegram link", tg)] if v.strip() and not v.strip().startswith("https://")]
            if missing or bad:
                st.error(" ".join(filter(None, ["Add " + ", ".join(missing) + "." if missing else "",
                                                 ("The " + " and ".join(bad) + " should start with https://.") if bad else ""])))
                return
            o = {"slug": _slug(title), "kind": kind, "difficulty": difficulty, "title": title.strip(), "details": details.strip(),
                 "tracks": list(picked or []), "closes": closes.isoformat(), "posted": datetime.now().isoformat(timespec="minutes"), "url": url.strip(),
                 "source": "manual", "telegram_post_url": tg.strip()}
            opportunities.OPP_DIR.mkdir(parents=True, exist_ok=True)
            (opportunities.OPP_DIR / f"{o['slug']}.json").write_text(json.dumps(o, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            st.session_state.admin_added = o["title"]
            st.rerun()
