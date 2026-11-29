# Manual test checklist

Run the app (`.venv/bin/streamlit run app.py`; restart it after pulling new code) and work through the sections that touch what you changed. Mock mode (`USE_MOCK=true`, the default without an API key) is enough for everything except the live-agent checks. For ownership/privacy checks, use a second browser or a private window as "someone else". Automated sanity check for data: `.venv/bin/python scripts/check_exhibits.py`.

## 1. Home page
- [ ] `/` shows the same top bar as every other page (logo, TAISP Archives, nav, Submit a build, bell, Account + avatar). No "Everything TAISP" hero.
- [ ] Right column: **Your activity** with the robot (~80px) at the top-right of the card; clicking the robot cycles BEEP BOOP → TRUST THE PROCESS → TAKE A BREAK → THE ADVENTURE STARTS NOW! without reloading; Tab + Enter works; "reduce motion" stops the animation.
- [ ] Your activity has two rows (Invites, Comments); rows with 0 are greyed out and not clickable; non-zero rows open the inbox / Your submissions.
- [ ] Then the doors: Open Invites (peach), Hackathon Wins (purple), Open Projects (white, Coming soon); each opens its page and presses down on click.
- [ ] On a narrow window the two columns stack.

## 2. Opportunity feed
- [ ] Cards are sorted by closing date; closed ones are hidden.
- [ ] Each card: date block (CLOSES / day / MON), type (External or TAISP Event), difficulty badge (1/2/3 bars: Beginner-friendly green, Experienced orange, Advanced maroon), posted time, title, details, "<n> open invites", "Find teammates →" (filtered to that opportunity).
- [ ] "Open in Telegram ↗" appears only when the opportunity has a post link.
- [ ] **Admin:** with `ADMIN_KEY` set in `.env`, `?page=admin` asks for the key, then "Add to feed" needs type, difficulty, title, details and closing date; the new card appears on Home. Without `ADMIN_KEY` the page says it's off.

## 3. Hackathon Wins (gallery)
- [ ] `?page=hall` shows one card grid (no room tabs); each card shows the hackathon name + year.
- [ ] Search matches title, problem, how it works, stack, builder names and hackathon name (press Enter).
- [ ] Year and Track chips: several in one row = any of them; both rows = must match both. Clear resets everything.

## 4. Exhibit: User mode
- [ ] Placard on top, then screenshot next to the walkthrough; Back/Next and arrow keys step through pins.
- [ ] No video: visitors see no video cell; owners see "＋ Add a demo video".
- [ ] Key results (if set) appear in brackets after "How it works", with a "source" link.

## 5. Exhibit: Builder mode
- [ ] Screenshot with pins on the left, the code panel (whole file or stitched excerpts) on the right.
- [ ] Clicking a pin (screenshot, list, gutter badge, diagram box) switches file, scrolls to its lines and highlights them.
- [ ] Answered WHY cards show "WHY · answered by <name>" between code lines; no AI explanations or AI comments anywhere.
- [ ] Big files (> ~1500 lines): 200 lines around each pin + "Load full file".

## 6. Project map and back navigation
- [ ] Versions switch in place; the current one is highlighted.
- [ ] Parent ("Built on") and branch nodes open their exhibit; the new page shows "← Back to <title>".
- [ ] The "Built on X" chip links back to the parent.

## 6b. Scrolling
- [ ] Opening an exhibit lands at the top; if you start scrolling straight away, the page is never pulled back up.
- [ ] Clicking a pin in Builder mode scrolls only the code panel, never the page; scrolling to the end of the code panel doesn't scroll the page.
- [ ] Clicking another version in the Project map switches it and scrolls the page up to the screenshot.
- [ ] Nothing jumps while the screenshot loads.

## 7. GitHub links
- [ ] "GitHub repo ↗" next to the title opens the current version's repo in a new tab (hidden without a repo).
- [ ] The bottom "Build on this · open the GitHub repo ↗" card opens the same repo in a new tab; without a repo it says so.

## 8. Discussion and replies
- [ ] Posting needs thread, name, tag and text; afterwards the exhibit reopens in Builder mode on that thread.
- [ ] "Reply" under a comment (or under a reply) opens the reply form with the comment quoted; the reply appears indented under the comment.
- [ ] Counts (pin badges, thread tabs, Your submissions) include replies.
- [ ] Text like `<script>` shows as plain text.

## 9. Ask about a decision
- [ ] An unanswered WHY (older exhibits) shows "Ask in the discussion →", which opens a prefilled question for that pin's thread.

## 10. Submit: form and agent
- [ ] Project type must be picked first; the form changes for App / Hardware / Backend.
- [ ] No "API spend so far" line at the top of the submit page.
- [ ] Mock mode: the agent log streams; on the review screen the **Agent log** expander shows "Cost of this submission: $0.0000 (mock mode: no API calls)".

