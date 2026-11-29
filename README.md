# TAISP Archives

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
| `app.py` | Router + the top bar on every page: `/` home, `?page=hall` Hackathon Wins, `?page=teammates`, `?page=invite-inbox`, `?page=open`, `?e=<slug>` exhibit, `?page=submit`, `?page=mine` |
| `home_page.py` + `robot.py` | Home: opportunity feed, Your activity (with the robot mascot), doors |
| `teammates_page.py` + `invites.py` + `inbox_page.py` | Find teammates: invites, "I'm interested", the poster's inbox |
| `opportunities.py` + `admin_page.py` | Opportunity feed data (types, difficulty, tracks); admin "Add to feed" form (`?page=admin`) |
| `admin.py` + `trash.py` + `trash_page.py` | Admin mode (needs `ADMIN_KEY`): delete listings into `data/trash/`, Trash page with Restore |
| `gallery.py` | Hackathon Wins: search, Year/Track filters, exhibit cards |
| `exhibit_page.py` + `templates/exhibit.html` | The exhibit (User/Builder modes, code panel, project map; all in JS), discussion form, owner edit screen |
| `ai_chat.py` | Builder mode AI chat: explains the selected pin's code (Claude Haiku), follow-up questions |
| `mine_page.py` + `ownership.py` | "Your submissions": exhibits this browser owns (keys kept in a cookie), View / Edit |
| `editor.py` + `pin_editor.py` | Shared editor (pins with drag, WHY answers, placard, builders) for submit review and owner edits |
| `exhibits.py` | Load/save exhibit JSON, comments, render the template |
| `submit_page.py` | Submit form → public repo check → agent log → review → publish |
| `agent.py` + `github_repo.py` + `code_files.py` | Repo agent (Claude + read-only GitHub tools), mock mode, cache, cost log. Nothing from a repo is ever executed |
| `data/exhibits/*.json` | One file per exhibit (shape in CLAUDE.md) |
| `data/opportunities/`, `data/invites/` | Opportunity feed and open invites |
| `data/mock/` | Recorded agent runs + results + screenshots for mock mode / demo fallback |
| `scripts/check_exhibits.py` | Sanity check: line refs, pin ranges, screenshots, comment tags |
| `scripts/make_screenshots.py` | Redraws the demo screenshots |
| `scripts/migrate_v2.py` | One-off migration of older data files (comment tags, invite tags, opportunity difficulty) |

Seed content is fictional demo data.

## Mock mode vs live agent

With no `ANTHROPIC_API_KEY` (or `USE_MOCK=true`), the submit flow replays a recorded run and the AI chat shows canned explanations. To rehearse, upload `data/mock/screenshot.png` as the screenshot. To use the real agent and AI chat, set `ANTHROPIC_API_KEY` and `USE_MOCK=false` in `.env`. The review screen shows what each submission cost.

## State of play

See "Known gaps" in [CLAUDE.md](CLAUDE.md). Biggest ones: the live agent and AI chat haven't been run against the real API yet, there's no real login (ownership is per browser), and the seed screenshots are drawings.
