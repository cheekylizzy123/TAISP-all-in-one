"""Sanity-check every exhibit JSON: run .venv/bin/python scripts/check_exhibits.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from exhibits import ROOT, list_exhibits  # noqa: E402

problems = []
TYPES = {"app", "hardware", "backend"}
for ex in list_exhibits():
    kind = ex.get("type") or "app"
    if kind not in TYPES:
        problems.append(f"{ex['slug']}: unknown type {kind!r}")
    for v in ex.get("versions", []):
        where = f"{ex['slug']}/{v.get('id')}"
        if kind != "backend" and not (ROOT / (v.get("screenshot") or "")).is_file():
            problems.append(f"{where}: missing screenshot/photo {v.get('screenshot')}")
        if v.get("wiring") and not (ROOT / v["wiring"]).is_file():
            problems.append(f"{where}: missing wiring image {v['wiring']}")
        kr = v.get("key_results") or ""
        if len(kr.split()) > 30:
            problems.append(f"{where}: key_results is {len(kr.split())} words (keep it to ~25)")
        for h in v.get("hotspots", []):
            start = int(h.get("start_line") or 1)
            end = start + len(h.get("code", "").split("\n")) - 1
            refs = list(h.get("highlight", [])) + [n["line"] for n in h.get("notes", [])]
            bad = [r for r in refs if not start <= r <= end]
            if bad:
                problems.append(f"{where} hotspot {h['n']}: lines {bad} outside {start}-{end}")
            ds = (h.get("part") or {}).get("datasheet") or ""
            if ds and not ds.startswith(("http://", "https://")):
                problems.append(f"{where} pin {h['n']}: datasheet must be an http(s) link")
            if kind != "backend" and not (0 <= h.get("x", -1) <= 100 and 0 <= h.get("y", -1) <= 100):
                problems.append(f"{where} hotspot {h['n']}: x/y out of range")
print("\n".join(problems) or "all exhibits OK")
sys.exit(1 if problems else 0)
