# Claude Code prompt: new home page, Find teammates, "I'm interested"

Read CLAUDE.md first. Build in this order, run the app after each step, update CLAUDE.md (pages table, workflows, JSON shapes, known gaps) and commit after each step. Keep everything that already works unchanged. The Hall of Builds gallery stays as is; it just stops being the home page.

## 0. Palette for the new pages (Mix 4)
- Page `#f7f4ee`, cards `#ffffff` with border `#e4dccb`, ink `#2b2419`, muted text `#6b5f4e`
- Top bar `#2b6777` with white text (same teal as the Hall)
- Colour = meaning, shown as a 6px top band on each section or button:
  - **Rust `#b4532a`** = opportunity feed
  - **Amber `#e3b23c`** = teammates / invites (dark text `#2b2419` on amber, never white; amber text on white uses `#946500`)
  - **Teal `#2b6777`** = projects (Hackathon Submissions, Open Projects)
- Deadline chips: background `#f6e2c6`, text `#7a3d10`
- Fonts unchanged (Bricolage Grotesque / Inter / JetBrains Mono)

## 1. Routing
- `/` (no params) = **new home page**
- `?page=hall` = the existing gallery (Hackathon Submissions)
- `?page=open` = Open Projects (step 4)
- `?page=teammates` (optional `&hack=<slug>`) = Find teammates
- `?page=invite-inbox` = notifications for the invites this browser posted
- Existing routes (`?e=`, `?page=submit`, `?page=mine`) unchanged. Fix any links that assumed `/` is the gallery.

## 2. Home page (layout B: three doors on top, feed below)
- **Top row: three big link cards** with top bands:
  1. **Open Invites** (amber), "Scholars looking for teammates, by hackathon and skill →", opens `?page=teammates`
  2. **Hackathon Submissions** (teal), "Finished builds with code walkthroughs and versions →", opens `?page=hall`
  3. **Open Projects** (teal), "Still being built. Follow along or ask to join →", opens `?page=open`
- **Below: Opportunity feed** (rust band), shown as a 2-column card grid (1 column on narrow screens). Each card: type (HACKATHON / COMPETITION / TAISP EVENT), posted time, title, one-line details, "Closes <date>" chip, "<n> open invites", and an amber **Find teammates →** button opening `?page=teammates&hack=<slug>`.
- Header line: "From the TAISP opportunities Telegram channel · open ↗" (link to the channel URL from `.env` `TELEGRAM_CHANNEL_URL`; hide the link if not set).

## 3. Opportunity feed data
- Store opportunities in `data/opportunities/<slug>.json`: `{slug, kind, title, details, closes (YYYY-MM-DD), url, posted, source: "telegram"|"manual", telegram_post_url}`.
- **For the demo:** seed 4 opportunities by hand (clearly sample), sorted by closing date. Hide ones that have closed.
- **Telegram (optional, only if `TELEGRAM_BOT_TOKEN` is set):** a script `scripts/sync_telegram.py` that reads new posts the channel sent to our bot (the bot must be added to the channel as an admin by the channel owner), asks Claude (Haiku) to extract {kind, title, details, closes, url}, and writes them as `source: "telegram"` drafts that an admin approves before they show. Never scrape channels we don't own or have permission for. If no token is set, the feed just shows the JSON files.
- Each card links back to its original Telegram post when `telegram_post_url` is set.

## 4. Open Projects
- Reuse the gallery and exhibit page. Add `"status": "submitted" | "in_progress"` to exhibits (default `submitted`).
- `?page=hall` shows submitted, `?page=open` shows in_progress, with the same cards plus a small "Work in progress" chip.
- The submit flow gets a choice: "Submitted to a hackathon" (room required) or "Still building" (no room needed; group in-progress projects under one tab).
- The owner can switch status in Edit.

## 5. Find teammates page
- Filter chips: **Hackathon** (from the opportunities, plus "Other") and **Skill**. `&hack=<slug>` preselects the hackathon.
- **+ Post an open invite** form: hackathon (select), your name, year/course, "I bring" (skills), "Looking for" (skills/roles), spots open (1–4). All required, with no placeholder or preselected values (repo rule).
- Invites are stored in `data/invites/<id>.json`: `{id, hack_slug, who, year, have, need, spots, posted, poster_key_sha256, interested: []}`.
- Posting creates a **secret poster key** (same pattern as exhibit edit keys: only the SHA-256 is stored, the key goes in this browser's cookie, and the "Your submissions" page lists "Your invites"). Show the poster a private link once, so they can open their inbox on another device.
- Invite cards: who + year, hackathon chip, Brings, Looking for, spots left, posted time, **I'm interested** button. Full invites show "Team full" and hide the button. Posters can mark an invite full or delete it.

## 6. "I'm interested" flow
1. The user clicks **I'm interested**. A small form opens: **Your name**, **Your Telegram username**, optional **one-line message** ("I've done 2 Kaggle comps").
2. Validate the username: strip a leading `@`; must be 5–32 characters of letters, numbers and underscores. Show a friendly error otherwise.
3. **Consent line above the button:** "Your Telegram username will be shared only with the person who posted this invite." The user must tick it to send.
4. On send: append `{name, telegram, message, time, seen: false}` to the invite's `interested` list. Show "Sent! [Poster] will see your Telegram username and can message you." Stop the same browser sending twice to the same invite.
5. **The poster gets a ping on the website:**
    - In the top bar, a **bell with a count** of unseen interests across all invites this browser posted (checked through the poster keys in the cookie).
    - The bell opens `?page=invite-inbox`: per invite, the list of interested people with name, **@telegram as a link to `https://t.me/<username>`**, message and time. Opening the inbox marks them seen.
    - Interested users' Telegram usernames are **never** shown to anyone except the poster (strip them from every other page and from anything rendered to the browser).
6. Optional, only if `TELEGRAM_BOT_TOKEN` is set and the poster has started the bot: also send the poster a Telegram message. Otherwise the website bell is the only notification. **For the demo, the website bell is enough.**

## 7. Privacy and safety (show this in the pitch)
- Telegram usernames: stored only in the invite, visible only to the poster, deleted when the poster deletes the invite.
- A one-line notice on the Find teammates page: "We only share your Telegram username with the poster you choose."
- Escape all user text (as the exhibits already do). No HTML from users.

## 8. Tests
Add a section to TESTING.md covering: home doors and links, feed card → Find teammates with the hackathon preselected, posting an invite (required fields, poster key), I'm interested (username validation, consent required, no duplicates), the bell count and inbox (marks seen), usernames never visible to non-posters (check in a second browser), marking an invite full or deleting it, and Open Projects status switching.