## 11. Submit: review and pin editor
- [ ] Image with pins on the left (stays in view while scrolling), pin list + selected pin's fields on the right.
- [ ] Dragging a pin is smooth and it stays where you drop it; clicking empty space moves the selected pin; arrow keys nudge it.
- [ ] Switching pins keeps edits made to other pins.
- [ ] **Explain your decisions** sits under the pins: orange "Action needed" panel with "0 of N answered"; each open WHY has an orange outline; answering one turns it calm with ✓ and updates the count; all answered → the panel turns white.
- [ ] The publish button reads "Answer N more WHYs to publish" (N counts down as you answer) and is still clickable: clicking it doesn't publish, scrolls to the first open WHY, outlines it red and shows "Answer this to publish."
- [ ] With every WHY answered or removed, the button reads "Approve and publish →" and publishes. "Use this" fills a commit suggestion; "Not a real decision: remove" removes the WHY.

## 12. Publish and ownership
- [ ] After publishing, the exhibit opens with a simple "Published!" message; no keys or links are shown anywhere.
- [ ] The same browser sees "Edit this exhibit" and the exhibit under Your submissions; a second browser doesn't.

## 13. Edit an exhibit
- [ ] Edit screen uses the same two-column pin editor; Save keeps comments posted meanwhile.

## 14. Your submissions
- [ ] Lists this browser's exhibits with View / Edit, plus "Your invites"; no link buttons or paste box.

## 15. Find teammates
- [ ] No hackathon filter bar, no "No idea what you're doing?" banner, no page-level "We only share your Telegram username…" line.
- [ ] From a feed card: only that opportunity's invites, with "Showing invites for <name> · Show all".
- [ ] Skill chips (ML/AI … Pitching) and Difficulty chips filter the cards.
- [ ] Cards show "Name · Y2 CS", the opportunity chip + difficulty badge, and Brings / Looking for as tag chips.
- [ ] "＋ Post an open invite": hackathon dropdown (open opportunities only), name, major (only CS / DSAI / AISC), year (Y1–Y4), I bring and Looking for as tag pickers (at least one each), spots 1–4; all required.

## 16. "I'm interested"
- [ ] The form has name, Telegram username and an optional message, and **no checkbox**.
- [ ] The notice line "Your Telegram username will be shared only with the person who posted this invite." shows directly above Send.
- [ ] Usernames are validated (a leading @ is fine; 5–32 letters, numbers, underscores); bad ones show a friendly error.
- [ ] After sending: "Sent! …", the button becomes "Sent ✓"; the same browser can't send again, and the same username can't be sent twice.
- [ ] Full invites show "Team full" and no button.

## 17. Bell and invite inbox
- [ ] The poster's bell shows the number of unseen interests; the inbox lists them with @telegram links to t.me and marks them seen.
- [ ] Mark full / Reopen and two-step Delete work; deleting removes the shared usernames too.

## 18. Privacy
- [ ] In a second browser, no Telegram username appears on Find teammates, home or anywhere else.

## 19. Hardware and backend exhibits
- [ ] Hardware: Photo/Wiring switch, part cards, parts list, "No code for this part".
- [ ] Backend: diagram instead of a screenshot; clicking a box selects its pin; Example box in User mode.

## 20. Public repo check, time limits and README fallback
Needs internet (the check is one unauthenticated GitHub call). Works in mock mode too.
- [ ] **Private repo:** submit with a repo you've set to private → the agent does **not** run; the message "We can't see this repo. It's probably private. Make it public on GitHub (Settings → General → Danger Zone → Change repository visibility → Public), then click Check again." shows, with "Open the repo's settings on GitHub ↗" (opens `https://github.com/<owner>/<repo>/settings`).
- [ ] **Check again:** while still private it says "Still can't see it…"; make the repo public on GitHub, click **Check again** → the agent runs and the review screen opens with your inputs (screenshot, video, type) kept.
- [ ] **Nonexistent repo** (e.g. `https://github.com/octocat/this-repo-does-not-exist-xyz`) → same message and buttons; the agent doesn't run.
- [ ] **Malformed URL** (e.g. `github.com/octocat` or a GitLab link) → "That doesn't look like a GitHub repo link (github.com/owner/repo)."
- [ ] **Change the repo link** goes back to the form.
- [ ] **README fallback:** from the blocked screen, upload a README (.md/.txt) → **Draft from the README** → review screen with pins that have no code excerpts.
- [ ] **Time limit (live agent only):** a run can never take more than ~2 minutes; if it does, you see "The agent took too long. Try again, or upload your README instead." with **Try again** and the README upload.

## 21. Checkboxes
- [ ] Every checkbox (submit "I own or wrote this", builders' "Show contact") is a 22px box with a 2px dark border, white when empty, purple with a white tick when checked.
- [ ] Clicking the label text toggles it; Tab shows an orange focus ring; Space toggles it.

## 22. Full demo run (before presenting)
Fresh browser window, mock mode.
- [ ] Home → robot click → step 03 → Hackathon Wins → Senior Memory → User mode steps → Project map v1 → v2.
- [ ] Builder mode → pin 2 → WHY cards → a comment → Reply.
- [ ] Submit (public repo + `data/mock/screenshot.png`) → agent log → drag a pin → "Answer 3 more WHYs to publish" jumps to the first WHY → answer all → room, year, builder → publish → "Published!" → Your submissions shows it with View / Edit.
- [ ] Lecture Lens → Project map → Deadline Radar → "← Back to Lecture Lens".
- [ ] Delete the test exhibit afterwards (`data/exhibits/<slug>.json` + its screenshot) if it shouldn't stay.
