# TAISP All in One

**Hall of Builds**: every TAISP student project as an interactive exhibit: see what it does (User mode), see how it's built (Builder mode), discuss it, and build on it. The full spec, decisions and build order are in [CLAUDE.md](CLAUDE.md).

## Run it

Needs Python 3.12+.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env        # then fill in keys if you have them (optional)
.venv/bin/streamlit run app.py
```

Open http://localhost:8501. The terminal stays busy while the app runs; stop it with Ctrl+C.

## Where things are

| File | What it does |
|---|---|
| `app.py` | Router: `?e=<slug>` exhibit, `?page=submit` submit flow, `?page=mine` your submissions, else gallery |
| `gallery.py` | Rooms as tabs, exhibit cards |
| `exhibit_page.py` + `templates/exhibit.html` | The exhibit (version tabs, User/Builder modes, all in JS), discussion form, owner edit screen |
| `mine_page.py` + `ownership.py` | "Your submissions": exhibits this browser owns (keys kept in a cookie), View / Edit |
| `editor.py` | Shared editor (placard, pins: move/add/label/delete) for submit review and owner edits |
| `exhibits.py` | Load/save exhibit JSON, comments, render the template |
| `submit_page.py` | Submit form → agent log → review (drag pins, edit) → approve |
| `agent.py` | Repo agent (Claude + GitHub read-only tools), mock mode, cache, cost log |
| `github_repo.py` | Read-only GitHub API client (nothing from a repo is ever executed) |
| `data/exhibits/*.json` | One file per exhibit (shape in CLAUDE.md) |
| `data/mock/` | Recorded agent run + result + sample screenshot for mock mode / demo fallback |
| `scripts/owner_link.py` | Make a private edit link for one builder: `.venv/bin/python scripts/owner_link.py <slug> "Name"` |
| `scripts/check_exhibits.py` | Sanity check: line refs, pin ranges, screenshots |
| `scripts/make_placeholder.py` | Redraws the placeholder screenshots |

## Mock mode vs live agent

With no `ANTHROPIC_API_KEY` (or `USE_MOCK=true`), the submit flow replays a recorded run. To rehearse, upload `data/mock/screenshot.png` as the screenshot. To use the real agent, set `ANTHROPIC_API_KEY` and `USE_MOCK=false` in `.env`. Each live run costs a few Opus calls; the submit page shows total spend.

## State of play

Done: exhibit page (versions, two modes), discussion threads, gallery, submit flow with mock mode.
Not yet:
- live agent tested against the real API
- real screenshots, videos and names in the seed exhibits (currently placeholders)
- Study Wing / profile (only after everything else)
