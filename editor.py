"""Exhibit editor shared by the submit review screen and the owner's edit screen.

Works on an "edit state" dict (es) kept in st.session_state:
  {title, room, award, problem, how, stack, unfinished, lesson, what_changed, video,
   image (bytes), pins: [ {pid, label, x, y, file, ...} ], sel (pid), round}
Pins carry a stable `pid` so deleting/adding one never shifts another pin's widgets.
Every widget key starts with a prefix so several editors can't collide.
"""
import re
import secrets

import streamlit as st

from exhibits import ROOT, TRACKS, norm_tracks
from pin_editor import pin_editor

NEW_ROOM = "New room..."


def new_pid():
    return secrets.token_hex(4)


def _pin(h):
    pin = dict(h)
    pin["pid"] = new_pid()
    pin.pop("notes", None)
    pin.pop("ai_comments", None)
    pin.pop("ai_explanation", None)
    pin["whys"] = [dict(w, wid=new_pid()) for w in h.get("whys") or []]
    return pin


def _remove_why(pin, wid):
    pin["whys"] = [w for w in pin.get("whys", []) if w.get("wid") != wid]


def _use_suggestion(key, text):
    st.session_state[key] = text


def _parts_text(parts):
    return "\n".join(f"{pt.get('part', '')} | {pt.get('model') or ''} | {pt.get('qty') or 1}" for pt in parts or [])


def parse_parts(text):
    """'part | model | qty' per line -> [{part, model, qty}] (model and qty optional)."""
    parts = []
    for line in (text or "").splitlines():
        cells = [c.strip() for c in line.split("|")]
        if not cells or not cells[0]:
            continue
        qty = cells[2] if len(cells) > 2 else ""
        parts.append({"part": cells[0], "model": cells[1] if len(cells) > 1 else "",
                      "qty": int(qty) if qty.isdigit() else (qty or 1)})
    return parts


_ID = re.compile(r"[^a-z0-9_-]+")


def _norm_id(x):
    return _ID.sub("_", str(x).strip().lower()).strip("_")


def _nodes_text(diagram):
    return "\n".join(f"{n['id']} | {n.get('label', '')}" for n in (diagram or {}).get("nodes", []))


def _edges_text(diagram):
    return "\n".join(f"{a} -> {b}" for a, b in (diagram or {}).get("edges", []))


def parse_diagram(nodes_text, edges_text):
    """'id | label' and 'from -> to' lines -> ({"nodes", "edges"}, errors)."""
    nodes, errors, seen = [], [], set()
    for line in (nodes_text or "").splitlines():
        if not line.strip():
            continue
        nid, _, label = line.partition("|")
        nid = _norm_id(nid)
        if not nid:
            continue
        if nid in seen:
            errors.append(f"Diagram box id '{nid}' is used twice.")
            continue
        seen.add(nid)
        nodes.append({"id": nid, "label": label.strip() or nid})
    edges = []
    for line in (edges_text or "").splitlines():
        if not line.strip():
            continue
        a, sep, b = line.partition("->")
        a, b = _norm_id(a), _norm_id(b)
        if not sep or a not in seen or b not in seen:
            errors.append(f"Arrow '{line.strip()}' must be 'from -> to' between existing box ids.")
        elif a != b and [a, b] not in edges:
            edges.append([a, b])
    if len(nodes) < 2:
        errors.append("The diagram needs at least 2 boxes.")
    return {"nodes": nodes, "edges": edges}, errors


def _dot(diagram):
    q = lambda t: '"' + str(t).replace('"', "'") + '"'
    lines = ["digraph { rankdir=LR; node [shape=box, style=\"rounded,filled\", fillcolor=\"#f1edf9\", color=\"#1d1535\", fontname=Helvetica];"]
    lines += [f"{q(n['id'])} [label={q(n['label'])}];" for n in diagram["nodes"]]
    lines += [f"{q(a)} -> {q(b)} [color=\"#3a2d8f\"];" for a, b in diagram["edges"]]
    return "\n".join(lines + ["}"])


