"""Exhibit page: the HTML exhibit, the discussion form, and the owner's edit screen."""
import io

import streamlit as st
from PIL import Image

import admin
import ai_chat
import code_files
import datalock
import editor
import ownership
import trash
import ui
from exhibits import ROOT, TAGS, add_comment, add_reply, find_comment, list_exhibits, load_exhibit, render_exhibit_html, save_exhibit
from gallery import _room_sort_key

P = "ed"  # widget-key prefix for the edit screen


def _back():
    st.query_params.clear()
    st.query_params["page"] = "hall"
    st.session_state.pop("editing", None)


def _came_from(ex):
    """The exhibit we arrived from (&from=<slug>), else this one's parent (built_on). None if neither."""
    if not ex:
        return None
    src = st.query_params.get("from")
    if src and src != ex["slug"]:
        prev = load_exhibit(src)
        if prev:
            return {"slug": prev["slug"], "title": prev["title"]}
    parent = ex.get("built_on") or {}
    return parent if parent.get("slug") and load_exhibit(parent["slug"]) else None


def _open_exhibit(slug):
    st.query_params.clear()
    st.query_params["e"] = slug


def show(slug):
    ex = load_exhibit(slug)
    owner_key = ownership.key_for(ex)

    a, b = st.columns([4, 1], vertical_alignment="center")
    with a:
        c1, c2 = st.columns([1, 3])
        c1.button("← Back to the Hall", on_click=_back, type="tertiary")
        back = _came_from(ex)
        if back:
            c2.button(f"← Back to {back['title']}", on_click=_open_exhibit, args=(back["slug"],), type="tertiary")
    if ex is None:
        st.error(f"No exhibit called '{slug}'.")
        return
    if st.query_params.get("edit") == "1":  # e.g. the owner-only "Add a demo video" hint
        st.query_params.pop("edit", None)
        if owner_key:
            _start_edit(slug)
    editing = owner_key and st.session_state.get("editing") == slug
    if owner_key and not editing:
        b.button("✏️ Edit this exhibit", on_click=_start_edit, args=(slug,), width="stretch")
    if not editing:
        admin.delete_control(f"exp-{slug}", f"“{ex['title']}”", lambda: trash.trash_exhibit(slug), container=b, after=_back)

    note = st.empty()  # always drawn, so the exhibit frame below keeps its place (and isn't reloaded) on reruns
    if st.session_state.get("just_published") == slug:
        st.session_state.pop("just_published")
        note.success("Published! 🎉 Your exhibit is live in the Hall. You can edit it any time from this browser.")

    if editing:
        edit_screen(ex)
        return

    if st.query_params.get("adel"):
        _admin_delete_comment(ex)
    if st.query_params.get("ask"):
        ask_form(ex)
    if st.query_params.get("reply"):
        reply_form(ex)

    # After posting, reopen the exhibit on the thread that was just posted to. The opening view is remembered for
    # this visit, so reruns (e.g. the AI chat) render identical HTML and the frame isn't reloaded.
    fresh = st.session_state.pop("exhibit_init", None) if st.session_state.get("exhibit_init_slug") == slug else None
    visit = (slug, st.session_state.get("_route_n"))
    kept = st.session_state.get("exhibit_view")
    if fresh is not None or not kept or kept[0] != visit:
        st.session_state.exhibit_view = (visit, fresh or {})
    init = dict(st.session_state.exhibit_view[1], owner=bool(owner_key), admin=admin.is_on())  # owner hints; admin deletes
    ai_chat.bridge()
    # Our own template; exhibit content goes in as escaped JSON data, never as raw HTML.
    st.iframe(render_exhibit_html(ex, init, code_files.for_exhibit(ex)), height="content")
    discussion_form(ex)


# ---------------------------------------------------------------- admin: delete a comment or reply

