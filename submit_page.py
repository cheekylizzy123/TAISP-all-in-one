"""Submit flow: repo URL + video + screenshot -> repo agent drafts -> builder reviews -> approve."""
import io
import re
import time

import streamlit as st
from PIL import Image

import agent
import datalock
import editor
import ownership
import robot
import ui
from exhibits import EXHIBITS_DIR, ROOT, add_owner_key, list_exhibits, load_exhibit, save_exhibit
from gallery import _room_sort_key
from github_repo import RepoError, check_public, parse_repo_url

PRIVATE_MSG = ("We can't see this repo. It's probably private. Make it public on GitHub (Settings → General → "
               "Danger Zone → Change repository visibility → Public), then click Check again.")
BAD_URL_MSG = "That doesn't look like a GitHub repo link (github.com/owner/repo)."
TAGLINE = "Paste your repo, a demo video and one screenshot. The repo agent reads your code and drafts the exhibit; you fix anything it got wrong."
P = "rv"  # widget-key prefix for the review editor
TYPES = {"app": ("App", "Web, mobile or desktop app with a UI. You add one screenshot."),
         "hardware": ("Hardware", "A device you built. You add a photo (and a wiring diagram if you have one)."),
         "backend": ("Backend", "API, pipeline or service with no UI. The agent draws its architecture as a diagram.")}


def _state():
    return st.session_state.setdefault("sub", {"stage": "form"})


def _reset():
    st.session_state.sub = {"stage": "form"}
    editor.clear_widgets(P)
    for k in ("in_repo", "in_video", "in_own", "in_type"):
        st.session_state.pop(k, None)


def _go(**params):
    st.query_params.clear()
    st.query_params.update(params)


def show():
    s = _state()
    fork = st.query_params.get("fork")
    if fork:
        s["fork"] = fork
    st.button("← Back to the Hall", on_click=_go, kwargs={"page": "hall"}, type="tertiary")
    _built_on(s)
    st.title("Submit your build")
    if agent.use_mock():
        st.caption("🧪 Mock mode: the agent replays a recorded run, no API calls.")
    if s["stage"] == "review":
        review(s)
    else:
        form(s)


# ---------------------------------------------------------------- step 1: form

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

    if s.get("block"):
        _blocked(s)
        return

    with st.container(key="ptype"):  # big checkbox-style options (styled in ui.GLOBAL_CSS)
        kind = st.radio("What kind of project is it?", list(TYPES), index=None, key="in_type",
                        format_func=lambda k: TYPES[k][0], captions=[TYPES[k][1] for k in TYPES])
    if kind is None:
        return
    hw, be = kind == "hardware", kind == "backend"
    image_word = "photo" if hw else "screenshot"
    if be:
        st.caption("No UI, so no image needed: the agent draws your architecture as a diagram, and pins point at its boxes.")

    with st.form("submit"):
        repo = st.text_input("GitHub repo URL" + (" (optional: links each part to your firmware)" if hw else ""), key="in_repo")
        video = st.text_input("Demo video link (optional)", key="in_video")
        shot = None if be else st.file_uploader("A photo of your hardware" if hw else "One screenshot of your app", type=["png", "jpg", "jpeg", "webp"])
        wiring = st.file_uploader("Wiring diagram (optional)", type=["png", "jpg", "jpeg", "webp"]) if hw else None
        own = st.checkbox("I own or wrote this project, and I'm happy for its code to be shown in the Hall.", key="in_own")
        go = st.form_submit_button("Run the repo agent →", type="primary")

    if not go:
        return
    problems = []
    if repo or not hw:
        try:
            parse_repo_url(repo)
        except RepoError:
            problems.append(BAD_URL_MSG)
    if video and not re.match(r"^https?://", video.strip()):
        problems.append("The video link should start with http(s)://")
    if shot is None and not be:
        problems.append(f"Add a {image_word}.")
    if not own:
        problems.append("Tick the box to confirm you own or wrote this project.")
    image = wiring_image = None
    if not problems and not be:
        try:
            image = _normalise_image(shot.getvalue())
        except Exception:
            problems.append(f"That {image_word} couldn't be opened as an image.")
        if wiring is not None:
            try:
                wiring_image = _normalise_image(wiring.getvalue())
            except Exception:
                problems.append("The wiring diagram couldn't be opened as an image.")
    if problems:
        for p in problems:
            st.error(p)
        return

    pending = {"repo": repo.strip(), "video": video.strip(), "kind": kind, "image": image, "wiring": wiring_image}
    if pending["repo"] and not _repo_is_public(s, pending):
        st.rerun()
    _run(s, pending)


