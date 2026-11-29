"""Exhibit editor shared by the submit review screen and the owner's edit screen.

Works on an "edit state" dict (es) kept in st.session_state:
  {title, room, award, problem, how, stack, unfinished, lesson, what_changed, video,
   image (bytes), pins: [ {pid, label, x, y, file, ...} ], sel (pid), round}
Pins carry a stable `pid` so deleting/adding one never shifts another pin's widgets.
Every widget key starts with a prefix so several editors can't collide.
"""
import io
import re
import secrets

import streamlit as st
from PIL import Image, ImageDraw, ImageFont
from streamlit_image_coordinates import streamlit_image_coordinates

from exhibits import ROOT, TRACKS

NEW_ROOM = "New room..."


def new_pid():
    return secrets.token_hex(4)


def _pin(h):
    pin = dict(h)
    pin["pid"] = new_pid()
    pin.pop("notes", None)
    pin["ai_comments"] = list(h.get("ai_comments") or [])
    pin["whys"] = [dict(w, wid=new_pid()) for w in h.get("whys") or []]
    return pin


def _aic_text(comments):
    return "\n".join(f"{c['line']} | {c['text']}" for c in comments or [])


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
    lines = ["digraph { rankdir=LR; node [shape=box, style=\"rounded,filled\", fillcolor=\"#eef3f6\", color=\"#2b6777\", fontname=Helvetica];"]
    lines += [f"{q(n['id'])} [label={q(n['label'])}];" for n in diagram["nodes"]]
    lines += [f"{q(a)} -> {q(b)} [color=\"#2b6777\"];" for a, b in diagram["edges"]]
    return "\n".join(lines + ["}"])


def state_from_draft(draft, image, video, kind="app", wiring=None):
    pins = [_pin(h) for h in draft.get("hotspots", [])]
    return {"title": draft.get("title", ""), "room": None, "award": "", "problem": draft.get("problem", ""),
            "how": draft.get("how", ""), "stack": draft.get("stack", []), "unfinished": draft.get("unfinished", []),
            "lesson": "", "what_changed": "", "video": video, "image": image, "pins": pins,
            "key_results": draft.get("key_results") or "", "key_results_source": draft.get("key_results_source") or "",
            "type": kind, "wiring": wiring, "parts": _parts_text(draft.get("parts")),
            "year": None, "tracks": [t for t in draft.get("tracks", []) if t in TRACKS],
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
            "year": ex.get("year"), "tracks": [t for t in ex.get("tracks", []) if t in TRACKS],
            "nodes": _nodes_text(v.get("diagram")), "edges": _edges_text(v.get("diagram")),
            "ex_in": (v.get("example") or {}).get("input", ""), "ex_out": (v.get("example") or {}).get("output", ""),
            "builders": [_builder(b) for b in ex.get("builders", [])] or [_builder()]}


# ---------------------------------------------------------------- pins on the screenshot

