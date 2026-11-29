"""Submit flow: repo URL + video + screenshot -> repo agent drafts -> builder reviews -> approve."""
import io
import re

import streamlit as st
from PIL import Image, ImageDraw, ImageFont
from streamlit_image_coordinates import streamlit_image_coordinates

import agent
from gallery import _room_sort_key
from exhibits import EXHIBITS_DIR, ROOT, list_exhibits, load_exhibit, save_exhibit
from github_repo import RepoError, parse_repo_url

SAMPLE_SHOT = ROOT / "data" / "mock" / "screenshot.png"
TAGLINE = "Paste your repo, a demo video and one screenshot. The repo agent reads your code and drafts the exhibit; you fix anything it got wrong."


def _state():
    return st.session_state.setdefault("sub", {"stage": "form"})


def _reset():
    st.session_state.sub = {"stage": "form"}
    for k in [k for k in st.session_state if str(k).startswith(("rv_", "pin"))]:
        del st.session_state[k]


def _go(**params):
    st.query_params.clear()
    st.query_params.update(params)


def show():
    s = _state()
    fork = st.query_params.get("fork")
    if fork:
        s["fork"] = fork
    st.button("← Back to the Hall", on_click=_go, type="tertiary")
    st.title("Submit your build")
    _cost_counter()
    if s["stage"] == "review":
        review(s)
    else:
        form(s)


def _cost_counter():
    t = agent.usage_totals()
    mode = "🧪 Mock mode: the agent replays a recorded run, no API calls" if agent.use_mock() else f"🟢 Live agent ({agent.MODEL})"
    st.caption(f"{mode}  ·  API spend so far: **${t['cost_usd']:.4f}** over {t['runs']} agent runs ({t['tokens']:,} tokens)")


# ---------------------------------------------------------------- step 1: form

def _fill_sample():
    st.session_state.in_repo = "https://github.com/demo-student/module-mentor"
    st.session_state.in_video = ""
    st.session_state.in_own = True
    _state()["use_sample"] = True


def _normalise_image(data):
    """Validate the upload and return PNG bytes, at most 1600px wide."""
    img = Image.open(io.BytesIO(data))
    img.load()
    img = img.convert("RGB")
    if img.width > 1600:
        img = img.resize((1600, round(img.height * 1600 / img.width)))
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def form(s):
    st.write(TAGLINE)
    if s.get("fork"):
        parent = load_exhibit(s["fork"])
        if parent:
            st.info(f"You're building on **{parent['title']}**. Your exhibit will be linked under its \"Built on by\" row.")
    if agent.use_mock():
        st.button("Fill in the demo sample", on_click=_fill_sample, help="Mock mode only: a sample repo URL and screenshot for rehearsing the demo.")

    with st.form("submit"):
        repo = st.text_input("GitHub repo URL", key="in_repo", placeholder="https://github.com/you/your-project")
        video = st.text_input("Demo video URL (YouTube)", key="in_video", placeholder="https://youtu.be/...")
        shot = st.file_uploader("One screenshot of your app", type=["png", "jpg", "jpeg", "webp"])
        if s.get("use_sample") and not shot:
            st.caption("Using the sample screenshot (data/mock/screenshot.png). Upload your own to replace it.")
        own = st.checkbox("I own or wrote this project, and I'm happy for its code to be shown in the Hall.", key="in_own")
        go = st.form_submit_button("Run the repo agent →", type="primary")

    if not go:
        return
    problems = []
    try:
        parse_repo_url(repo)
    except RepoError as e:
        problems.append(str(e))
    if video and not re.match(r"^https?://", video.strip()):
        problems.append("The video link should start with http(s)://")
    if shot is None and not s.get("use_sample"):
        problems.append("Add a screenshot.")
    if not own:
        problems.append("Tick the box to confirm you own or wrote this project.")
    image = None
    if not problems:
        try:
            image = _normalise_image(shot.getvalue() if shot else SAMPLE_SHOT.read_bytes())
        except Exception:
            problems.append("That screenshot couldn't be opened as an image.")
    if problems:
        for p in problems:
            st.error(p)
        return

    log, result = [], None
    with st.status("The repo agent is reading your code...", expanded=True) as status:
        for event in agent.run_agent(repo, image_bytes=image):
            if event["type"] == "step":
                log.append(event["text"])
                st.write(event["text"])
            elif event["type"] == "error":
                status.update(label="The agent couldn't read that repo", state="error")
                st.error(event["text"])
                return
            elif event["type"] == "result":
                result = event
        status.update(label="Draft ready", state="complete", expanded=False)

    s.update(stage="review", draft=result["draft"], mode=result["mode"], log=log,
             image=image, video=video.strip(), repo=repo.strip())
    st.rerun()