def state_from_draft(draft, image, video, kind="app", wiring=None):
    pins = [_pin(h) for h in draft.get("hotspots", [])]
    return {"title": draft.get("title", ""), "room": None, "award": "", "problem": draft.get("problem", ""),
            "how": draft.get("how", ""), "stack": draft.get("stack", []), "unfinished": draft.get("unfinished", []),
            "lesson": "", "what_changed": "", "video": video, "image": image, "pins": pins,
            "key_results": draft.get("key_results") or "", "key_results_source": draft.get("key_results_source") or "",
            "type": kind, "wiring": wiring, "parts": _parts_text(draft.get("parts")),
            "year": None, "tracks": norm_tracks(draft.get("tracks", [])),
            "nodes": _nodes_text(draft.get("diagram")), "edges": _edges_text(draft.get("diagram")),
            "ex_in": (draft.get("example") or {}).get("input", ""), "ex_out": (draft.get("example") or {}).get("output", ""),
            "sel": pins[0]["pid"] if pins else None, "round": 0, "builders": [_builder()]}


def _builder(b=None):
    b = b or {}
    return {"bid": new_pid(), "name": b.get("name", ""), "contact": b.get("contact", ""), "show": bool(b.get("show"))}


def state_from_exhibit(ex, version_id):
    v = next(v for v in ex["versions"] if v["id"] == version_id)
    shot = ROOT / (v.get("screenshot") or "")
    pins = [_pin(h) for h in v.get("hotspots", [])]
    p = ex.get("placard", {})
    return {"title": ex.get("title", ""), "room": ex.get("room"), "award": ex.get("award", ""),
            "problem": p.get("problem", ""), "how": p.get("how", ""), "stack": p.get("stack", []),
            "unfinished": p.get("unfinished", []), "lesson": v.get("lesson", ""), "what_changed": v.get("what_changed", ""),
            "video": v.get("video", ""), "image": shot.read_bytes() if v.get("screenshot") and shot.is_file() else None,
            "pins": pins, "sel": pins[0]["pid"] if pins else None, "round": 0, "version_id": version_id,
            "key_results": v.get("key_results") or "", "key_results_source": v.get("key_results_source") or "",
            "type": ex.get("type") or "app", "parts": _parts_text(p.get("parts")),
            "year": ex.get("year"), "tracks": norm_tracks(ex.get("tracks", [])),
            "nodes": _nodes_text(v.get("diagram")), "edges": _edges_text(v.get("diagram")),
            "ex_in": (v.get("example") or {}).get("input", ""), "ex_out": (v.get("example") or {}).get("output", ""),
            "builders": [_builder(b) for b in ex.get("builders", [])] or [_builder()]}


# ---------------------------------------------------------------- pins on the screenshot

def _add_pin(es):
    pin = {"pid": new_pid(), "label": "", "x": 50, "y": 50, "user_text": "", "file": "", "code": "",
           "start_line": 1, "highlight": [], "whys": [], "comments": []}
    es["pins"].append(pin)
    es["sel"] = pin["pid"]
    es["round"] += 1


def _delete_pin(es, pid):
    es["pins"] = [p for p in es["pins"] if p["pid"] != pid]
    es["sel"] = es["pins"][0]["pid"] if es["pins"] else None
    es["round"] += 1


def _delete_builder(es, bid):
    es["builders"] = [b for b in es["builders"] if b["bid"] != bid]


def _pin_label(p, pin):
    return st.session_state.get(f"{p}_label_{pin['pid']}", pin["label"]) or "(no label yet)"


# ---------------------------------------------------------------- the editor

STICKY_CSS = """<style>
  /* Pin editor: image column stays in view while the right column scrolls. */
  [data-testid="stHorizontalBlock"]:has(.pin-left-marker) { align-items: flex-start; }
  [data-testid="stColumn"]:has(.pin-left-marker) { position: sticky; top: 16px; z-index: 2; }
</style>"""


def _why_open(w, p):
    return not (st.session_state.get(f"{p}_why_{w['wid']}", w.get("draft", w.get("answer"))) or "").strip()


def _pin_list_label(i, pin, p):
    whys = pin.get("whys", [])
    mark = ("  · WHY ?" if any(_why_open(w, p) for w in whys) else "  · WHY ✓") if whys else ""
    return f"{i}. {pin.get('label') or '(no label yet)'}{mark}"