# ---------------------------------------------------------------- public-repo check, README fallback, run

def _repo_is_public(s, pending):
    """Unauthenticated GitHub check before the agent runs. Not public -> remember the inputs and show the block."""
    status, owner, name = check_public(pending["repo"])
    if status == "ok":
        s.pop("block", None)
        return True
    s["pending"] = pending
    s["block"] = {"why": "bad_url"} if status == "bad_url" else {"why": "private", "owner": owner, "name": name}
    return False


def _clear_block():
    s = _state()
    s.pop("block", None)
    s.pop("pending", None)


def _blocked(s):
    """Shown instead of the form when the repo isn't public, or the agent timed out."""
    block, pending = s["block"], s.get("pending") or {}
    if block["why"] == "private":
        st.error(PRIVATE_MSG)
        st.link_button("Open the repo's settings on GitHub ↗", f"https://github.com/{block['owner']}/{block['name']}/settings")
    elif block["why"] == "timeout":
        msg, bot = st.columns([3, 1], gap="medium")
        msg.error(agent.TIMEOUT_MSG)
        with bot:
            _robot(st.empty(), "error", "The agent ran out of time.")
    else:
        st.error(BAD_URL_MSG)
    a, b, _ = st.columns([1, 1, 2])
    if block["why"] == "private" and a.button("Check again", type="primary", width="stretch"):
        if _repo_is_public(s, pending):
            _run(s, pending)
            return
        st.warning("Still can't see it. Check that the repo is public, then try again.")
    if block["why"] == "timeout" and a.button("Try again", type="primary", width="stretch"):
        s.pop("block", None)
        _run(s, pending)
        return
    b.button("Change the repo link", on_click=_clear_block, width="stretch")

    if pending:
        st.markdown("**Or upload your README instead.** The agent drafts the exhibit from it (without code excerpts).")
        readme = st.file_uploader("README (.md or .txt)", type=["md", "markdown", "txt"], key="readme_up")
        if st.button("Draft from the README", disabled=readme is None):
            text = readme.getvalue().decode("utf-8", errors="replace")
            if not text.strip():
                st.error("That README is empty.")
                return
            s.pop("block", None)
            _run(s, pending, readme=text)


ROBOT_STATES = {  # mood index (robot.MOODS), caption, scanning line
    "working": (1, "TRUST THE PROCESS", True),
    "done": (0, "Done!", False),
    "error": (2, "TAKE A BREAK", False),
}


def _robot(slot, state, note=""):
    """The TAISP robot beside the agent log: working (sunglasses + scanning), done, or error (with the message)."""
    mood, caption, scanning = ROBOT_STATES[state]
    slot.iframe(robot.status_page(mood, caption, note=note, scanning=scanning), height="content")


# Live agent runs use Sonnet, the most expensive call in the app, so each browser session gets a few.
# (Like the AI chat's limit, a page refresh starts a new session; per-person limits need login.)
MAX_AGENT_RUNS_PER_SESSION = 5


def _run(s, pending, readme=None):
    if not agent.use_mock():
        runs = st.session_state.get("agent_runs", 0)
        if runs >= MAX_AGENT_RUNS_PER_SESSION:
            st.error(f"You've run the agent {runs} times in this session, which is the limit. "
                     "Publish one of your drafts, or try again later.")
            return
        st.session_state.agent_runs = runs + 1
    log, result = [], None
    label = "Drafting from your README..." if readme else "The repo agent is reading your code..."
    left, right = st.columns([3, 1], gap="medium")
    with right:
        bot = st.empty()
        _robot(bot, "working")
    with left, st.status(label, expanded=True) as status:
        for event in agent.run_agent(pending["repo"], image_bytes=pending["image"], kind=pending["kind"], readme=readme):
            if event["type"] == "step":
                log.append(event["text"])
                st.write(event["text"])
            elif event["type"] == "error":
                status.update(label="The agent stopped", state="error", expanded=True)
                if event.get("code") == "timeout":
                    s["pending"], s["block"] = pending, {"why": "timeout"}
                    st.rerun()
                _robot(bot, "error", event["text"])
                st.error(event["text"])
                return
            elif event["type"] == "result":
                result = event
        status.update(label="Draft ready", state="complete", expanded=False)
    _robot(bot, "done")
    time.sleep(1.2)  # let the "Done!" robot show for a moment before the review opens

    editor.clear_widgets(P)
    s.pop("block", None)
    s.pop("pending", None)
    s.update(stage="review", draft=result["draft"], mode=result["mode"], log=log, repo=pending["repo"],
             run_id=result.get("run_id"), type=pending["kind"],
             es=editor.state_from_draft(result["draft"], pending["image"], pending["video"], pending["kind"], pending["wiring"]))
    st.rerun()