# ---------------------------------------------------------------- step 2: review

def _font(size):
    return ImageFont.load_default(size=size)


def _pinned_image(image_bytes, hotspots, selected):
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    d = ImageDraw.Draw(img)
    r = max(14, img.width // 55)
    for h in hotspots:
        x, y = h["x"] / 100 * img.width, h["y"] / 100 * img.height
        on = h["n"] == selected
        d.ellipse([x - r - 3, y - r - 3, x + r + 3, y + r + 3], fill="white")
        d.ellipse([x - r, y - r, x + r, y + r], fill="#52ab98" if on else "#2b6777")
        label = str(h["n"])
        f = _font(int(r * 1.2))
        w = d.textlength(label, font=f)
        d.text((x - w / 2, y - r * 0.7), label, font=f, fill="#0f2f36" if on else "white")
    return img


def _apply_pin_event(s, ev):
    """Click: move the selected pin there. Drag: move the pin nearest the drag start to the drop point."""
    hotspots = s["draft"]["hotspots"]
    w, h = ev.get("width") or 1, ev.get("height") or 1
    if "x1" in ev:
        x1, y1, x2, y2 = ev["x1"] / w * 100, ev["y1"] / h * 100, ev["x2"] / w * 100, ev["y2"] / h * 100
    else:
        x1 = x2 = ev["x"] / w * 100
        y1 = y2 = ev["y"] / h * 100
    target = next(p for p in hotspots if p["n"] == s.get("pin_sel", 1))
    if abs(x2 - x1) > 1.5 or abs(y2 - y1) > 1.5:  # a drag: grab whichever pin is under the start point
        nearest = min(hotspots, key=lambda p: (p["x"] - x1) ** 2 + (p["y"] - y1) ** 2)
        if (nearest["x"] - x1) ** 2 + (nearest["y"] - y1) ** 2 < 6 ** 2:
            target = nearest
    target["x"] = round(max(1, min(99, x2)), 1)
    target["y"] = round(max(1, min(99, y2)), 1)
    s["pin_sel"] = target["n"]


def _mmss(text):
    text = (text or "").strip()
    if not text:
        return None
    m = re.fullmatch(r"(?:(\d+):)?(\d{1,2})", text)
    return int(m.group(1) or 0) * 60 + int(m.group(2)) if m else None


def review(s):
    draft = s["draft"]
    hotspots = draft["hotspots"]
    notices = {"mock": "🧪 Mock mode: this is the recorded demo draft, not an analysis of your repo.",
               "cache": "This repo was analysed before, so the cached draft was reused (no API cost).",
               "fallback": "⚠ The live agent failed, so this is the cached demo draft. Edit it or start over."}
    if s["mode"] in notices:
        st.info(notices[s["mode"]])
    with st.expander(f"Agent log ({len(s.get('log', []))} steps)"):
        for line in s.get("log", []):
            st.write("· " + line)

    st.subheader("1 · Check the pins")
    st.caption("Drag a pin to move it, or pick a pin below and click where it should go.")
    if hotspots:
        s.setdefault("pin_sel", hotspots[0]["n"])
        s["pin_sel"] = st.radio("Pin to move", [h["n"] for h in hotspots], horizontal=True,
                                index=[h["n"] for h in hotspots].index(s["pin_sel"]),
                                format_func=lambda n: f"{n}. {next(h['label'] for h in hotspots if h['n'] == n)}")
        s.setdefault("pin_round", 0)
        ev = streamlit_image_coordinates(_pinned_image(s["image"], hotspots, s["pin_sel"]), width="stretch",
                                         click_and_drag=True, key=f"pin_img_{s['pin_round']}")
        if ev:
            _apply_pin_event(s, ev)
            s["pin_round"] += 1  # fresh widget so the same event isn't applied twice
            st.rerun()

    st.subheader("2 · Check the words")
    rooms = sorted({ex.get("room") for ex in list_exhibits() if ex.get("room")}, key=_room_sort_key)  # newest first
    c1, c2, c3 = st.columns([2, 2, 1])
    c1.text_input("Title", draft["title"], key="rv_title")
    room_choice = c2.selectbox("Room (hackathon)", rooms + ["New room..."], key="rv_room")
    if room_choice == "New room...":
        c2.text_input("New room name", placeholder="e.g. Mini Hack Feb 2027", key="rv_room_new")
    c3.text_input("Award (optional)", key="rv_award")
    st.text_area("The problem", draft["problem"], key="rv_problem", height=90)
    st.text_area("How it works", draft["how"], key="rv_how", height=90)
    c1, c2 = st.columns(2)
    c1.text_input("Tech stack (comma-separated)", ", ".join(draft["stack"]), key="rv_stack")
    c2.text_area("Unfinished business (one per line)", "\n".join(draft["unfinished"]), key="rv_unfinished", height=90)

    st.subheader("3 · Check the hotspots")
    for h in hotspots:
        n = h["n"]
        with st.expander(f"Hotspot {n}: {h['label']}  ·  {h['file']}", expanded=n == 1):
            a, b, c = st.columns([2, 2, 1])
            a.text_input("Label", h["label"], key=f"rv_label_{n}")
            b.text_input("File", h["file"], key=f"rv_file_{n}")
            c.text_input("Video time (m:ss)", "", key=f"rv_time_{n}", placeholder="0:30")
            st.text_area("What it does (for users)", h["user_text"], key=f"rv_user_{n}", height=70)
            st.text_area("AI explanation (for builders)", h["ai_explanation"], key=f"rv_ai_{n}", height=90)
            a, b = st.columns([1, 3])
            a.number_input("First line number", min_value=1, value=int(h["start_line"]), key=f"rv_start_{n}")
            b.text_input("Highlighted lines (comma-separated)", ", ".join(map(str, h["highlight"])), key=f"rv_hl_{n}")
            st.text_area("Code excerpt", h["code"], key=f"rv_code_{n}", height=200)

    st.divider()
    a, b, _ = st.columns([1, 1, 3])
    if a.button("Approve and publish →", type="primary", width="stretch"):
        slug = publish(s)
        if slug:
            _reset()
            _go(e=slug)
            st.rerun()
    b.button("Start over", on_click=_reset, width="stretch")


# ---------------------------------------------------------------- step 3: approve

def _unique_slug(title):
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40] or "exhibit"
    slug, i = base, 2
    while (EXHIBITS_DIR / f"{slug}.json").exists():
        slug, i = f"{base}-{i}", i + 1
    return slug