def _sync_selected(es, p, pin):
    """Copy the selected pin's widget values into the editor state, so they survive when another pin is shown
    (Streamlit forgets the values of widgets it doesn't draw)."""
    ss = st.session_state
    k = lambda field: f"{p}_{field}_{pin['pid']}"
    for field, attr in (("label", "label"), ("file", "file"), ("user", "user_text"), ("code", "code"), ("node", "node")):
        if k(field) in ss:
            pin[attr] = ss[k(field)] if ss[k(field)] is not None else ""
    if k("start") in ss:
        pin["start_line"] = int(ss[k("start")] or 1)
    if k("hl") in ss:
        pin["highlight"] = [int(x) for x in re.findall(r"\d+", ss[k("hl")] or "")]
    if es.get("type") == "hardware" and k("pname") in ss:
        pin["part"] = {"name": ss.get(k("pname"), ""), "model": ss.get(k("pmodel"), ""),
                       "role": ss.get(k("prole"), ""), "datasheet": ss.get(k("pds"), "")}


def _sync_whys(es, p):
    """WHY answers are drawn for every pin (in the Explain your decisions panel); keep their drafts in the state."""
    ss = st.session_state
    for pin in es["pins"]:
        for w in pin.get("whys", []):
            key = f"{p}_why_{w['wid']}"
            if key in ss:
                w["draft"] = ss[key]


def open_whys(es, p):
    """(pin number, why) for every WHY that still has no answer, in pin order."""
    return [(i, w) for i, pin in enumerate(es["pins"], 1) for w in pin.get("whys", []) if _why_open(w, p)]


def flag_first_open_why(es, p):
    """Publish was clicked with WHYs missing: outline the first one in red and scroll to it."""
    first = open_whys(es, p)
    if first:
        st.session_state[f"{p}_why_flag"] = first[0][1]["wid"]
        st.session_state[f"{p}_why_flag_n"] = st.session_state.get(f"{p}_why_flag_n", 0) + 1


def _pin_fields(es, p, pin, i, hw, be, node_ids, node_label):
    k = lambda field: f"{p}_{field}_{pin['pid']}"
    st.markdown(f"**Pin {i}**")
    st.text_input("Label (what users see on screen)", pin.get("label", ""), key=k("label"))
    st.text_area("What it does (for users)", pin.get("user_text", ""), key=k("user"), height=70)
    if be:
        st.selectbox("Diagram box (id)", node_ids, index=node_ids.index(pin["node"]) if pin.get("node") in node_ids else None, key=k("node"))
        chosen = st.session_state.get(k("node"), pin.get("node"))
        if chosen in node_label:
            st.caption(f"Box: {node_label[chosen]}")
    if hw:
        pt = pin.get("part") or {}
        c1, c2 = st.columns(2)
        c1.text_input("Part name", pt.get("name", ""), key=k("pname"))
        c2.text_input("Model", pt.get("model", ""), key=k("pmodel"))
        st.text_input("Role (what this part does)", pt.get("role", ""), key=k("prole"))
        st.text_input("Datasheet link (optional)", pt.get("datasheet", ""), key=k("pds"))
    st.text_input("File" + (" (optional for hardware)" if hw else ""), pin.get("file", ""), key=k("file"))
    c1, c2 = st.columns([1, 2])
    c1.number_input("First line", min_value=1, value=int(pin.get("start_line") or 1), key=k("start"))
    c2.text_input("Highlighted lines (comma-separated)", ", ".join(map(str, pin.get("highlight", []))), key=k("hl"))
    with st.expander("Code excerpt", expanded=False):
        st.text_area("Code excerpt", pin.get("code", ""), key=k("code"), height=200, label_visibility="collapsed")
    if pin.get("whys"):
        n = len(pin["whys"])
        st.caption(f"This pin has {n} WHY question{'s' if n > 1 else ''}: answer {'them' if n > 1 else 'it'} in **Explain your decisions** below.")


