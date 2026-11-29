"""Sanity-check every exhibit JSON: run .venv/bin/python scripts/check_exhibits.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from exhibits import ROOT, TRACKS, list_exhibits  # noqa: E402

problems = []
TYPES = {"app", "hardware", "backend"}
for ex in list_exhibits():
    kind = ex.get("type") or "app"
    threads = [("general", ex.get("comments", []))] + [(f"{v.get('id')} pin {h.get('n')}", h.get("comments", []))
                                                       for v in ex.get("versions", []) for h in v.get("hotspots", [])]
    for label, thread in threads:
        ids = [c.get("id") for c in thread]
        if None in ids or len(set(ids)) != len(ids):
            problems.append(f"{ex['slug']} {label}: every comment needs a unique id")
        for c in thread:
            if c.get("tag") not in ("Feedback", "Question"):
                problems.append(f"{ex['slug']} {label}: comment tag must be Feedback or Question (run scripts/migrate_v2.py)")
            if not isinstance(c.get("replies", []), list) or any("replies" in r for r in c.get("replies", [])):
                problems.append(f"{ex['slug']} {label}: replies must be a flat list (one level deep)")
    if "year" in ex and not isinstance(ex["year"], int):
        problems.append(f"{ex['slug']}: year must be an integer")
    bad_tracks = [t for t in ex.get("tracks", []) if t not in TRACKS]
    if bad_tracks:
        problems.append(f"{ex['slug']}: unknown tracks {bad_tracks}")
    if kind not in TYPES:
        problems.append(f"{ex['slug']}: unknown type {kind!r}")
    for v in ex.get("versions", []):
        where = f"{ex['slug']}/{v.get('id')}"
        if kind != "backend" and not (ROOT / (v.get("screenshot") or "")).is_file():
            problems.append(f"{where}: missing screenshot/photo {v.get('screenshot')}")
        node_ids = set()
        if kind == "backend":
            nodes = (v.get("diagram") or {}).get("nodes", [])
            node_ids = {n.get("id") for n in nodes}
            if len(nodes) < 2 or len(node_ids) != len(nodes):
                problems.append(f"{where}: diagram needs at least 2 boxes with unique ids")
            for a, b in (v.get("diagram") or {}).get("edges", []):
                if a not in node_ids or b not in node_ids:
                    problems.append(f"{where}: arrow {a} -> {b} points at a missing box")
        if v.get("wiring") and not (ROOT / v["wiring"]).is_file():
            problems.append(f"{where}: missing wiring image {v['wiring']}")
        kr = v.get("key_results") or ""
        if len(kr.split()) > 30:
            problems.append(f"{where}: key_results is {len(kr.split())} words (keep it to ~25)")
        for h in v.get("hotspots", []):
            start = int(h.get("start_line") or 1)
            end = start + len(h.get("code", "").split("\n")) - 1
            if "notes" in h:
                problems.append(f"{where} pin {h['n']}: old 'notes' field (now 'whys' / 'ai_comments')")
            if "ai_comments" in h:
                problems.append(f"{where} pin {h['n']}: retired field 'ai_comments'")
            ai = h.get("ai_explanation")
            if ai is not None and not (isinstance(ai, dict) and str(ai.get("text") or "").strip()):
                problems.append(f"{where} pin {h['n']}: ai_explanation must be {{text, code_sha1, model}}")
            for w in h.get("whys", []):
                if not str(w.get("question", "")).strip():
                    problems.append(f"{where} pin {h['n']}: WHY on line {w.get('line')} has no question")
                if w.get("source") not in (None, "builder", "commit"):
                    problems.append(f"{where} pin {h['n']}: WHY source must be builder, commit or null")
                if str(w.get("answer") or "").strip() and not w.get("who"):
                    problems.append(f"{where} pin {h['n']}: answered WHY on line {w.get('line')} has no 'who'")
                if w.get("source") == "commit" and not w.get("commit"):
                    problems.append(f"{where} pin {h['n']}: commit-sourced WHY needs a commit SHA")
            refs = list(h.get("highlight", [])) + [w["line"] for w in h.get("whys", [])]
            bad = [r for r in refs if not start <= r <= end]
            if bad:
                problems.append(f"{where} hotspot {h['n']}: lines {bad} outside {start}-{end}")
            ds = (h.get("part") or {}).get("datasheet") or ""
            if ds and not ds.startswith(("http://", "https://")):
                problems.append(f"{where} pin {h['n']}: datasheet must be an http(s) link")
            if kind == "backend" and h.get("node") not in node_ids:
                problems.append(f"{where} pin {h['n']}: node {h.get('node')!r} isn't a diagram box")
            if kind != "backend" and not (0 <= h.get("x", -1) <= 100 and 0 <= h.get("y", -1) <= 100):
                problems.append(f"{where} hotspot {h['n']}: x/y out of range")
print("\n".join(problems) or "all exhibits OK")
sys.exit(1 if problems else 0)