def _admin_delete_comment(ex):
    """?adel=<version id | general>&dp=<pin n>&dc=<comment id>[&dr=<reply id>] from the exhibit (admin mode only)."""
    where, pin, cid, rid = (st.query_params.get(k) for k in ("adel", "dp", "dc", "dr"))
    for k in ("adel", "dp", "dc", "dr"):
        st.query_params.pop(k, None)
    if not admin.is_on():
        st.warning("Admin mode is off, so nothing was deleted.")
        return
    general = where == "general"
    pin_n = None if general else (int(pin) if str(pin).isdigit() else -1)
    try:
        trash.trash_comment(ex["slug"], None if general else where, pin_n, cid, rid or None)
    except trash.TrashError as e:
        st.error(str(e))
        return
    st.session_state.admin_flash = "Deleted. It's in the Trash."
    st.session_state.exhibit_init_slug = ex["slug"]
    st.session_state.exhibit_init = {"mode": "builder", "version": None if general else where, "hotspot": pin_n,
                                      "thread": "general" if general else "hotspot"}
    st.rerun()


# ---------------------------------------------------------------- "Ask in the discussion" (unanswered WHYs)

def _close_ask():
    for k in ("ask", "ap", "aw"):
        st.query_params.pop(k, None)


def ask_form(ex):
    """Opened from an unanswered WHY: post its question to that pin's thread (prefilled on purpose)."""
    vid, n, wi = st.query_params.get("ask"), st.query_params.get("ap"), st.query_params.get("aw")
    version = next((v for v in ex.get("versions", []) if v["id"] == vid), None)
    pin = next((h for h in (version or {}).get("hotspots", []) if str(h["n"]) == str(n)), None)
    whys = (pin or {}).get("whys", [])
    why = whys[int(wi)] if pin and str(wi).isdigit() and int(wi) < len(whys) else None
    if why is None:
        st.warning("That question doesn't exist any more.")
        st.button("Back to the exhibit", on_click=_close_ask)
        return
    with st.container(border=True):
        st.subheader(f"Ask the builders · Pin {pin['n']}: {pin['label']}", anchor=False)
        st.caption(f"{version.get('label') or vid} · {pin.get('file', '')} line {why['line']}. "
                   "Your question goes into this pin's discussion thread.")
        with st.form("ask-why"):
            who = st.text_input("Your name", max_chars=60)
            text = st.text_area("Question", value=why["question"], max_chars=1000)
            a, b, _ = st.columns([1, 1, 4])
            post = a.form_submit_button("Post question", type="primary", width="stretch")
            cancel = b.form_submit_button("Cancel", width="stretch")
        if cancel:
            _close_ask()
            st.rerun()
        if post:
            if not who.strip() or not text.strip():
                st.warning("Add your name and the question.")
                return
            add_comment(ex["slug"], vid, pin["n"], who.strip(), "Question", text.strip())
            st.session_state.exhibit_init_slug = ex["slug"]
            st.session_state.exhibit_init = {"mode": "builder", "version": vid, "hotspot": pin["n"], "thread": "hotspot"}
            _close_ask()
            st.toast("Question posted", icon="✅")
            st.rerun()


# ---------------------------------------------------------------- replies

def _close_reply():
    for k in ("reply", "rp", "rc"):
        st.query_params.pop(k, None)


