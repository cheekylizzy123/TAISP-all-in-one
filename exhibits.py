"""Load, save and render exhibits. One JSON file per exhibit, no database."""
import base64
import json
import mimetypes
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
    path = EXHIBITS_DIR / f"{ex['slug']}.json"
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(ex, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)  # atomic, so a crash mid-write can't corrupt the exhibit


def add_sticky(slug, who, hotspot, text):
    ex = load_exhibit(slug)
    ex.setdefault("sticky", []).append({"who": who, "hotspot": hotspot, "text": text})
    save_exhibit(ex)


def screenshot_data_uri(rel_path):
    """The component iframe can't read local files, so inline the image."""
    path = ROOT / rel_path if rel_path else None
    if not path or not path.exists():
        return ""
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"


def render_exhibit_html(ex):
    data = dict(ex, screenshot_src=screenshot_data_uri(ex.get("screenshot", "")))
    # Escape "</" so exhibit text can never close the <script> tag early.
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return TEMPLATE.read_text(encoding="utf-8").replace("__EXHIBIT_JSON__", payload)