def _why_panel(es, p):
    """All WHY questions in one place. Orange "Action needed" panel while any is unanswered."""
    items = [(i, pin, w) for i, pin in enumerate(es["pins"], 1) for w in pin.get("whys", [])]
    if not items:
        return
    done = sum(1 for _, _, w in items if not _why_open(w, p))
    flag = st.session_state.get(f"{p}_why_flag")
    box = lambda key: f'.stApp [data-testid="stVerticalBlock"].st-key-{key}'  # beats the global sticker-card rule
    css = [f"""{box(p + "_whypanel")} {{ background: #f7d9b8 !important; border: 2px solid #1d1535 !important;
              border-left: 6px solid #e8743b !important; border-radius: 14px !important; padding: 16px 18px !important;
              box-shadow: 3px 3px 0 #1d1535 !important; }}
            .stApp [data-testid="stVerticalBlock"][class*="st-key-{p}_whybox_"] {{ background: #fff !important; border-radius: 12px !important;
              padding: 12px 14px !important; border: 2px solid #e4def2 !important; box-shadow: none !important; }}"""]
    if done == len(items):  # all answered: calm white panel with a purple edge
        css.append(f"{box(p + '_whypanel')} {{ background: #fff !important; border-left-color: #3a2d8f !important; }}")
    for _, _, w in items:
        if not _why_open(w, p):
            continue
        flagged = w["wid"] == flag
        css.append(f"{box(p + '_whybox_' + w['wid'])} {{ border: 3px solid {'#c0262d' if flagged else '#e8743b'} !important;"
                   f" box-shadow: {'0 0 0 4px #f4c7c3' if flagged else 'none'} !important; }}")
    st.html("<style>" + "\n".join(css) + "</style>")
    with st.container(key=f"{p}_whypanel"):
        if done < len(items):
            st.markdown('<span style="font-family:JetBrains Mono,monospace;font-size:12px;font-weight:700;letter-spacing:.06em;'
                        'background:#e8743b;color:#1d1535;border:2px solid #1d1535;border-radius:99px;padding:2px 10px">ACTION NEEDED</span>',
                        unsafe_allow_html=True)
        st.markdown(f"### Explain your decisions  \n**{done} of {len(items)} answered.** "
                    "Answer each WHY in a sentence or two, or remove it if it isn't a real decision.")
        for i, pin, w in items:
            key = f"{p}_why_{w['wid']}"
            is_open = _why_open(w, p)
            with st.container(key=f"{p}_whybox_{w['wid']}"):
                mark = "" if is_open else "✓ "
                st.markdown(f"**{mark}WHY · {w['question']}**  \n"
                            f"<span style='color:#575070;font-size:13px'>Pin {i} · {pin.get('label') or '(no label)'} · "
                            f"{pin.get('file') or ''} line {w['line']}</span>", unsafe_allow_html=True)
                lines = (pin.get("code") or "").split("\n")
                idx = int(w["line"]) - int(pin.get("start_line") or 1)
                if 0 <= idx < len(lines) and lines[idx]:
                    st.code(f"{w['line']}  {lines[idx]}", language=None)
                if is_open and w["wid"] == flag:
                    st.markdown("<span style='color:#c0262d;font-weight:700'>Answer this to publish.</span>", unsafe_allow_html=True)
                st.text_area(f"Your answer to: {w['question']}", w.get("draft", w.get("answer")) or "", key=key, height=80,
                             label_visibility="collapsed")
                sug = w.get("suggestion")
                if sug and sug.get("text"):
                    st.caption(f"From commit {sug.get('commit', '')}: “{sug['text']}”")
                c1, c2 = st.columns([1, 1])
                if sug and sug.get("text"):
                    c1.button("Use this", key=f"{p}_use_{w['wid']}", on_click=_use_suggestion, args=(key, sug["text"]))
                c2.button("Not a real decision: remove", key=f"{p}_rmwhy_{w['wid']}", type="tertiary",
                          on_click=_remove_why, args=(pin, w["wid"]))
    n = st.session_state.get(f"{p}_why_flag_n")
    if flag and n and st.session_state.get(f"{p}_why_flag_done") != n:
        st.session_state[f"{p}_why_flag_done"] = n  # scroll once per click
        st.iframe(f"<!-- {n} --><script>(function go(t) {{ try {{"
                  f" const el = parent.document.querySelector('.st-key-{p}_whybox_{flag}'), main = parent.document.querySelector('[data-testid=\"stMain\"]');"
                  " if (!el || !main) { if (t < 20) setTimeout(() => go(t + 1), 100); return; }"
                  " main.scrollTo({ top: main.scrollTop + el.getBoundingClientRect().top - 120, behavior: 'smooth' });"
                  " const ta = el.querySelector('textarea'); if (ta) setTimeout(() => ta.focus({ preventScroll: true }), 500);"
                  " } catch (e) {} })(0)</script>", height=1)