def publish(s):
    ss = st.session_state
    title = ss.rv_title.strip()
    room = (ss.get("rv_room_new") or "").strip() if ss.rv_room == "New room..." else ss.rv_room
    if not title or not room:
        st.error("Add a title and a room.")
        return None
    slug = _unique_slug(title)
    shot_rel = f"data/screenshots/{slug}-v1.png"
    (ROOT / shot_rel).write_bytes(s["image"])

    hotspots = []
    for h in s["draft"]["hotspots"]:
        n = h["n"]
        hotspots.append({
            "n": n, "label": ss[f"rv_label_{n}"].strip(), "x": h["x"], "y": h["y"], "timestamp": _mmss(ss[f"rv_time_{n}"]),
            "user_text": ss[f"rv_user_{n}"].strip(), "file": ss[f"rv_file_{n}"].strip(), "code": ss[f"rv_code_{n}"],
            "start_line": int(ss[f"rv_start_{n}"]),
            "highlight": [int(x) for x in re.findall(r"\d+", ss[f"rv_hl_{n}"])],
            "ai_explanation": ss[f"rv_ai_{n}"].strip(), "notes": [], "comments": [],
        })
    ex = {
        "slug": slug, "title": title, "room": room, "award": ss.get("rv_award", "").strip(), "repo": s["repo"],
        "placard": {"problem": ss.rv_problem.strip(), "how": ss.rv_how.strip(),
                    "stack": [x.strip() for x in ss.rv_stack.split(",") if x.strip()],
                    "unfinished": [x.strip() for x in ss.rv_unfinished.splitlines() if x.strip()]},
        "builders": [], "built_on_by": [], "comments": [],
        "versions": [{
            "id": "v1", "label": "v1 · First build", "video": s["video"], "slides": "", "screenshot": shot_rel,
            "commit": s["draft"].get("commit", ""), "what_changed": "The first version submitted to the Hall.", "lesson": "",
            "hotspots": hotspots,
            "agent": {"mode": s["mode"], **{k: v for k, v in (s["draft"].get("agent") or {}).items()}},
        }],
    }
    parent = load_exhibit(s["fork"]) if s.get("fork") else None
    if parent:
        ex["built_on"] = {"slug": parent["slug"], "title": parent["title"]}
        parent.setdefault("built_on_by", []).append({"title": title, "slug": slug})
        save_exhibit(parent)
    save_exhibit(ex)
    return slug
