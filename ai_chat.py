"""Builder mode AI chat: explains the selected pin's code chunk in plain English and answers follow-ups.

- Model: claude-haiku-5-5 (agent.PIN_MODEL). Context is ONLY the chunk, its file name and the exhibit's placard.
  Code is never executed.
- The first explanation per pin is cached in the exhibit JSON as hotspot["ai_explanation"] =
  {"text", "code_sha1", "model"}; it's reused while the pin's code is unchanged. Follow-ups are never cached.
- Mock mode (no key / USE_MOCK): canned explanations from the seed data (hand-written, cached with
  model "seed"; live mode ignores those and asks the AI), follow-ups get a canned note. If the API fails, the reader sees a friendly message.

How the exhibit iframe reaches Python: a tiny hidden bidirectional component (the "bridge") on the exhibit page
puts window.__taispAI(request) on the parent page. The iframe calls it, the component sends the request to Python
as a trigger value, the callback answers it, and on the rerun the component posts the answer back into the frame
with postMessage. The exhibit HTML never changes because of the chat, so the frame is never reloaded.
"""
import hashlib
import re

import streamlit as st

import agent
import datalock
from exhibits import load_exhibit, save_exhibit

MODEL = agent.PIN_MODEL            # claude-haiku-5-5
MAX_Q = 300                        # characters per question
MAX_TURNS = 8                      # earlier messages sent with a follow-up
MAX_CALLS_PER_SESSION = 60
TIMEOUT = 30                       # seconds per request
FAIL_MSG = "The AI couldn't answer right now. Try again in a moment."

SYSTEM = """You explain one chunk of code from a student hackathon project to junior university students.
Use plain English, 2 to 3 short sentences (about 60 words), no headings or bullet points, no code blocks.
Say what the chunk does, then why it matters for the project. Only use the code and project notes you are given,
and never invent features. If a detail isn't visible in the chunk, simply leave it out: don't write sentences like
"I can't tell from this code" unless the student asks about that detail. Finish with a complete sentence."""

EXPLAIN_MORE = "Explain this in more detail."  # sent by the "Explain more" button in the exhibit
MORE = """The student pressed "Explain more". Walk through what this chunk does step by step, in the order the code runs,
in up to 8 short sentences of plain English. Mention the specific names in the code (variables, functions, files)."""

STYLE = "brief"  # saved with each explanation; older (longer) saved explanations get asked again once

FOLLOW_UP = """Answer the student's follow-up question about this same chunk in at most 5 short sentences of plain English.
If the question isn't about this code or project, say you can only help with this chunk."""


def _sha(code):
    return hashlib.sha1((code or "").encode("utf-8")).hexdigest()[:12]


def _find(slug, version_id, n):
    ex = load_exhibit(slug) if re.fullmatch(r"[a-z0-9-]{1,80}", str(slug or "")) else None
    v = next((v for v in (ex or {}).get("versions", []) if v.get("id") == version_id), None)
    h = next((h for h in (v or {}).get("hotspots", []) if str(h.get("n")) == str(n)), None)
    return ex, v, h


def _context(ex, h):
    p = ex.get("placard") or {}
    start = int(h.get("start_line") or 1)
    end = start + max(0, len((h.get("code") or "").split("\n")) - 1)
    return (f"Project: {ex.get('title', '')}\nProblem: {p.get('problem', '')}\nHow it works: {p.get('how', '')}\n"
            f"Tech stack: {', '.join(p.get('stack') or [])}\n\nFile: {h.get('file', '')} (lines {start}-{end})\n"
            f"<code>\n{h.get('code', '')}\n</code>")


def _canned(ex, h):
    return (f"This is the code behind “{h.get('label', 'this pin')}” in {ex.get('title', 'this project')}. "
            f"{h.get('user_text', '')}".strip())


def _trim_to_sentence(text):
    """If an answer was cut off by the token limit, drop the half-finished last sentence
    so nobody sees (or saves) something like '...versions starting with 3.81, 3'."""
    last_end = -1
    for mark in (". ", "! ", "? "):
        position = text.rfind(mark)
        if position > last_end:
            last_end = position
    if text.endswith((".", "!", "?")):
        return text
    if last_end == -1:
        return text + "…"  # no full sentence at all: show it, but mark it as unfinished
    return text[:last_end + 1]


def _finished(text):
    """True if a saved explanation ends like a finished sentence. Explanations saved before the
    token-limit fix can stop mid-word ("...that compiles the J"); those get asked for again."""
    return text.rstrip().endswith((".", "!", "?", "…", '"', "”", ")", "`"))


def _call(system, messages, slug):
    client = agent._client().with_options(timeout=TIMEOUT, max_retries=1)
    # 1024 leaves plenty of room for a 3-5 sentence answer (400 was cutting answers off mid-sentence).
    # effort "low": a short plain-English explanation doesn't need long thinking, and thinking also uses up
    # max_tokens (the other Haiku calls in agent.py already use low effort).
    resp = client.messages.create(model=MODEL, max_tokens=1500, system=system, messages=messages,
                                  output_config={"effort": "low"})
    agent.log_usage("ai_explain", slug, resp.usage, model=MODEL)
    if resp.stop_reason == "refusal":
        raise RuntimeError("refused")
    # The answer can arrive as SEVERAL text pieces (e.g. split around thinking). Join them all:
    # taking only the first piece is what cut answers off mid-sentence.
    pieces = []
    for block in resp.content:
        if block.type == "text":
            pieces.append(block.text)
    text = "".join(pieces).strip()
    if resp.stop_reason == "max_tokens":
        text = _trim_to_sentence(text)
    if text and not text.endswith((".", "!", "?", "…")):
        text = text + "."
    return text