def _image_column(es, p, pins, be, diagram):
    st.html('<div class="pin-left-marker"></div>')
    if be:
        if diagram["nodes"]:
            st.graphviz_chart(_dot(diagram), width="stretch")
        else:
            st.info("Add boxes to the diagram (below) to see it here.")
        return
    if not es.get("image"):
        st.info("No image yet.")
        return
    pin_editor(es, key=f"{p}_pinimg")  # stable key: built once, updated in place
    st.caption("Drag a pin to move it, or select a pin and click where it should go. Arrow keys nudge the selected pin.")


def render(es, p, rooms):
    """Render all editor widgets. Read the results back with collect(es, p)."""
    hw, be = es.get("type") == "hardware", es.get("type") == "backend"
    diagram, node_ids, node_label = None, [], {}
    if be:
        diagram, _ = parse_diagram(st.session_state.get(f"{p}_nodes", es.get("nodes")), st.session_state.get(f"{p}_edges", es.get("edges")))
        node_ids = [n["id"] for n in diagram["nodes"]]
        node_label = {n["id"]: f"{n['label']}  ({n['id']})" for n in diagram["nodes"]}
    pins = es["pins"]
    pids = [x["pid"] for x in pins]
    if pins and es.get("sel") not in pids:
        es["sel"] = pids[0]

    _sync_whys(es, p)
    st.html(STICKY_CSS)
    st.subheader("1 · Pins")
    left, right = st.columns([1.15, 1], gap="large")
    with left:
        _image_column(es, p, pins, be, diagram)
    with right:
        if pins:
            es["sel"] = st.radio("Pins", pids, index=pids.index(es["sel"]), key=f"{p}_sel_{es['round']}",
                                 format_func=lambda pid: _pin_list_label(pids.index(pid) + 1, pins[pids.index(pid)], p))
        a, b = st.columns(2)
        a.button("＋ Add pin", key=f"{p}_add", on_click=_add_pin, args=(es,), width="stretch")
        if pins:
            sel = pins[pids.index(es["sel"])]
            b.button("🗑 Delete pin", key=f"{p}_del", on_click=_delete_pin, args=(es, sel["pid"]), width="stretch")
            if sel.get("comments"):
                st.caption(f"Deleting this pin also deletes its {len(sel['comments'])} comment(s).")
            _pin_fields(es, p, sel, pids.index(sel["pid"]) + 1, hw, be, node_ids, node_label)
            _sync_selected(es, p, sel)
        else:
            st.info("No pins yet. Add one to point at a part of your project.")

    _why_panel(es, p)

    if be:
        st.subheader("Diagram")
        st.caption("Your project has no UI, so the exhibit shows this diagram instead. Each pin points at one box.")
        c1, c2 = st.columns(2)
        c1.text_area("Boxes (one per line: id | label)", es.get("nodes", ""), key=f"{p}_nodes", height=170)
        c2.text_area("Arrows (one per line: from -> to)", es.get("edges", ""), key=f"{p}_edges", height=170)

    st.subheader("2 · Placard")
    c1, c2, c3 = st.columns([2, 2, 1])
    c1.text_input("Title", es["title"], key=f"{p}_title")
    options = rooms + [NEW_ROOM]
    c2.selectbox("Room (hackathon)", options, index=options.index(es["room"]) if es.get("room") in options else None,
                 key=f"{p}_room")
    if st.session_state.get(f"{p}_room") == NEW_ROOM:
        c2.text_input("New room name", key=f"{p}_room_new")
    c3.text_input("Award (optional)", es["award"], key=f"{p}_award")
    c1, c2 = st.columns([1, 3])
    c1.number_input("Year", min_value=2000, max_value=2100, value=es.get("year"), step=1, key=f"{p}_year")
    c2.pills("Tracks", TRACKS, selection_mode="multi", default=es.get("tracks") or None, key=f"{p}_tracks")
    st.text_area("The problem", es["problem"], key=f"{p}_problem", height=90)
    st.text_area("How it works", es["how"], key=f"{p}_how", height=90)
    c1, c2 = st.columns(2)
    c1.text_input("Tech stack (comma-separated)", ", ".join(es["stack"]), key=f"{p}_stack")
    c2.text_area("Unfinished business (one per line)", "\n".join(es["unfinished"]), key=f"{p}_unfinished", height=90)
    if be:
        c1, c2 = st.columns(2)
        c1.text_area("Example input (optional, e.g. a request)", es.get("ex_in", ""), key=f"{p}_ex_in", height=90)
        c2.text_area("Example output (optional, e.g. the response)", es.get("ex_out", ""), key=f"{p}_ex_out", height=90)
    if hw:
        st.text_area("Parts list (optional, one per line: part | model | qty)", es.get("parts", ""), key=f"{p}_parts", height=120)
    st.text_area("Learning pointer: what should juniors take away?", es["lesson"], key=f"{p}_lesson", height=90)
    c1, c2 = st.columns([3, 2])
    c1.text_input("Key results (optional, self-reported)", es.get("key_results", ""), key=f"{p}_kr",
                  help="Results your repo reports, with the metric and what it was measured on. Max ~25 words. "
                       "Shown in brackets after 'How it works'. Clear it to show nothing.")
    c2.text_input("Key results source (repo file path or URL)", es.get("key_results_source", ""), key=f"{p}_kr_src")
    st.text_input("Demo video link (optional)", es["video"], key=f"{p}_video")

    st.markdown("**Builders**")
    st.caption("Everyone who built this. Contact details only show on the exhibit if you tick the box.")
    for i, b in enumerate(es["builders"]):
        k = lambda field: f"{p}_b{field}_{b['bid']}"
        c1, c2, c3, c4 = st.columns([3, 3, 1.4, 0.8], vertical_alignment="bottom")
        c1.text_input("Name (you)" if i == 0 else "Name", b["name"], key=k("name"))
        c2.text_input("Contact (optional)", b["contact"], key=k("contact"))
        c3.checkbox("Show contact", b["show"], key=k("show"))
        if len(es["builders"]) > 1:
            c4.button("✕", key=k("del"), on_click=_delete_builder, args=(es, b["bid"]), help="Remove this builder")
    st.button("＋ Add a builder", key=f"{p}_badd", on_click=lambda: es["builders"].append(_builder()))



