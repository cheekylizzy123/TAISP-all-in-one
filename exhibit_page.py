"""Exhibit page: the HTML exhibit, the discussion form, and the owner's edit screen."""
import io

import streamlit as st
from PIL import Image

import editor
import ownership
from exhibits import ROOT, TAGS, add_comment, add_note, add_owner_key, list_exhibits, pin_line_range, load_exhibit, render_exhibit_html, save_exhibit
from gallery import _room_sort_key

P = "ed"  # widget-key prefix for the edit screen


def _back():
    st.query_params.clear()
    st.session_state.pop("editing", None)


def show(slug):
    ex = load_exhibit(slug)
    owner_key = ownership.key_for(ex)

    a, b = st.columns([4, 1], vertical_alignment="center")
    a.button("← Back to the Hall", on_click=_back, type="tertiary")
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

    published = st.session_state.get("just_published")
    if isinstance(published, dict) and published.get("slug") == slug:
        st.session_state.pop("just_published")
        show_team_links(published["links"], "Published! 🎉 Send each builder their own edit link")

    if editing:
        edit_screen(ex)
        return

    if st.query_params.get("nv"):
        note_form(ex, owner_key)

    # After posting, reopen the exhibit on the thread that was just posted to.
    init = st.session_state.pop("exhibit_init", None) if st.session_state.get("exhibit_init_slug") == slug else None
    init = dict(init or {}, owner=bool(owner_key))  # owners see "Add a senior note" in Builder mode
    # Our own template; exhibit content goes in as escaped JSON data, never as raw HTML.
    st.iframe(render_exhibit_html(ex, init), height="content")
    discussion_form(ex)


def show_team_links(links, heading):
    """links: [(builder name, edit link)]. Each link lets that builder edit this exhibit."""
    with st.container(border=True):
        st.markdown(f"**{heading}**")
        st.caption("Each person pastes their link into **Your submissions** (or just opens it) to edit this exhibit. "
                   "Use the copy icon on each link. Anyone with a link can edit, so only send it to that builder. "
                   "You can make new links later from Edit → Team edit links.")
        for who, link in links:
            st.markdown(f"**{who}**")
            st.code(link, language=None)


# ---------------------------------------------------------------- senior notes (owners only)

def _close_note():
    for k in ("nv", "np"):
        st.query_params.pop(k, None)


def note_form(ex, owner_key):
    vid, n = st.query_params.get("nv"), st.query_params.get("np")
    version = next((v for v in ex.get("versions", []) if v["id"] == vid), None)
    pin = next((h for h in (version or {}).get("hotspots", []) if str(h["n"]) == str(n)), None)
    if not owner_key:
        st.warning("Only builders with an edit link for this exhibit can add senior notes.")
        return
    if pin is None:
        st.warning("That pin doesn't exist any more.")
        return
    first, last = pin_line_range(pin)
    with st.container(border=True):
        st.subheader(f"Add a senior note · {version.get('label') or vid} · Pin {pin['n']}: {pin['label']}", anchor=False)
        if pin.get("code"):
            st.caption(f"{pin.get('file', '')}, lines {first}–{last}. The note appears under the line you pick.")
            width = len(str(last))
            st.code("\n".join(f"{first + i:>{width}}  {line}" for i, line in enumerate(pin["code"].split("\n"))), language=None)
        else:
            st.caption("This pin has no code excerpt, so there's no line to attach a note to.")
            st.button("Back to the exhibit", on_click=_close_note)
            return
        with st.form("senior-note"):
            c1, c2, c3 = st.columns([1, 2, 2])
            line = c1.number_input("Line", min_value=first, max_value=last, value=None, step=1)
            who = c2.text_input("Your name", max_chars=60)
            title = c3.text_input("Fun title", max_chars=80)
            text = st.text_area("Note", max_chars=800)
            a, b, _ = st.columns([1, 1, 4])
            save = a.form_submit_button("Add note", type="primary", width="stretch")
            cancel = b.form_submit_button("Cancel", width="stretch")
        if cancel:
            _close_note()
            st.rerun()
        if save:
            missing = [name for name, ok in [("a line", line is not None), ("your name", who.strip()),
                                             ("a fun title", title.strip()), ("the note", text.strip())] if not ok]
            if missing:
                st.warning("Add " + ", ".join(missing) + ".")
                return
            if not ownership.key_for(load_exhibit(ex["slug"])):  # check again at save time
                st.error("Your edit link isn't valid any more.")
                return
            try:
                add_note(ex["slug"], vid, pin["n"], int(line), who.strip(), title.strip(), text.strip())
            except ValueError as e:
                st.error(str(e))
                return
            st.session_state.exhibit_init_slug = ex["slug"]
            st.session_state.exhibit_init = {"mode": "builder", "version": vid, "hotspot": pin["n"], "thread": "hotspot"}
            _close_note()
            st.toast("Senior note added", icon="✅")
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

    team_links(ex)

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


def _new_link(slug, who):
    ex = load_exhibit(slug)
    mine = ownership.who_am_i(ex)
    key = add_owner_key(ex, who)
    save_exhibit(ex)
    if mine and mine.lower() == who.lower():
        ownership.remember(slug, key)  # replaced my own link: keep this browser signed in
    st.session_state.setdefault("new_links", {})[(slug, who)] = ownership.edit_link(slug, key)


def team_links(ex):
    st.subheader("Team edit links")
    st.caption("Make a new edit link for a builder, e.g. if they lost theirs. Their old link stops working.")
    me = ownership.who_am_i(ex)
    names = [b["name"] for b in ex.get("builders", []) if b.get("name")]
    if not names:
        st.caption("Add builders above and save first.")
    made = st.session_state.get("new_links", {})
    for who in names:
        c1, c2 = st.columns([3, 1], vertical_alignment="center")
        c1.markdown(f"**{who}**" + ("  (you)" if me and me.lower() == who.lower() else ""))
        c2.button("New edit link", key=f"newlink-{who}", on_click=_new_link, args=(ex["slug"], who), width="stretch")
        if (ex["slug"], who) in made:
            st.code(made[(ex["slug"], who)], language=None)


def save_edits(slug, es, values):
    ex = load_exhibit(slug)  # reload so comments posted meanwhile aren't lost
    ex.update(title=values["title"], room=values["room"], award=values["award"], placard=values["placard"],
              builders=values["builders"])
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
