"""Load, save and render exhibits. One JSON file per exhibit, no database."""
import base64
import functools
import hashlib
import hmac
import io
import json
import mimetypes
import re
import secrets
from datetime import datetime
from pathlib import Path

import datalock

ROOT = Path(__file__).resolve().parent
EXHIBITS_DIR = ROOT / "data" / "exhibits"
TEMPLATE = ROOT / "templates" / "exhibit.html"


def _read(path):
    ex = json.loads(path.read_text(encoding="utf-8"))
    if "tracks" in ex:
        ex["tracks"] = norm_tracks(ex["tracks"])
    return ex


def list_exhibits():
    return [_read(p) for p in sorted(EXHIBITS_DIR.glob("*.json"))]


def load_exhibit(slug):
    path = EXHIBITS_DIR / f"{slug}.json"
    if not path.exists():
        return None
    return _read(path)


def save_exhibit(ex):
    EXHIBITS_DIR.mkdir(parents=True, exist_ok=True)
    path = EXHIBITS_DIR / f"{ex['slug']}.json"
    with datalock.LOCK:
        datalock.write_json(path, ex)  # atomic + unique temp file, safe when several people save at once


TAGS = ["Feedback", "Question"]
OLD_TAGS = {"Pro": "Feedback", "Con": "Feedback", "Idea": "Feedback"}  # migrated by scripts/migrate_v2.py


def comment_tag(tag):
    """Feedback or Question (older comments may still say Pro / Con / Idea)."""
    return tag if tag in TAGS else OLD_TAGS.get(tag, "Feedback")
# One tag list for exhibits AND opportunities (gallery filter, editor, agent, feed chips).
TRACKS = ["AI/ML", "Data", "Cybersecurity", "Hardware/IoT", "Web/App", "Education", "Sustainability", "Health"]
TRACK_ALIASES = {"Hardware": "Hardware/IoT"}  # older files


def norm_tracks(tracks):
    """Known tags only, old names mapped, no duplicates, in the order given."""
    out = []
    for t in tracks or []:
        t = TRACK_ALIASES.get(t, t)
        if t in TRACKS and t not in out:
            out.append(t)
    return out


def exhibit_year(ex):
    """The exhibit's year (int); falls back to a 4-digit year in the room name."""
    if isinstance(ex.get("year"), int):
        return ex["year"]
    m = re.search(r"\b(20\d\d)\b", ex.get("room") or "")
    return int(m.group(1)) if m else None


# ---- ownership: each builder holds their own secret key; only SHA-256 hashes are stored.
#   ex["owner_keys"] = [{"who": "Alice", "sha256": "..."}]
#   (older exhibits may have a single "owner_key_sha256"; it still works.)

def _hash(key):
    return hashlib.sha256(key.encode()).hexdigest()


def add_owner_key(ex, who):
    """Create a new edit key for `who`, replacing that person's old key. Returns the key; save the exhibit after."""
    who = (who or "owner").strip() or "owner"
    key = secrets.token_urlsafe(16)
    entries = [e for e in ex.get("owner_keys", []) if e.get("who", "").lower() != who.lower()]
    entries.append({"who": who, "sha256": _hash(key)})
    ex["owner_keys"] = entries
    return key


def key_owner(ex, key):
    """Name of the builder this key belongs to, or None if it isn't a valid key for the exhibit."""
    if not (ex and key):
        return None
    h = _hash(key)
    for e in ex.get("owner_keys", []):
        if hmac.compare_digest(h, e.get("sha256", "")):
            return e.get("who") or "owner"
    legacy = ex.get("owner_key_sha256")
    if legacy and hmac.compare_digest(h, legacy):
        return "owner"
    return None


def is_owner(ex, key):
    return key_owner(ex, key) is not None


def pin_line_range(h):
    """(first, last) real line numbers covered by a pin's code excerpt."""
    start = int(h.get("start_line") or 1)
    return start, start + max(0, len((h.get("code") or "").split("\n")) - 1)


def _thread(ex, version_id, hotspot_n):
    if hotspot_n is None:
        return ex.setdefault("comments", [])
    version = next(v for v in ex["versions"] if v["id"] == version_id)
    hotspot = next(h for h in version["hotspots"] if h["n"] == hotspot_n)
    return hotspot.setdefault("comments", [])


def add_comment(slug, version_id, hotspot_n, who, tag, text):
    """hotspot_n=None posts to the exhibit's general thread."""
    with datalock.LOCK:
        ex = load_exhibit(slug)
        _thread(ex, version_id, hotspot_n).append({
            "id": secrets.token_hex(5), "who": who, "tag": comment_tag(tag), "text": text,
            "time": datetime.now().isoformat(timespec="minutes"), "replies": []})
        save_exhibit(ex)


def find_comment(ex, version_id, hotspot_n, comment_id):
    try:
        return next((c for c in _thread(ex, version_id, hotspot_n) if c.get("id") == comment_id), None)
    except StopIteration:
        return None