def _clean_history(history):
    out = []
    for m in (history or [])[-MAX_TURNS:]:
        if not isinstance(m, dict) or m.get("err"):
            continue
        role = "user" if m.get("who") == "you" else "assistant"
        text = str(m.get("text") or "")[:1500].strip()
        if not text:
            continue
        if out and out[-1]["role"] == role:
            out[-1]["content"] += "\n" + text
        else:
            out.append({"role": role, "content": text})
    return out


def answer(req):
    """req: {slug, version, n, question, history}. Returns (text, error)."""
    ex, v, h = _find(req.get("slug"), req.get("version"), req.get("n"))
    if h is None:
        return None, "This pin doesn't exist any more."
    if not (h.get("code") or "").strip():
        return "This pin has no code, so there's nothing to explain here.", None
    question = str(req.get("question") or "").strip()[:MAX_Q]
    cached = h.get("ai_explanation") or {}
    cached_ok = bool(cached.get("text")) and cached.get("code_sha1") in (None, _sha(h.get("code")))
    if cached.get("model") == "seed" and not agent.use_mock():
        cached_ok = False  # hand-written demo text (model "seed") is for mock mode; live mode asks the AI
    if cached_ok and not agent.use_mock() and cached.get("model") != "seed" and cached.get("style") != STYLE:
        cached_ok = False  # saved before explanations were made brief: ask once more in the brief style
    if cached_ok and not agent.use_mock() and not _finished(cached["text"]):
        cached_ok = False  # saved before the token-limit fix and cut off mid-sentence: ask the AI again

    if not question:  # the first explanation for this pin
        if cached_ok:
            return cached["text"], None
        if agent.use_mock():
            return _canned(ex, h) + " (Mock mode: a canned explanation.)", None
    elif agent.use_mock():
        return ("Mock mode: follow-up questions need the live AI, so here's the explanation again. "
                + (cached["text"] if cached_ok else _canned(ex, h))), None

    calls = st.session_state.get("ai_calls", 0)
    if calls >= MAX_CALLS_PER_SESSION:
        return None, "You've asked a lot of questions in this session. Try again later."
    st.session_state.ai_calls = calls + 1
    ctx = _context(ex, h)
    try:
        if not question:
            text = _call(SYSTEM, [{"role": "user", "content": ctx + "\n\nExplain what this chunk does."}], ex["slug"])
            with datalock.LOCK:  # reload + save under the lock so comments posted meanwhile aren't lost
                fresh, fv, fh = _find(ex["slug"], v["id"], h["n"])
                if fh is not None and text:
                    fh["ai_explanation"] = {"text": text, "code_sha1": _sha(fh.get("code")), "model": MODEL, "style": STYLE}
                    save_exhibit(fresh)
            return text or FAIL_MSG, None if text else FAIL_MSG
        msgs = [{"role": "user", "content": ctx + "\n\nExplain what this chunk does."}]
        hist = _clean_history(req.get("history"))
        if hist and hist[0]["role"] == "user":
            hist = [{"role": "assistant", "content": cached.get("text") or "(explanation)"}] + hist
        if not hist:
            hist = [{"role": "assistant", "content": cached.get("text") or _canned(ex, h)}]
        msgs += hist
        if msgs[-1]["role"] == "user":
            msgs[-1]["content"] += "\n" + question
        else:
            msgs.append({"role": "user", "content": question})
        extra = MORE if question == EXPLAIN_MORE else FOLLOW_UP
        text = _call(SYSTEM + "\n\n" + extra, msgs, ex["slug"])
        return (text, None) if text else (None, FAIL_MSG)
    except Exception:
        return None, FAIL_MSG


# ---------------------------------------------------------------- the bridge component

_JS = r"""
export default function (component) {
  const { data, setTriggerValue } = component;
  window.__taispAI = (req) => setTriggerValue("ask", req);
  const seen = (window.__taispAISeen ||= new Set());
  const r = data && data.reply;
  if (r && r.rid && !seen.has(r.rid)) {
    seen.add(r.rid);
    document.querySelectorAll("iframe").forEach((f) => {
      try { f.contentWindow.postMessage({ type: "taisp-ai", rid: r.rid, text: r.text, error: r.error }, "*"); } catch (e) {}
    });
  }
}
"""
_bridge = st.components.v2.component("taisp_ai_bridge", html="<span></span>", js=_JS)
KEY = "ai_bridge"


def _on_ask():
    try:
        req = st.session_state[KEY]["ask"]
    except (KeyError, TypeError):
        return
    if not isinstance(req, dict) or not req.get("rid"):
        return
    text, error = answer(req)
    st.session_state.ai_reply = {"rid": str(req["rid"])[:40], "text": text, "error": error}


@st.fragment
def _bridge_fragment():
    # A fragment: when the reader asks the AI, ONLY this hidden bridge re-runs, not the whole page. Before, every
    # question re-ran the whole exhibit page, which sat greyed out ("stale") while waiting for Claude's answer.
    _bridge(key=KEY, data={"reply": st.session_state.get("ai_reply")}, on_ask_change=_on_ask)


def bridge():
    """Draw the hidden bridge (once per exhibit page, before the exhibit frame)."""
    st.html("<style>.st-key-ai_bridge { display: none !important; }</style>")
    _bridge_fragment()