def reply_form(ex):
    """?reply=<version id | general>&rp=<pin n>&rc=<comment id>: name + text, attached to that comment."""
    where, pin_n, cid = st.query_params.get("reply"), st.query_params.get("rp"), st.query_params.get("rc")
    general = where == "general"
    pin_n = None if general else (int(pin_n) if str(pin_n).isdigit() else -1)
    comment = find_comment(ex, None if general else where, pin_n, cid)
    if comment is None:
        st.warning("That comment doesn't exist any more.")
        st.button("Back to the exhibit", on_click=_close_reply)
        return
    with st.container(border=True):
        st.subheader("Reply", anchor=False)
        st.caption(f"To {comment['who']} ({comment.get('tag', '')}):")
        st.markdown("> " + comment["text"].replace("\n", "\n> "))
        with st.form("reply"):
            who = st.text_input("Your name", max_chars=60)
            text = st.text_area("Reply", max_chars=1000)
            a, b, _ = st.columns([1, 1, 4])
            post = a.form_submit_button("Post reply", type="primary", width="stretch")
            cancel = b.form_submit_button("Cancel", width="stretch")
        if cancel:
            _close_reply()
            st.rerun()
        if post:
            if not who.strip() or not text.strip():
                st.warning("Add your name and a reply.")
                return
            add_reply(ex["slug"], None if general else where, pin_n, cid, who.strip(), text.strip())
            st.session_state.exhibit_init_slug = ex["slug"]
            st.session_state.exhibit_init = {"mode": "builder", "version": None if general else where, "hotspot": pin_n,
                                             "thread": "general" if general else "hotspot"}
            _close_reply()
            st.toast("Reply posted", icon="✅")
            st.rerun()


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
    ui.built_on_line(ex.get("built_on"))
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

    hw = (ex.get("type") or "app") == "hardware"
    be = (ex.get("type") or "app") == "backend"
    new_shot = None if be else st.file_uploader("Replace the photo (optional)" if hw else "Replace the screenshot (optional)", type=["png", "jpg", "jpeg", "webp"], key=f"{P}_shot")
    if new_shot is not None:
        try:
            img = Image.open(io.BytesIO(new_shot.getvalue()))
            img.load()
            buf = io.BytesIO()
            img.convert("RGB").save(buf, "PNG", optimize=True)
            es["new_image"] = es["image"] = buf.getvalue()
        except Exception:
            st.error("That file couldn't be opened as an image.")

    if hw:
        new_wiring = st.file_uploader("Replace or add the wiring diagram (optional)", type=["png", "jpg", "jpeg", "webp"], key=f"{P}_wiring")
        if new_wiring is not None:
            try:
                img = Image.open(io.BytesIO(new_wiring.getvalue()))
                img.load()
                buf = io.BytesIO()
                img.convert("RGB").save(buf, "PNG", optimize=True)
                es["new_wiring"] = buf.getvalue()
            except Exception:
                st.error("The wiring diagram couldn't be opened as an image.")

    rooms = sorted({e.get("room") for e in list_exhibits() if e.get("room")}, key=_room_sort_key)
    editor.render(es, P, rooms)

    st.divider()
    a, b, _ = st.columns([1, 1, 3])
    if a.button("Save changes", type="primary", width="stretch"):
        me = ownership.who_am_i(load_exhibit(ex["slug"]))
        values, errors = editor.collect(es, P, answerer=me if me and me != "owner" else None)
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
    with datalock.LOCK:  # comments may be posted while the owner saves
        ex = load_exhibit(slug)  # reload so comments posted meanwhile aren't lost
        ex.update(title=values["title"], room=values["room"], award=values["award"], placard=values["placard"],
                  builders=values["builders"], year=values["year"], tracks=values["tracks"])
        v = next(v for v in ex["versions"] if v["id"] == es["version_id"])
        v.update(video=values["video"], lesson=values["lesson"], what_changed=values["what_changed"],
                 key_results=values["key_results"], key_results_source=values["key_results_source"])
        if "diagram" in values:
            v.update(diagram=values["diagram"], example=values["example"])
        # Keep comments that arrived while editing, matched to pins by their original number.
        latest = {h["n"]: h.get("comments", []) for h in v.get("hotspots", [])}
        original_n = {pin["pid"]: pin.get("n") for pin in es["pins"]}
        for pin, saved in zip(es["pins"], values["pins"]):
            if original_n.get(pin["pid"]) in latest:
                saved["comments"] = latest[original_n[pin["pid"]]]
        v["hotspots"] = values["pins"]
        if es.get("new_wiring"):
            rel = f"data/screenshots/{slug}-{v['id']}-wiring.png"
            (ROOT / rel).write_bytes(es["new_wiring"])
            v["wiring"] = rel
        if es.get("new_image"):
            rel = f"data/screenshots/{slug}-{v['id']}.png"
            (ROOT / rel).write_bytes(es["new_image"])
            v["screenshot"] = rel
        save_exhibit(ex)
