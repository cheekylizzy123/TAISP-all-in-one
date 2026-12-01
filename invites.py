"""Open invites ("looking for teammates"): one JSON file per invite in data/invites/<id>.json.

{id, hack_slug ("other" allowed), who, major (CS|DSAI|AISC), year (Y1-Y4), have: [skill tags], need: [skill tags],
 spots (1-4), full, posted, poster_key_sha256, interested: [{name, telegram, message, time, seen}]}
Skill tags come from SKILLS (one shared list for "I bring", "Looking for" and the filter chips).

Privacy: `interested` (with Telegram usernames) and the key hash never leave this module except through
`for_poster()`, which callers only use after checking the poster key. Everything rendered for other
people goes through `public()`.
"""
import hashlib
import hmac
import json
import re
import secrets
from datetime import datetime

import datalock
from exhibits import ROOT

INV_DIR = ROOT / "data" / "invites"
DEMO_DIR = ROOT / "data" / "demo" / "invites"  # the saved "demo state" (admin: Save / Revert on Find teammates)
TELEGRAM_RE = re.compile(r"^[A-Za-z0-9_]{5,32}$")
SKILLS = ["ML/AI", "Data", "Backend", "Frontend", "Mobile", "Hardware/IoT", "Cybersecurity", "UI/UX Design", "Pitching"]
MAJORS = ["CS", "DSAI", "AISC"]
YEARS = ["Y1", "Y2", "Y3", "Y4"]

# Old free-text skills -> closest tag (first match wins).
_TAG_WORDS = [("ML/AI", r"\bml\b|machine|pytorch|tensorflow|\bai\b|llm|model|nlp|vision"),
              ("Data", r"data|sql|pandas|statistic|\br\b|gis|analytics|viz"),
              ("Backend", r"backend|back-end|api|fastapi|flask|django|server|python|node"),
              ("Frontend", r"front|react|vue|web|html|css|javascript|\bjs\b"),
              ("Mobile", r"mobile|android|ios|flutter|swift|kotlin"),
              ("Hardware/IoT", r"hardware|iot|arduino|esp32|raspberry|sensor|electronic"),
              ("Cybersecurity", r"secur|crypto|pentest"),
              ("UI/UX Design", r"design|ui|ux|figma"),
              ("Pitching", r"pitch|present|business|slides")]


def to_tags(value):
    """A list of SKILLS tags from a list or old comma-separated text (unknown words map to the closest tag)."""
    parts = value if isinstance(value, list) else re.split(r"[,;/]", value or "")
    out = []
    for raw in parts:
        s = str(raw).strip()
        tag = next((t for t in SKILLS if t.lower() == s.lower()), None)
        if tag is None and s:
            tag = next((t for t, rx in _TAG_WORDS if re.search(rx, s.lower())), None)
        if tag and tag not in out:
            out.append(tag)
    return out


def to_major(text):
    s = str(text or "")
    m = next((x for x in MAJORS if re.search(rf"\b{x}\b", s)), None)
    if m:
        return m
    low = s.lower()
    return "CS" if "computer" in low else "DSAI" if "data" in low else "AISC"


def to_year(text):
    m = re.search(r"[Yy](?:ear)?\s*([1-4])", str(text or ""))
    return f"Y{m.group(1)}" if m else ""


def normalise(inv):
    """Make an invite (possibly in the old free-text shape) use tags, a major and Y1-Y4."""
    inv = dict(inv)
    inv["have"], inv["need"] = to_tags(inv.get("have")), to_tags(inv.get("need"))
    if inv.get("major") not in MAJORS:
        inv["major"] = to_major(inv.get("major") or inv.get("year"))
    if inv.get("year") not in YEARS:
        inv["year"] = to_year(inv.get("year"))
    inv.pop("sample", None)
    return inv


def _hash(key):
    return hashlib.sha256(key.encode()).hexdigest()


def _path(inv_id):
    if not re.fullmatch(r"[a-z0-9]{6,24}", str(inv_id or "")):
        raise ValueError("bad invite id")
    return INV_DIR / f"{inv_id}.json"


def _load(inv_id):
    try:
        p = _path(inv_id)
    except ValueError:
        return None
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _save(inv):
    INV_DIR.mkdir(parents=True, exist_ok=True)
    with datalock.LOCK:
        datalock.write_json(_path(inv["id"]), inv)


def _all():
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(INV_DIR.glob("*.json"))]


def public(inv):
    """What anyone may see: no interested list, no Telegram usernames, no key hash."""
    out = {k: v for k, v in normalise(inv).items() if k not in ("interested", "poster_key_sha256")}
    out["n_interested"] = len(inv.get("interested", []))
    return out


