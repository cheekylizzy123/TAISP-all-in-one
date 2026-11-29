"""Opportunity feed: one JSON file per opportunity in data/opportunities/<slug>.json.

{slug, kind: "External"|"TAISP Event", title, details, closes: "YYYY-MM-DD", url, posted (ISO),
 source: "manual"|"telegram", telegram_post_url, sample: bool}
"""
import json
from datetime import date, datetime

from exhibits import ROOT

OPP_DIR = ROOT / "data" / "opportunities"
KINDS = ["External", "TAISP Event"]


def kind(o):
    """Only two types: TAISP Event, or External for everything else (older files may say HACKATHON etc.)."""
    return "TAISP Event" if str(o.get("kind", "")).strip().lower() == "taisp event" else "External"


def _closes(o):
    try:
        return date.fromisoformat(o.get("closes", ""))
    except ValueError:
        return None


def list_all():
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(OPP_DIR.glob("*.json"))]


def list_open(today=None):
    """Not yet closed, soonest closing first (no closing date = last)."""
    today = today or date.today()
    items = [o for o in list_all() if (_closes(o) is None or _closes(o) >= today)]
    return sorted(items, key=lambda o: (_closes(o) is None, _closes(o) or date.max, o.get("title", "")))


def get(slug):
    return next((o for o in list_all() if o.get("slug") == slug), None)


def closes_label(o):
    d = _closes(o)
    return d.strftime("%-d %b") if d else ""


def closes_parts(o):
    """("12", "DEC") for the card's date block; ("–", "") if there's no date."""
    d = _closes(o)
    return (str(d.day), d.strftime("%b").upper()) if d else ("–", "")


def ago(iso, now=None):
    """'3 days ago' style label for an ISO timestamp."""
    try:
        t = datetime.fromisoformat(iso)
    except (TypeError, ValueError):
        return ""
    secs = ((now or datetime.now()) - t).total_seconds()
    for unit, n in (("day", 86400), ("hour", 3600), ("minute", 60)):
        if secs >= n:
            k = int(secs // n)
            return f"{k} {unit}{'s' if k != 1 else ''} ago"
    return "just now"
