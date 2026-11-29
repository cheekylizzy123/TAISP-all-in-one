"""Load, save and render exhibits. One JSON file per exhibit, no database."""
import base64
import hashlib
import hmac
import json
import mimetypes
import secrets
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXHIBITS_DIR = ROOT / "data" / "exhibits"
TEMPLATE = ROOT / "templates" / "exhibit.html"


def list_exhibits():
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(EXHIBITS_DIR.glob("*.json"))]


def load_exhibit(slug):
    path = EXHIBITS_DIR / f"{slug}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def save_exhibit(ex):
    EXHIBITS_DIR.mkdir(parents=True, exist_ok=True)
    path = EXHIBITS_DIR / f"{ex['slug']}.json"
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(ex, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)  # atomic, so a crash mid-write can't corrupt the exhibit


TAGS = ["Pro", "Con", "Question", "Idea"]


# ---- ownership: the owner holds a secret key; only its SHA-256 hash is stored in the JSON.

def _hash(key):
    return hashlib.sha256(key.encode()).hexdigest()


def set_owner_key(ex):
    """Give the exhibit a new owner key (replacing any old one). Returns the key; save the exhibit after."""
    key = secrets.token_urlsafe(16)
    ex["owner_key_sha256"] = _hash(key)
    return key


def is_owner(ex, key):
    stored = (ex or {}).get("owner_key_sha256")
    return bool(key and stored) and hmac.compare_digest(_hash(key), stored)



def add_comment(slug, version_id, hotspot_n, who, tag, text):
    """hotspot_n=None posts to the exhibit's general thread."""
    ex = load_exhibit(slug)
    comment = {"who": who, "tag": tag if tag in TAGS else "Question", "text": text,
               "time": datetime.now().isoformat(timespec="minutes")}
    if hotspot_n is None:
        ex.setdefault("comments", []).append(comment)
    else:
        version = next(v for v in ex["versions"] if v["id"] == version_id)
        hotspot = next(h for h in version["hotspots"] if h["n"] == hotspot_n)
        hotspot.setdefault("comments", []).append(comment)
    save_exhibit(ex)


def latest_version(ex):
    versions = ex.get("versions") or [{}]
    return versions[-1]


def screenshot_data_uri(rel_path):
    """The exhibit iframe can't read local files, so inline the image."""
    path = ROOT / rel_path if rel_path else None
    if not path or not path.is_file():
        return ""
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"


def _to_script_json(obj):
    # Escape "</" so exhibit text can never close the <script> tag early.
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def render_exhibit_html(ex, init=None):
    """init: optional {"version": id, "mode": "user"|"builder", "hotspot": n, "thread": "hotspot"|"general"}."""
    data = dict(ex)
    data.pop("owner_key_sha256", None)  # never send the key hash to the page
    data["versions"] = [dict(v, screenshot_src=screenshot_data_uri(v.get("screenshot", "")))
                        for v in ex.get("versions", [])]
    html = TEMPLATE.read_text(encoding="utf-8")
    return html.replace("__EXHIBIT_JSON__", _to_script_json(data)).replace("__INIT_JSON__", _to_script_json(init or {}))