def split_stack(text):
    """'Python, scikit-image (LBP, GLCM), Streamlit' -> ['Python', 'scikit-image (LBP, GLCM)', 'Streamlit'].
    Splits on commas, but not on commas inside brackets, so an item like "scikit-image (LBP, GLCM)"
    stays one chip instead of becoming "scikit-image (LBP" and "GLCM)"."""
    items = []
    current = ""
    depth = 0  # how many brackets are open right now
    for ch in text:
        if ch in "([{":
            depth = depth + 1
        elif ch in ")]}" and depth > 0:
            depth = depth - 1
        if ch == "," and depth == 0:
            items.append(current)
            current = ""
        else:
            current = current + ch
    items.append(current)
    return [item.strip() for item in items if item.strip()]

def collect(es, p, require_whys=False, answerer=None):
    """require_whys: the submit review needs every remaining WHY answered (or removed).
    answerer: whose name goes on new answers (default: the first builder)."""
    """Read the editor's widgets. Returns (values, errors)."""
    ss = st.session_state
    room = ss.get(f"{p}_room")
    if room == NEW_ROOM:
        room = (ss.get(f"{p}_room_new") or "").strip()
    video = (ss.get(f"{p}_video") or "").strip()
    errors = []
    title = (ss.get(f"{p}_title") or "").strip()
    if not title:
        errors.append("Add a title.")
    if not room:
        errors.append("Pick a room.")
    year = ss.get(f"{p}_year")
    if year is None:
        errors.append("Add the year.")
    if video and not re.match(r"^https?://", video):
        errors.append("The video link should start with http(s)://")

    key_results = (ss.get(f"{p}_kr") or "").strip()
    kr_source = (ss.get(f"{p}_kr_src") or "").strip()
    if len(key_results.split()) > 30:
        errors.append(f"Key results is {len(key_results.split())} words. Keep it to about 25.")

    be = es.get("type") == "backend"
    diagram = None
    if be:
        diagram, derr = parse_diagram(ss.get(f"{p}_nodes"), ss.get(f"{p}_edges"))
        errors += derr
        node_ids = {n["id"] for n in diagram["nodes"]}

    pins = []
    for i, pin in enumerate(es["pins"], 1):
        # Pins are read from the editor state: render() syncs the selected pin's widgets into it.
        label = (pin.get("label") or "").strip()
        if not label:
            errors.append(f"Pin {i} needs a label.")
        kept = {k: v for k, v in pin.items() if k != "pid"}
        if be:
            kept["node"] = pin.get("node") or ""
            kept["x"] = kept["y"] = 0
            if kept["node"] not in node_ids:
                errors.append(f"Pin {i}: pick which diagram box it belongs to.")
        if es.get("type") == "hardware":
            pt = pin.get("part") or {}
            part = {f: (pt.get(f) or "").strip() for f in ("name", "model", "role", "datasheet")}
            if part["datasheet"] and not re.match(r"^https?://", part["datasheet"]):
                errors.append(f"Pin {i}: the datasheet link should start with http(s)://")
            kept["part"] = part if any(part.values()) else None
        kept.update({
            "n": i, "label": label, "file": (pin.get("file") or "").strip(), "user_text": (pin.get("user_text") or "").strip(),
            "start_line": int(pin.get("start_line") or 1), "highlight": list(pin.get("highlight") or []), "code": pin.get("code") or "",
        })
        for gone in ("notes", "ai_comments"):  # retired fields (ai_explanation is the chat cache: kept)
            kept.pop(gone, None)
        kept.setdefault("comments", [])
        whys = []
        for w in pin.get("whys", []):
            answer = (w.get("draft", w.get("answer")) or "").strip()
            sug = w.get("suggestion") or {}
            out = {"line": w["line"], "question": w["question"], "answer": answer,
                   "who": w.get("who") or "", "source": w.get("source"), "commit": w.get("commit")}
            if answer != (w.get("answer") or "").strip():  # new or changed answer
                from_commit = bool(answer) and answer == (sug.get("text") or "").strip()
                out.update(who=(answerer or "") if answer else "", source=("commit" if from_commit else "builder") if answer else None,
                           commit=sug.get("commit") if from_commit else None)
            whys.append(out)
        kept["whys"] = whys
        for scratch in ("draft",):
            for w in kept["whys"]:
                w.pop(scratch, None)
        pins.append(kept)

    builders = []
    for b in es["builders"]:
        name = (ss.get(f"{p}_bname_{b['bid']}") or "").strip()
        if name:
            builders.append({"name": name, "contact": (ss.get(f"{p}_bcontact_{b['bid']}") or "").strip(),
                             "show": bool(ss.get(f"{p}_bshow_{b['bid']}"))})
    if not builders:
        errors.append("Add at least one builder (you).")
    if len({b["name"].lower() for b in builders}) < len(builders):
        errors.append("Two builders have the same name. Make each name unique.")

    names = [b["name"] for b in builders]
    for pin in pins:  # fill in who answered, now that builders are known
        for w in pin["whys"]:
            if w["answer"] and not w["who"]:
                w["who"] = names[0] if names else "the builder"
    all_whys = [w for pin in pins for w in pin["whys"]]
    if require_whys:
        open_whys = sum(1 for w in all_whys if not w["answer"])
        if open_whys:
            errors.append(f"Explain your decisions: {open_whys} WHY question{'s are' if open_whys > 1 else ' is'} still unanswered. "
                          "Answer each one, or remove it if it isn't a real decision.")

    values = {
        "builders": builders,
        "year": int(year) if year is not None else None, "tracks": [t for t in (ss.get(f"{p}_tracks") or []) if t in TRACKS],
        "title": title, "room": room, "award": (ss.get(f"{p}_award") or "").strip(), "video": video,
        "placard": {"problem": (ss.get(f"{p}_problem") or "").strip(), "how": (ss.get(f"{p}_how") or "").strip(),
                    "stack": split_stack(ss.get(f"{p}_stack") or ""),
                    "unfinished": [x.strip() for x in (ss.get(f"{p}_unfinished") or "").splitlines() if x.strip()],
                    **({"parts": parse_parts(ss.get(f"{p}_parts"))} if es.get("type") == "hardware" else {})},
        "key_results": key_results or None, "key_results_source": (kr_source or None) if key_results else None,
        "lesson": (ss.get(f"{p}_lesson") or "").strip(),
        **({"diagram": diagram, "example": ({"input": (ss.get(f"{p}_ex_in") or "").strip(), "output": (ss.get(f"{p}_ex_out") or "").strip()}
                                             if ((ss.get(f"{p}_ex_in") or "").strip() or (ss.get(f"{p}_ex_out") or "").strip()) else None)}
           if be else {}), "what_changed": es.get("what_changed", ""),
        "pins": pins,
    }
    return values, errors


def clear_widgets(p):
    for k in [k for k in st.session_state if str(k).startswith(p + "_")]:
        del st.session_state[k]