def add_reply(slug, version_id, hotspot_n, comment_id, who, text):
    """One level deep: replies always attach to the top-level comment. Returns False if it's gone."""
    with datalock.LOCK:
        ex = load_exhibit(slug)
        c = find_comment(ex, version_id, hotspot_n, comment_id)
        if c is None:
            return False
        c.setdefault("replies", []).append({"id": secrets.token_hex(5), "who": who, "text": text,
                                            "time": datetime.now().isoformat(timespec="minutes")})
        save_exhibit(ex)
        return True


def thread_count(comments):
    """Comments plus their replies."""
    return sum(1 + len(c.get("replies", [])) for c in comments or [])


def all_comment_times(ex):
    """Timestamps of every comment and reply on an exhibit (for 'new comments' counts)."""
    threads = [ex.get("comments", [])] + [h.get("comments", []) for v in ex.get("versions", []) for h in v.get("hotspots", [])]
    return [x.get("time", "") for t in threads for c in t for x in [c] + c.get("replies", [])]


def latest_version(ex):
    versions = ex.get("versions") or [{}]
    return versions[-1]


PAGE_IMAGE_WIDTH = 1600   # widest the exhibit ever shows a screenshot (Builder mode, sharp on retina screens)
CARD_IMAGE_WIDTH = 800    # gallery / Your submissions cards


@functools.lru_cache(maxsize=64)
def _shrunk(path_str, mtime_ns, max_w):
    """A smaller copy of an image: at most max_w pixels wide, saved as WebP. Returns (bytes, mime).

    Why: screenshots are sent inside the page, so a 600 KB PNG made the exhibit page ~850 KB and slow on phones.
    The file on disk is never changed. Cached by (path, modification time), so a replaced screenshot is never
    served stale. If anything goes wrong, the original file is used."""
    path = Path(path_str)
    original = path.read_bytes()
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    try:
        from PIL import Image
        with Image.open(path) as im:
            im.load()
            if im.width > max_w:  # keep the shape; pins are % positions, so they still line up
                im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
            if im.mode not in ("RGB", "RGBA"):
                im = im.convert("RGBA")
            out = io.BytesIO()
            im.save(out, "WEBP", quality=85, method=4)
        small = out.getvalue()
        if len(small) < len(original):  # only use it if it's actually smaller
            return small, "image/webp"
    except Exception:
        pass
    return original, mime


def page_image(rel_path, max_w=PAGE_IMAGE_WIDTH):
    """Bytes of a local image, shrunk for showing on a page (see _shrunk), or None if the file is missing."""
    path = ROOT / rel_path if rel_path else None
    if not path or not path.is_file():
        return None
    return _shrunk(str(path), path.stat().st_mtime_ns, max_w)[0]


def screenshot_data_uri(rel_path):
    """The exhibit iframe can't read local files, so inline the (shrunk) image."""
    path = ROOT / rel_path if rel_path else None
    if not path or not path.is_file():
        return ""
    data, mime = _shrunk(str(path), path.stat().st_mtime_ns, PAGE_IMAGE_WIDTH)
    return f"data:{mime};base64,{base64.b64encode(data).decode()}"


def image_size(rel_path):
    """[width, height] of a local image (so the page can reserve its space before it loads), or None."""
    path = ROOT / rel_path if rel_path else None
    if not path or not path.is_file():
        return None
    try:
        from PIL import Image
        with Image.open(path) as im:
            return [im.width, im.height]
    except Exception:
        return None


def _to_script_json(obj):
    # Escape "</" so exhibit text can never close the <script> tag early.
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def render_exhibit_html(ex, init=None, files=None):
    """init: optional {"version": id, "mode": "user"|"builder", "hotspot": n, "thread": "hotspot"|"general"}."""
    data = dict(ex)
    data.pop("owner_key_sha256", None)  # never send key hashes to the page
    data.pop("owner_keys", None)
    data["type"] = ex.get("type") or "app"
    # AI explanations reach the page through the chat bridge (ai_chat.py), never baked into the HTML: the HTML must
    # stay identical between reruns, or the frame would reload and lose the reader's place.
    strip_ai = lambda v: dict(v, hotspots=[{k: x for k, x in h.items() if k != "ai_explanation"} for h in v.get("hotspots", [])])
    data["versions"] = [dict(strip_ai(v), screenshot_src=screenshot_data_uri(v.get("screenshot") or ""),
                             wiring_src=screenshot_data_uri(v.get("wiring") or ""),
                             screenshot_wh=image_size(v.get("screenshot") or ""), wiring_wh=image_size(v.get("wiring") or ""),
                             files=(files or {}).get(v["id"], {}))
                        for v in ex.get("versions", [])]
    html = TEMPLATE.read_text(encoding="utf-8")
    return html.replace("__EXHIBIT_JSON__", _to_script_json(data)).replace("__INIT_JSON__", _to_script_json(init or {}))
