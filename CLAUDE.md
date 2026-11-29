# TAISP Hall: Hall of Builds (hackathon MVP)

## What we're building
A web app for NTU Turing AI Scholars (TAISP). Every student project is shown as an interactive "exhibit" so juniors can learn from past builds.
- **Gallery:** rooms (tabs) by hackathon theme. Each exhibit is a card: screenshot, title, award, stack. Click to open (`?e=<slug>`).
- **Exhibit page (the core demo):**
  - **Version tabs** at the top (e.g. "v1 · Mini Hack", "v2 · Sem 2", "Fork: Deadline Radar"). Each version has its own video link, slides, screenshot, pins, commit SHA, "what changed" and learning pointer. Switching tabs swaps all of it. A banner under the tabs shows what changed (hidden when empty). With only one version there are no tabs. The commit isn't shown up top; in Builder mode the code panel links "View on GitHub" to the file at that commit and lines.
  - **Two modes, two layouts:**
    - **User mode = "what it does".** Main: the screenshot with the current step's pin spotlighted, right next to the walkthrough step card ("Step 2 of 4", title, plain-English `user_text`, Next/Back). One step = one pin. No embedded video. Bottom: builders (contact only if opted in), "Build on this", optional slides link.
    - **Builder mode = "how it's built".** Main: screenshot with numbered pins + comment counts. Side: code panel for the selected pin (file path, line numbers from `start_line`, highlighted lines, senior notes between lines labelled "SENIOR NOTE · name · title", and the pin's "AI EXPLANATION"). Bottom: discussion thread for the selected pin.
  - **Placard** (both modes): problem, how it works, stack, the current version's **learning pointer**, unfinished business, and the demo **video as a link** next to unfinished business.
  - **Discussion:** one thread per pin plus one general thread. Each comment: author, tag (Pro / Con / Question / Idea), text, time. Posted from a Streamlit form under the exhibit, saved in the exhibit JSON. Nothing in the form is preselected; thread, name, tag and text are all required. Seeds carry placeholder mock discussion.
  - Bottom of the page: a small **"Built on by"** row of links. (The old version roadmap is gone; versions are tabs now.)
- **Naming:** the UI says **pins** everywhere. The JSON key is still `hotspots` (renaming it would touch every file for no user-visible gain).
- **Ownership:** the submit form lists the builders (submitter first). On publish, **each builder gets their own private edit link** (`?e=<slug>&key=<secret>`), shown once with copy buttons. Only SHA-256 hashes are stored (`owner_keys: [{who, sha256}]`; older exhibits may have a single `owner_key_sha256`, still honoured) and they're never sent to the page. In the edit screen, **Team edit links** makes a new link for any builder (their old one stops working). With a valid key the exhibit shows "Edit this exhibit" (`exhibit_page.edit_screen`, sharing `editor.py` with the submit review): edit placard, learning pointer, video link, pins (move, add, label, delete), screenshot. `scripts/owner_link.py <slug>` makes/replaces the link for existing exhibits.
- **Your submissions** (`?page=mine`, button top-right of the gallery): every exhibit this browser holds a valid key for, with View / Edit. Keys live in the session and in a `hall_keys` cookie (1 year), written by `ownership.sync()` from a 1px iframe because Python can only read cookies. On another device, paste the edit link on that page.
- **Forms have no default inputs:** no placeholders, no preselected options. Fields only start filled when they hold the agent's draft or the exhibit's saved content.
- **Submit flow = repo agent:** see below.
- **Last, only after everything else works:** Study Wing (module page + question thread + "this helped" button) and a profile with a "helped" count.

Deadline: product done by **Mon 30 Nov 12:30**, then a 5-min live demo.

## Stack and rules
- Python (venv in `.venv`), Streamlit, `anthropic`, `requests`, `python-dotenv`, `streamlit-image-coordinates`.
- **No database:** one JSON file per exhibit in `data/exhibits/<slug>.json`, screenshots in `data/screenshots/`.
- `app.py` routes by query param: `?e=<slug>` exhibit, `?page=submit` submit flow, `?page=mine` your submissions, otherwise the gallery.
- The exhibit view is ONE self-contained HTML/CSS/JS template (`templates/exhibit.html`) rendered with `st.iframe`. Version tabs, mode toggle, steps, hotspot clicks and code switching run in JS (no Streamlit rerun). Streamlit handles forms only.
- Exhibit content goes into the template as escaped JSON data, never as raw HTML. Links must be `http(s)`.
- Streamlit's iframe sandbox blocks `target="_top"` links. Internal links in the template use `data-nav` and navigate through a function created in the parent page (`navTop`).
- Hotspot `x`/`y` are **percentages** of the screenshot's size.
- **Never execute code from submitted repos.** Only read text via the GitHub API.
- Keep it simple and demo-safe. Prefer working over clever. Commit after each working block.

## Repo agent (submit flow)
- **Inputs:** GitHub URL, video URL, one screenshot, "I own or wrote this" checkbox. Nothing else required.
- **Agent:** Claude (`claude-opus-5-5`, manual tool loop in `agent.py`) with tools `list_files(path)` and `read_file(path)` over the GitHub API (`github_repo.py`, read-only, max 8 reads; after that `tool_choice` is `none`). Returns JSON (structured outputs): placard, stack, and 3–4 hotspots (`label`, `user_text`, `file`, `start_line`/`end_line`, `highlight`, `ai_explanation`).
- **The model never writes the code excerpt.** It names `file` + line range; `_finish_draft` cuts the excerpt from the real file, so exhibit code can't be invented.
- Server-side refusal fallback is on (`fallbacks: "default"`).
- **Pin placement:** send the screenshot + hotspot labels to Claude (vision) to suggest `x`/`y` percentages. The builder fixes pins by dragging them (or pick a pin + click) on the screenshot (`streamlit-image-coordinates`, `click_and_drag=True`).
- The agent's steps stream live in the UI ("Reading README...", "Reading core/answer.py...").
- **Mock mode** (default while there's no key): replays `data/mock/agent_log.json` with realistic delays and loads `data/mock/result.json` (sample screenshot to upload when rehearsing: `data/mock/screenshot.png`). `USE_MOCK` in `.env`; the real agent runs only when `ANTHROPIC_API_KEY` is set and `USE_MOCK=false`.
- The key comes from `.env` only. Results are cached (per repo, and in the exhibit JSON). Token usage is logged to `data/usage.jsonl` for the cost counter.
- **Review screen** (edit placard + learning pointer, pins: move, add your own, label, delete) → **Approve** saves the JSON, shows the owner's edit link, and opens the new exhibit.

## Exhibit JSON shape
```json
{
  "slug": "senior-memory", "title": "Senior Memory", "room": "Mini Hack Nov 2026",
  "award": "1st place", "repo": "https://github.com/...",
  "placard": {"problem": "", "how": "", "stack": [], "unfinished": []},
  "builders": [{"name": "", "contact": "", "show": false}],
  "built_on": {"slug": "", "title": ""},
  "built_on_by": [{"title": "", "slug": "", "url": ""}],
  "comments": [{"who": "", "tag": "Question", "text": "", "time": "2026-11-29T10:00"}],
  "versions": [{
    "id": "v1", "label": "v1 · Mini Hack", "video": "https://youtu.be/...", "slides": "",
    "screenshot": "data/screenshots/senior-memory-v1.png", "commit": "a1b2c3d",
    "what_changed": "", "lesson": "",
    "hotspots": [{
      "n": 1, "label": "", "x": 22, "y": 80, "timestamp": 35, "user_text": "",
      "file": "app.py", "code": "", "start_line": 12, "highlight": [14, 15], "ai_explanation": "",
      "notes": [{"line": 15, "who": "", "title": "", "text": ""}],
      "comments": [{"who": "", "tag": "Pro", "text": "", "time": ""}]
    }]
  }]
}
```
- `comments` at the top level is the general thread; each pin (`hotspots[]` entry) has its own.
- `highlight` and note `line` are real file line numbers (the code excerpt starts at `start_line`).
- `timestamp` is seconds into the version's video (optional). `built_on` is optional.

## Look
- Page `#f2f2f2`, cards `#ffffff`
- Primary `#2b6777` (white text is fine on it)
- Soft `#c8d8e4` for tags, borders and selected tabs
- Accent `#52ab98` for the selected pin and success states. Always dark text `#0f2f36` on it, never white.
- Code panel `#1e3f47`
- Fonts: Bricolage Grotesque (headings), Inter (body), JetBrains Mono (labels and code)
- Senior notes are cards between code lines with a mono label "SENIOR NOTE · [name] · [fun title]"; AI explanations are labelled "AI EXPLANATION"
- Pins are numbered circles; the selected one is accent green

## Build order
1. ✅ Seed exhibit + exhibit page (first version)
2. ✅ New palette + JSON shape + version tabs + two modes, on the seed exhibit
3. ✅ Discussion threads (replace sticky notes)
4. ✅ Gallery + seeds: one exhibit with 2 versions + 2 simpler exhibits
5. ✅ Submit flow = repo agent, with mock mode (live path untested until the API key is set)
6. Only then: Study Wing, profile

Checks: `.venv/bin/python scripts/check_exhibits.py` (line refs, pins, screenshots).

## Live demo
Submit a prepared repo → show the agent log streaming → drag-fix one pin → approve → the new exhibit opens.
- Run it in mock mode unless the real agent has been tested on the demo repo that morning.
- Keep the cached fallback result (`data/mock/`) in place: if Wi-Fi or the API fails, the real agent falls back to it.
