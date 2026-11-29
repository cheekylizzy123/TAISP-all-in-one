"""Open invites ("looking for teammates"): one JSON file per invite in data/invites/<id>.json.

{id, hack_slug ("other" allowed), who, year, have, need, spots (1-4), full, posted, poster_key_sha256,
 interested: [{name, telegram, message, time, seen}]}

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

from exhibits import ROOT

INV_DIR = ROOT / "data" / "invites"
TELEGRAM_RE = re.compile(r"^[A-Za-z0-9_]{5,32}$")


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
    p = _path(inv["id"])
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(inv, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)


def _all():
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(INV_DIR.glob("*.json"))]


def public(inv):
    """What anyone may see: no interested list, no Telegram usernames, no key hash."""
    out = {k: v for k, v in inv.items() if k not in ("interested", "poster_key_sha256")}
    out["n_interested"] = len(inv.get("interested", []))
    return out


def list_public(hack_slug=None):
    items = [public(i) for i in _all() if hack_slug in (None, i.get("hack_slug"))]
    return sorted(items, key=lambda i: i.get("posted", ""), reverse=True)


def open_count(hack_slug):
    return sum(1 for i in _all() if i.get("hack_slug") == hack_slug and not i.get("full"))


def skills(text):
    return [s.strip() for s in re.split(r"[,;/]", text or "") if s.strip()]


# ---------------------------------------------------------------- posting (poster key = edit key pattern)

def post(hack_slug, who, year, have, need, spots):
    """Create an invite. Returns (invite_id, poster_key); only the key's SHA-256 is stored."""
    key = secrets.token_urlsafe(16)
    inv = {"id": secrets.token_hex(6), "hack_slug": hack_slug, "who": who, "year": year, "have": have, "need": need,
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
