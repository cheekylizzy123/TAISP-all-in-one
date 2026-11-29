"""Exhibit page: the HTML exhibit, the discussion form, and the owner's edit screen."""
import io
from urllib.parse import quote

import streamlit as st
from PIL import Image

import editor
from exhibits import ROOT, TAGS, add_comment, is_owner, list_exhibits, load_exhibit, render_exhibit_html, save_exhibit
from gallery import _room_sort_key

P = "ed"  # widget-key prefix for the edit screen


def _back():
    st.query_params.clear()
    st.session_state.pop("editing", None)


def _owner_key(ex):
    """The owner key from the URL (?key=...) or remembered in this browser session."""
    keys = st.session_state.setdefault("owner_keys", {})
    url_key = st.query_params.get("key")
    if url_key and is_owner(ex, url_key):
        keys[ex["slug"]] = url_key
    key = keys.get(ex["slug"])
    return key if is_owner(ex, key) else None


def _edit_link(slug, key):
    base = str(getattr(st.context, "url", "") or "").split("?")[0] or "http://localhost:8501/"
    return f"{base}?e={quote(slug)}&key={quote(key)}"


def show(slug):
    ex = load_exhibit(slug)
    owner_key = _owner_key(ex) if ex else None

    a, b = st.columns([4, 1], vertical_alignment="center")
    a.button("← Back to the Hall", on_click=_back, type="tertiary")
    if ex is None:
        st.error(f"No exhibit called '{slug}'.")
        return
    editing = owner_key and st.session_state.get("editing") == slug
    if owner_key and not editing:
        b.button("✏️ Edit this exhibit", on_click=_start_edit, args=(slug,), width="stretch")

    if st.session_state.get("just_published") == slug and owner_key:
        st.session_state.pop("just_published")
        st.success("Published! Bookmark your private edit link. It's the only way to edit this exhibit later, "
                   "so don't share it with anyone who shouldn't edit it.")
        st.code(_edit_link(slug, owner_key), language=None)

    if editing:
        edit_screen(ex)
        return

    # After posting, reopen the exhibit on the thread that was just posted to.
    init = st.session_state.pop("exhibit_init", None) if st.session_state.get("exhibit_init_slug") == slug else None
    # Our own template; exhibit content goes in as escaped JSON data, never as raw HTML.
    st.iframe(render_exhibit_html(ex, init), height="content")
    discussion_form(ex)


# ---------------------------------------------------------------- discussion

def discussion_form(ex):
    threads = [("General discussion", None, None)]
    for v in ex.get("versions", []):
        for h in v.get("hotspots", []):
            threads.append((f"{v.get('label') or v['id']}  ·  Pin {h['n']}: {h['label']}", v["id"], h["n"]))

    with st.container(border=True):
        st.subheader("Join the discussion")
        st.caption("Comments appear in Builder mode, under the pin they're about.")
        with st.form(f"comment-{ex['slug']}", clear_on_submit=True):
            c1, c2 = st.columns([2, 1])
            pick = c1.selectbox("Thread", range(len(threads)), index=None, format_func=lambda i: threads[i][0])
            who = c2.text_input("Your name", max_chars=60)
            tag = st.segmented_control("Tag", TAGS, default=None)
            text = st.text_area("Comment", max_chars=1000)
            if st.form_submit_button("Post comment", type="primary"):
                missing = [name for name, ok in [("a thread", pick is not None), ("your name", who.strip()),
                                                 ("a tag", tag), ("a comment", text.strip())] if not ok]
                if missing:
                    st.warning("Add " + ", ".join(missing) + ".")
                    return
                _, version_id, pin_n = threads[pick]
                add_comment(ex["slug"], version_id, pin_n, who.strip(), tag, text.strip())
                st.session_state.exhibit_init_slug = ex["slug"]
                st.session_state.exhibit_init = {
                    "mode": "builder", "version": version_id, "hotspot": pin_n,
                    "thread": "general" if pin_n is None else "hotspot",
                }
                st.toast("Comment posted", icon="✅")
                st.rerun()


# ---------------------------------------------------------------- owner edit

def _start_edit(slug):
    st.session_state.editing = slug
    st.session_state.pop("edit_es", None)
    editor.clear_widgets(P)


def _stop_edit():
    st.session_state.pop("editing", None)
    st.session_state.pop("edit_es", None)
    editor.clear_widgets(P)


def edit_screen(ex):
    st.title(f"Edit: {ex['title']}")
    versions = ex.get("versions", [])
    ids = [v["id"] for v in versions]
    labels = {v["id"]: v.get("label") or v["id"] for v in versions}
    es = st.session_state.get("edit_es")
    current = es["version_id"] if es else ids[-1]
    if len(ids) > 1:
        chosen = st.selectbox("Version to edit", ids, index=ids.index(current), format_func=labels.get)
        if chosen != current:
            es = None
            current = chosen
            editor.clear_widgets(P)
    if es is None or es.get("slug") != ex["slug"]:
        es = editor.state_from_exhibit(ex, current)
        es["slug"] = ex["slug"]
        st.session_state.edit_es = es

    new_shot = st.file_uploader("Replace the screenshot (optional)", type=["png", "jpg", "jpeg", "webp"], key=f"{P}_shot")
    if new_shot is not None:
        try:
            img = Image.open(io.BytesIO(new_shot.getvalue()))
            img.load()
            buf = io.BytesIO()
            img.convert("RGB").save(buf, "PNG", optimize=True)
            es["new_image"] = es["image"] = buf.getvalue()
        except Exception:
            st.error("That file couldn't be opened as an image.")

    rooms = sorted({e.get("room") for e in list_exhibits() if e.get("room")}, key=_room_sort_key)
    editor.render(es, P, rooms)

    st.divider()
    a, b, _ = st.columns([1, 1, 3])
    if a.button("Save changes", type="primary", width="stretch"):
        values, errors = editor.collect(es, P)
        if errors:
            for e in errors:
                st.error(e)
            return
        save_edits(ex["slug"], es, values)
        _stop_edit()
        st.toast("Saved", icon="✅")
        st.rerun()
    b.button("Cancel", on_click=_stop_edit, width="stretch")


def save_edits(slug, es, values):
    ex = load_exhibit(slug)  # reload so comments posted meanwhile aren't lost
    ex.update(title=values["title"], room=values["room"], award=values["award"], placard=values["placard"])
    v = next(v for v in ex["versions"] if v["id"] == es["version_id"])
    v.update(video=values["video"], lesson=values["lesson"], what_changed=values["what_changed"])
    # Keep comments that arrived while editing, matched to pins by their original number.
    latest = {h["n"]: h.get("comments", []) for h in v.get("hotspots", [])}
    original_n = {pin["pid"]: pin.get("n") for pin in es["pins"]}
    for pin, saved in zip(es["pins"], values["pins"]):
        if original_n.get(pin["pid"]) in latest:
            saved["comments"] = latest[original_n[pin["pid"]]]
    v["hotspots"] = values["pins"]
    if es.get("new_image"):
        rel = f"data/screenshots/{slug}-{v['id']}.png"
        (ROOT / rel).write_bytes(es["new_image"])
        v["screenshot"] = rel
    save_exhibit(ex)