# ---------------------------------------------------------------- step 2: review

def _built_on(s):
    """Building on another project (?page=submit&fork=<slug>): the same 'Built on <Project>' line as the exhibit."""
    parent = load_exhibit(s["fork"]) if s.get("fork") else None
    if parent:
        ui.built_on_line({"slug": parent["slug"], "title": parent["title"]})
        st.caption("Both projects' maps will link to each other once you publish.")


def review(s):
    notices = {"mock": "🧪 Mock mode: this is the recorded demo draft, not an analysis of your repo.",
               "cache": "This repo was analysed before, so the cached draft was reused (no API cost).",
               "fallback": "⚠ The live agent failed, so this is the cached demo draft. Edit it or start over."}
    if s["mode"] in notices:
        st.info(notices[s["mode"]])
    cost = agent.run_cost(s.get("run_id"))
    note = {"mock": " (mock mode: no API calls)", "cache": " (cached draft reused)"}.get(s["mode"], "")
    with st.expander(f"Agent log ({len(s.get('log', []))} steps)"):
        st.markdown(f"**Cost of this submission: ${cost:.4f}**{note}")
        for line in s.get("log", []):
            st.write("· " + line)

    rooms = sorted({ex.get("room") for ex in list_exhibits() if ex.get("room")}, key=_room_sort_key)
    editor.render(s["es"], P, rooms)

    st.divider()
    missing = len(editor.open_whys(s["es"], P))
    label = (f"Answer {missing} more WHY{'s' if missing > 1 else ''} to publish" if missing else "Approve and publish →")
    a, b, _ = st.columns([1.4, 1, 2.6])
    if a.button(label, type="primary", width="stretch", key="publish_btn"):  # stays clickable; with WHYs missing it shows the first one
        values, errors = editor.collect(s["es"], P, require_whys=True)
        if missing:
            editor.flag_first_open_why(s["es"], P)
            st.rerun()
        if errors:
            for e in errors:
                st.error(e)
            return
        slug, key = publish(s, values)
        ownership.remember(slug, key)  # kept silently in this browser's cookie; never shown
        st.session_state.just_published = slug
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


def publish(s, values):
    """Save the new exhibit. Returns (slug, owner key for this browser)."""
    slug = _unique_slug(values["title"])
    shot_rel = None
    if s["es"].get("image"):
        shot_rel = f"data/screenshots/{slug}-v1.png"
        (ROOT / shot_rel).write_bytes(s["es"]["image"])
    wiring_rel = None
    if s["es"].get("wiring"):
        wiring_rel = f"data/screenshots/{slug}-v1-wiring.png"
        (ROOT / wiring_rel).write_bytes(s["es"]["wiring"])
    ex = {
        "slug": slug, "title": values["title"], "type": s.get("type", "app"), "room": values["room"],
        "year": values["year"], "tracks": values["tracks"], "award": values["award"], "repo": s["repo"],
        "placard": values["placard"], "builders": values["builders"], "built_on_by": [], "comments": [],
        "versions": [{
            "id": "v1", "label": "v1 · First build", "video": values["video"], "slides": "", "screenshot": shot_rel,
            **({"wiring": wiring_rel} if wiring_rel else {}),
            **({"diagram": values["diagram"], "example": values["example"]} if "diagram" in values else {}),
            "commit": s["draft"].get("commit", ""), "what_changed": values["what_changed"], "lesson": values["lesson"],
            "key_results": values["key_results"], "key_results_source": values["key_results_source"],
            "hotspots": values["pins"],
            "agent": {"mode": s["mode"], **(s["draft"].get("agent") or {})},
        }],
    }
    key = add_owner_key(ex, values["builders"][0]["name"])  # the submitter; other devices need real login (roadmap)
    with datalock.LOCK:  # the parent project may be getting comments at the same moment
        parent = load_exhibit(s["fork"]) if s.get("fork") else None
        if parent:
            ex["built_on"] = {"slug": parent["slug"], "title": parent["title"]}
            parent.setdefault("built_on_by", []).append({"title": values["title"], "slug": slug})
            save_exhibit(parent)
        save_exhibit(ex)
    return slug, key
