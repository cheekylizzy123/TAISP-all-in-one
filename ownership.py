"""Which exhibits does this browser own?

Owner keys ({slug: key}) live in st.session_state for the current visit, and in a
browser cookie ("hall_keys", 1 year) so "Your submissions" still works next time.
Python can read cookies (st.context.cookies) but not set them, so sync() writes the
cookie from a 1px iframe through the parent page. Only keys that verify against an
exhibit's stored hash are ever used.
"""
import json
from urllib.parse import unquote

import streamlit as st

from exhibits import is_owner, key_owner, list_exhibits, load_exhibit

COOKIE = "hall_keys"


def _from_cookie():
    raw = st.context.cookies.get(COOKIE) if hasattr(st, "context") else None
    try:
        data = json.loads(unquote(raw)) if raw else {}
        return {str(k): str(v) for k, v in data.items()} if isinstance(data, dict) else {}
    except (ValueError, TypeError):
        return {}


def keys():
    """{slug: key} for this browser (cookie merged into the session once per visit)."""
    if "owner_keys" not in st.session_state or not st.session_state.get("_owner_cookie_loaded"):
        merged = _from_cookie()
        merged.update(st.session_state.get("owner_keys", {}))
        st.session_state.owner_keys = merged
        st.session_state._owner_cookie_loaded = True
    return st.session_state.owner_keys


def who_am_i(ex):
    """Which builder this browser's key belongs to (None if not an owner)."""
    return key_owner(ex, keys().get(ex["slug"])) if ex else None


def remember(slug, key):
    keys()[slug] = key


def forget(slug):
    keys().pop(slug, None)


def key_for(ex):
    """The verified owner key for this exhibit, also accepting ?key=... from an edit link."""
    if not ex:
        return None
    url_key = st.query_params.get("key")
    if url_key and is_owner(ex, url_key):
        remember(ex["slug"], url_key)
    key = keys().get(ex["slug"])
    return key if is_owner(ex, key) else None


# ---- invites: poster keys live in the same cookie as "inv:<id>"; "sent:<id>" remembers "I'm interested" sends

def poster_keys():
    """{invite_id: key} for the invites this browser posted."""
    return {k[4:]: v for k, v in keys().items() if k.startswith("inv:")}


def remember_invite(inv_id, key):
    keys()[f"inv:{inv_id}"] = key


def forget_invite(inv_id):
    keys().pop(f"inv:{inv_id}", None)


def mark_sent(inv_id):
    keys()[f"sent:{inv_id}"] = "1"


def has_sent(inv_id):
    return keys().get(f"sent:{inv_id}") == "1"


def unmark_sent(inv_ids):
    """Forget "I'm interested" sends from this browser (the demo revert), so the button shows again."""
    for inv_id in inv_ids:
        keys().pop(f"sent:{inv_id}", None)


def my_exhibits():
    k = keys()
    return [ex for ex in list_exhibits() if is_owner(ex, k.get(ex["slug"]))]


def sync():
    """Write the cookie if this session knows keys the cookie doesn't. Call once per page."""
    current = keys()
    if current == _from_cookie() or st.session_state.get("_owner_cookie_written") == current:
        return
    value = json.dumps(current, separators=(",", ":"))
    js_value = json.dumps(value).replace("</", "<\\/")
    st.iframe(f"""<script>
      try {{
        parent.Function("c", "document.cookie = c")(
          "{COOKIE}=" + encodeURIComponent({js_value}) + "; path=/; max-age=31536000; SameSite=Lax");
      }} catch (e) {{}}
    </script>""", height=1)
    st.session_state._owner_cookie_written = dict(current)