def list_public(hack_slug=None):
    items = [public(i) for i in _all() if hack_slug in (None, i.get("hack_slug"))]
    return sorted(items, key=lambda i: i.get("posted", ""), reverse=True)


def open_count(hack_slug):
    return sum(1 for i in _all() if i.get("hack_slug") == hack_slug and not i.get("full"))




# ---------------------------------------------------------------- posting (poster key = edit key pattern)

def post(hack_slug, who, major, year, have, need, spots):
    """Create an invite. Returns (invite_id, poster_key); only the key's SHA-256 is stored.
    have/need: lists of SKILLS tags."""
    key = secrets.token_urlsafe(16)
    inv = {"id": secrets.token_hex(6), "hack_slug": hack_slug, "who": who, "major": major, "year": year,
           "have": to_tags(have), "need": to_tags(need),
           "spots": int(spots), "full": False, "posted": datetime.now().isoformat(timespec="minutes"),
           "poster_key_sha256": _hash(key), "interested": []}
    _save(inv)
    return inv["id"], key


def is_poster(inv_id, key):
    inv = _load(inv_id)
    return bool(inv and key) and hmac.compare_digest(_hash(key), inv.get("poster_key_sha256", ""))


def for_poster(inv_id, key):
    """The full invite (with interested people) for its poster only; None for anyone else."""
    return _load(inv_id) if is_poster(inv_id, key) else None


def set_full(inv_id, key, full=True):
    with datalock.LOCK:
        inv = for_poster(inv_id, key)
        if inv:
            inv["full"] = bool(full)
            _save(inv)
        return bool(inv)


def delete(inv_id, key):
    """Deletes the invite and, with it, every Telegram username that was shared with the poster."""
    if not is_poster(inv_id, key):
        return False
    _path(inv_id).unlink(missing_ok=True)
    return True


def unseen_count(poster_keys):
    """poster_keys: {invite_id: key}. Unseen interests across the invites this browser posted."""
    total = 0
    for inv_id, key in poster_keys.items():
        inv = for_poster(inv_id, key)
        if inv:
            total += sum(1 for p in inv.get("interested", []) if not p.get("seen"))
    return total


def mark_seen(inv_id, key):
    with datalock.LOCK:
        inv = for_poster(inv_id, key)
        if inv and any(not p.get("seen") for p in inv.get("interested", [])):
            for p in inv["interested"]:
                p["seen"] = True
            _save(inv)


# ---------------------------------------------------------------- "I'm interested"

def clean_telegram(username):
    """Strip a leading @. Returns (username, error)."""
    u = (username or "").strip().lstrip("@")
    if not TELEGRAM_RE.fullmatch(u):
        return u, "Telegram usernames are 5–32 characters: letters, numbers and underscores (you can leave out the @)."
    return u, None


def add_interest(inv_id, name, telegram, message=""):
    """Returns an error message, or None on success."""
    with datalock.LOCK:
        inv = _load(inv_id)
        if inv is None:
            return "This invite doesn't exist any more."
        if inv.get("full"):
            return "This team is already full."
        u, err = clean_telegram(telegram)
        if err:
            return err
        if not (name or "").strip():
            return "Add your name."
        if any(p.get("telegram", "").lower() == u.lower() for p in inv.get("interested", [])):
            return "You've already told this poster you're interested."
        inv.setdefault("interested", []).append({"name": name.strip()[:60], "telegram": u, "message": (message or "").strip()[:140],
                                                 "time": datetime.now().isoformat(timespec="minutes"), "seen": False})
        _save(inv)
        return None


# ---------------------------------------------------------------- demo state (admin only, for rehearsing the demo)

def demo_saved_at():
    """When the demo state was last saved (datetime), or None if there is none."""
    files = list(DEMO_DIR.glob("*.json")) if DEMO_DIR.is_dir() else []
    return datetime.fromtimestamp(max(f.stat().st_mtime for f in files)) if files else None


def save_demo():
    """Remember the current invites (incl. who is interested) as the demo state."""
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    for f in DEMO_DIR.glob("*.json"):
        f.unlink()
    for f in INV_DIR.glob("*.json"):
        (DEMO_DIR / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")


def revert_demo():
    """Put the invites back exactly as in the saved demo state: saved ones are rewritten (so "I'm interested"
    sends, Mark full and deletes made since are undone), invites posted since are moved to the Trash.
    Returns the ids of the demo invites."""
    import trash  # (avoids a circular import)
    saved = {f.stem: f for f in DEMO_DIR.glob("*.json")} if DEMO_DIR.is_dir() else {}
    if not saved:
        return []
    for f in INV_DIR.glob("*.json"):
        if f.stem not in saved:
            trash.trash_invite(f.stem)
    INV_DIR.mkdir(parents=True, exist_ok=True)
    for inv_id, f in saved.items():
        (INV_DIR / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
    return list(saved)
