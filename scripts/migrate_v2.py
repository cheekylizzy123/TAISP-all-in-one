"""One-off migration to the v2 data shapes. Safe to run again (it only rewrites what's still old).

- exhibits: comment tags Pro / Con / Idea -> Feedback (only Feedback and Question remain); track "Hardware" -> "Hardware/IoT"
- opportunities: kind -> External unless "TAISP Event"; difficulty backfilled (Experienced) when missing
- invites: have/need -> skill tag lists, major -> CS/DSAI/AISC, year -> Y1-Y4

Run: .venv/bin/python scripts/migrate_v2.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import invites  # noqa: E402
import opportunities  # noqa: E402
from exhibits import EXHIBITS_DIR, comment_tag, norm_tracks  # noqa: E402


def _write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + ("\n" if path.parent.name == "opportunities" else ""), encoding="utf-8")


def _tags(thread):
    n = 0
    for c in thread or []:
        if c.get("tag") != comment_tag(c.get("tag")):
            c["tag"] = comment_tag(c.get("tag"))
            n += 1
    return n


changed = 0
for path in sorted(EXHIBITS_DIR.glob("*.json")):
    ex = json.loads(path.read_text(encoding="utf-8"))
    n = _tags(ex.get("comments"))
    if "tracks" in ex and norm_tracks(ex["tracks"]) != ex["tracks"]:
        ex["tracks"] = norm_tracks(ex["tracks"])
        n += 1
    for v in ex.get("versions", []):
        for h in v.get("hotspots", []):
            n += _tags(h.get("comments"))
    if n:
        _write(path, ex)
        changed += 1
        print(f"{path.name}: {n} change(s) (comment tags / tracks)")

for path in sorted(opportunities.OPP_DIR.glob("*.json")):
    o = json.loads(path.read_text(encoding="utf-8"))
    new = dict(o, kind=opportunities.kind(o), difficulty=opportunities.difficulty(o) or "Experienced")
    new.pop("sample", None)
    if new != o:
        _write(path, new)
        changed += 1
        print(f"{path.name}: type/difficulty")

for path in sorted(invites.INV_DIR.glob("*.json")):
    inv = json.loads(path.read_text(encoding="utf-8"))
    new = invites.normalise(inv)
    if new != inv:
        _write(path, new)
        changed += 1
        print(f"{path.name}: tags/major/year")

print(f"done, {changed} file(s) changed")