def _pinned_image(image_bytes, pins, selected):
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    d = ImageDraw.Draw(img)
    r = max(14, img.width // 55)
    f = ImageFont.load_default(size=int(r * 1.2))
    for i, pin in enumerate(pins, 1):
        x, y = pin["x"] / 100 * img.width, pin["y"] / 100 * img.height
        on = pin["pid"] == selected
        d.ellipse([x - r - 3, y - r - 3, x + r + 3, y + r + 3], fill="white")
        d.ellipse([x - r, y - r, x + r, y + r], fill="#52ab98" if on else "#2b6777")
        w = d.textlength(str(i), font=f)
        d.text((x - w / 2, y - r * 0.7), str(i), font=f, fill="#0f2f36" if on else "white")
    return img


def apply_pin_event(es, ev):
    """Click: move the selected pin there. Drag: move the pin nearest the drag start to the drop point."""
    pins = es["pins"]
    if not pins:
        return
    w, h = ev.get("width") or 1, ev.get("height") or 1
    if "x1" in ev:
        x1, y1, x2, y2 = ev["x1"] / w * 100, ev["y1"] / h * 100, ev["x2"] / w * 100, ev["y2"] / h * 100
    else:
        x1 = x2 = ev["x"] / w * 100
        y1 = y2 = ev["y"] / h * 100
    target = next((p for p in pins if p["pid"] == es.get("sel")), pins[0])
    if abs(x2 - x1) > 1.5 or abs(y2 - y1) > 1.5:  # a drag: grab whichever pin is under the start point
        nearest = min(pins, key=lambda p: (p["x"] - x1) ** 2 + (p["y"] - y1) ** 2)
        if (nearest["x"] - x1) ** 2 + (nearest["y"] - y1) ** 2 < 6 ** 2:
            target = nearest
    target["x"] = round(max(1, min(99, x2)), 1)
    target["y"] = round(max(1, min(99, y2)), 1)
    es["sel"] = target["pid"]


def _add_pin(es):
    pin = {"pid": new_pid(), "label": "", "x": 50, "y": 50, "user_text": "", "file": "", "code": "",
           "start_line": 1, "highlight": [], "ai_explanation": "", "ai_comments": [], "whys": [], "comments": []}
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

def render(es, p, rooms):
    """Render all editor widgets. Read the results back with collect(es, p)."""
    hw, be = es.get("type") == "hardware", es.get("type") == "backend"
    if be:
        st.subheader("1 · Diagram")
        st.caption("Your project has no screen, so the exhibit shows this diagram instead. Each pin points at one box.")
        c1, c2 = st.columns(2)
        c1.text_area("Boxes (one per line: id | label)", es.get("nodes", ""), key=f"{p}_nodes", height=170)
        c2.text_area("Arrows (one per line: from -> to)", es.get("edges", ""), key=f"{p}_edges", height=170)
        diagram, _ = parse_diagram(st.session_state.get(f"{p}_nodes", es.get("nodes")), st.session_state.get(f"{p}_edges", es.get("edges")))
        if diagram["nodes"]:
            st.graphviz_chart(_dot(diagram), width="stretch")
    st.subheader("2 · Pins" if be else "1 · Pins")
    st.caption(("Pick each pin's box under Pin details. " if be else "") + ("Pins go on the **photo**: one per part. " if hw else "") +
               "Drag a pin to move it, or select a pin and click where it should go. Add your own pins, or delete ones that are wrong.")
    pins = es["pins"]
    a, b, _ = st.columns([1, 1, 3])
    a.button("＋ Add a pin", key=f"{p}_add", on_click=_add_pin, args=(es,), width="stretch")
    if pins:
        pids = [x["pid"] for x in pins]
        if es.get("sel") not in pids:
            es["sel"] = pids[0]
        es["sel"] = st.radio("Selected pin", pids, horizontal=True, index=pids.index(es["sel"]), key=f"{p}_sel_{es['round']}",
                             format_func=lambda pid: f"{pids.index(pid) + 1}. {_pin_label(p, pins[pids.index(pid)])}")
        sel = pins[pids.index(es["sel"])]
        b.button(f"🗑 Delete pin {pids.index(es['sel']) + 1}", key=f"{p}_del", on_click=_delete_pin, args=(es, sel["pid"]), width="stretch")
        if sel.get("comments"):
            st.caption(f"Deleting this pin also deletes its {len(sel['comments'])} comment(s).")
    else:
        st.info("No pins yet. Add one to point at a part of your app.")
    if es.get("image") and not be:
        ev = streamlit_image_coordinates(_pinned_image(es["image"], pins, es.get("sel")), width="stretch",
                                         click_and_drag=True, key=f"{p}_img_{es['round']}")
        if ev and pins:
            apply_pin_event(es, ev)
            es["round"] += 1  # fresh widget so the same event isn't applied twice
            st.rerun()

    st.subheader("3 · Placard" if be else "2 · Placard")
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
    st.caption("Everyone who built this. Each builder gets their own private edit link when you publish. "
               "Contact details only show on the exhibit if you tick the box.")
    for i, b in enumerate(es["builders"]):
        k = lambda field: f"{p}_b{field}_{b['bid']}"
        c1, c2, c3, c4 = st.columns([3, 3, 1.4, 0.8], vertical_alignment="bottom")
        c1.text_input("Name (you)" if i == 0 else "Name", b["name"], key=k("name"))
        c2.text_input("Contact (optional)", b["contact"], key=k("contact"))
        c3.checkbox("Show contact", b["show"], key=k("show"))
        if len(es["builders"]) > 1:
            c4.button("✕", key=k("del"), on_click=_delete_builder, args=(es, b["bid"]), help="Remove this builder")
    st.button("＋ Add a builder", key=f"{p}_badd", on_click=lambda: es["builders"].append(_builder()))

    _explain_decisions(es, p, "4" if be else "3")

    st.subheader("5 · Pin details" if be else "4 · Pin details")
    if be:
        node_ids = [n["id"] for n in diagram["nodes"]]
        node_label = {n["id"]: f"{n['label']}  ({n['id']})" for n in diagram["nodes"]}
    if not pins:
        st.caption("Add a pin above to fill in its details.")
    for i, pin in enumerate(pins, 1):
        k = lambda field: f"{p}_{field}_{pin['pid']}"
        with st.expander(f"Pin {i}: {_pin_label(p, pin)}" + (f"  ·  {pin['file']}" if pin.get("file") else ""), expanded=pin["pid"] == es.get("sel")):
            a, b = st.columns(2)
            a.text_input("Label (what users see on screen)", pin["label"], key=k("label"))
            b.text_input("File" + (" (optional for hardware)" if hw else ""), pin.get("file", ""), key=k("file"))
            if be:
                st.selectbox("Diagram box (id)", node_ids, index=node_ids.index(pin["node"]) if pin.get("node") in node_ids else None,
                             key=k("node"))
                chosen = st.session_state.get(k("node"), pin.get("node"))
                if chosen in node_label:
                    st.caption(f"Box: {node_label[chosen]}")
            if hw:
                pt = pin.get("part") or {}
                c1, c2 = st.columns(2)
                c1.text_input("Part name", pt.get("name", ""), key=k("pname"))
                c2.text_input("Model", pt.get("model", ""), key=k("pmodel"))
                c1, c2 = st.columns([3, 2])
                c1.text_input("Role (what this part does)", pt.get("role", ""), key=k("prole"))
                c2.text_input("Datasheet link (optional)", pt.get("datasheet", ""), key=k("pds"))
            st.text_area("What it does (for users)", pin.get("user_text", ""), key=k("user"), height=70)
            st.text_area("AI explanation (for builders)", pin.get("ai_explanation", ""), key=k("ai"), height=90)
            a, b = st.columns([1, 3])
            a.number_input("First line number", min_value=1, value=int(pin.get("start_line") or 1), key=k("start"))
            b.text_input("Highlighted lines (comma-separated)", ", ".join(map(str, pin.get("highlight", []))), key=k("hl"))
            st.text_area("Code excerpt", pin.get("code", ""), key=k("code"), height=200)
            st.text_area("AI comments (one per line: line | comment). Edit them, or delete a line to remove it.",
                         _aic_text(pin.get("ai_comments")), key=k("aic"), height=90)


def _explain_decisions(es, p, num):
    """Every WHY with its code line, the question, an answer box, and 'Use this' for a commit suggestion."""
    items = [(i, pin, w) for i, pin in enumerate(es["pins"], 1) for w in pin.get("whys", [])]
    st.subheader(f"{num} · Explain your decisions")
    if not items:
        st.caption("No WHY questions for this version.")
        return
    need = min(2, len(items))
    answered = sum(1 for _, _, w in items if (st.session_state.get(f"{p}_why_{w['wid']}", w.get("answer")) or "").strip())
    st.caption(f"The agent spotted decisions only you can explain. Answer at least {need} of {len(items)} to publish; "
               f"skip the rest (visitors can then ask about them). Answered so far: **{answered}**.")
    for i, pin, w in items:
        key = f"{p}_why_{w['wid']}"
        with st.container(border=True):
            lines = (pin.get("code") or "").split("\n")
            idx = int(w["line"]) - int(pin.get("start_line") or 1)
            code_line = lines[idx] if 0 <= idx < len(lines) else ""
            st.caption(f"Pin {i}: {pin['label']} · {pin.get('file', '')} line {w['line']}")
            if code_line:
                st.code(f"{w['line']}  {code_line}", language=None)
            st.markdown(f"**{w['question']}**")
            st.text_area("Your answer", w.get("answer") or "", key=key, height=80, label_visibility="collapsed")
            sug = w.get("suggestion")
            if sug and sug.get("text"):
                c1, c2 = st.columns([5, 1], vertical_alignment="center")
                c1.caption(f"From commit {sug.get('commit', '')}: “{sug['text']}”")
                c2.button("Use this", key=f"{p}_use_{w['wid']}", on_click=_use_suggestion, args=(key, sug["text"]), width="stretch")


def _parse_aic(text, first, last, i, errors):
    out = []
    for line in (text or "").splitlines():
        if not line.strip():
            continue
        num, sep, body = line.partition("|")
        if not sep or not num.strip().isdigit() or not body.strip():
            errors.append(f"Pin {i}: AI comment '{line.strip()[:40]}' should look like 'line | comment'.")
        elif not first <= int(num) <= last:
            errors.append(f"Pin {i}: AI comment on line {num.strip()} is outside the excerpt ({first}–{last}).")
        else:
            out.append({"line": int(num), "text": body.strip()})
    return out


def collect(es, p, require_whys=False, answerer=None):
    """require_whys: the submit review needs at least 2 WHYs answered (or all, if fewer).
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
        g = lambda field: ss.get(f"{p}_{field}_{pin['pid']}")
        label = (g("label") or "").strip()
        if not label:
            errors.append(f"Pin {i} needs a label.")
        kept = {k: v for k, v in pin.items() if k != "pid"}
        if be:
            kept["node"] = g("node") or ""
            kept["x"] = kept["y"] = 0
            if kept["node"] not in node_ids:
                errors.append(f"Pin {i}: pick which diagram box it belongs to.")
        if es.get("type") == "hardware":
            part = {"name": (g("pname") or "").strip(), "model": (g("pmodel") or "").strip(),
                    "role": (g("prole") or "").strip(), "datasheet": (g("pds") or "").strip()}
            if part["datasheet"] and not re.match(r"^https?://", part["datasheet"]):
                errors.append(f"Pin {i}: the datasheet link should start with http(s)://")
            kept["part"] = part if any(part.values()) else None
        kept.update({
            "n": i, "label": label, "file": (g("file") or "").strip(), "user_text": (g("user") or "").strip(),
            "ai_explanation": (g("ai") or "").strip(), "start_line": int(g("start") or 1),
            "highlight": [int(x) for x in re.findall(r"\d+", g("hl") or "")], "code": g("code") or "",
        })
        kept.pop("notes", None)
        kept.setdefault("comments", [])
        first = kept["start_line"]
        last = first + max(0, len(kept["code"].split("\n")) - 1)
        kept["ai_comments"] = _parse_aic(g("aic") if g("aic") is not None else _aic_text(pin.get("ai_comments")), first, last, i, errors)
        whys = []
        for w in pin.get("whys", []):
            answer = (ss.get(f"{p}_why_{w['wid']}", w.get("answer")) or "").strip()
            sug = w.get("suggestion") or {}
            out = {"line": w["line"], "question": w["question"], "answer": answer,
                   "who": w.get("who") or "", "source": w.get("source"), "commit": w.get("commit")}
            if answer != (w.get("answer") or "").strip():  # new or changed answer
                from_commit = bool(answer) and answer == (sug.get("text") or "").strip()
                out.update(who=(answerer or "") if answer else "", source=("commit" if from_commit else "builder") if answer else None,
                           commit=sug.get("commit") if from_commit else None)
            whys.append(out)
        kept["whys"] = whys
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
        errors.append("Two builders have the same name. Make each name unique so each gets their own edit link.")

    names = [b["name"] for b in builders]
    for pin in pins:  # fill in who answered, now that builders are known
        for w in pin["whys"]:
            if w["answer"] and not w["who"]:
                w["who"] = names[0] if names else "the builder"
    all_whys = [w for pin in pins for w in pin["whys"]]
    if require_whys and all_whys:
        need = min(2, len(all_whys))
        done = sum(1 for w in all_whys if w["answer"])
        if done < need:
            errors.append(f"Explain your decisions: answer at least {need} WHY question{'s' if need > 1 else ''} ({done} answered so far).")

    values = {
        "builders": builders,
        "year": int(year) if year is not None else None, "tracks": [t for t in (ss.get(f"{p}_tracks") or []) if t in TRACKS],
        "title": title, "room": room, "award": (ss.get(f"{p}_award") or "").strip(), "video": video,
        "placard": {"problem": (ss.get(f"{p}_problem") or "").strip(), "how": (ss.get(f"{p}_how") or "").strip(),
                    "stack": [x.strip() for x in (ss.get(f"{p}_stack") or "").split(",") if x.strip()],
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
