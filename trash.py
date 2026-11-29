"""Admin delete = move to data/trash/ (never erase), and restore from there.

Each deleted item gets its own folder data/trash/<kind>/<YYYYmmdd-HHMMSS>__<name>/ with
- the moved files (an exhibit's JSON and its screenshots, an invite's or opportunity's JSON), and
- manifest.json: {kind, title, deleted_at, files: [[name in folder, original repo-relative path]], extra}.
Comments and replies live inside an exhibit's JSON, so their manifest keeps the removed data (extra.data) and where
it was (slug, version, pin, comment id, index) so it can be put back.

Deleting an exhibit also fixes links: it's removed from other projects' built_on_by lists, and projects built on it
keep a "Built on (deleted project)" chip without a link (built_on.deleted = true). Restore undoes both.
"""
import json
import re
import shutil
from datetime import datetime

from exhibits import EXHIBITS_DIR, ROOT, _thread, list_exhibits, load_exhibit, save_exhibit
from invites import INV_DIR
from opportunities import OPP_DIR

TRASH = ROOT / "data" / "trash"
KINDS = {"exhibit": "Exhibit", "invite": "Open invite", "opportunity": "Opportunity", "comment": "Comment", "reply": "Reply"}
_NAME = re.compile(r"^[0-9]{8}-[0-9]{6}(?:-[0-9]+)?__[A-Za-z0-9_.-]{1,80}$")


class TrashError(Exception):
    pass


def _folder(kind, name):
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "-", str(name))[:80] or "item"
    base = TRASH / kind
    d, i = base / f"{stamp}__{safe}", 2
    while d.exists():
        d, i = base / f"{stamp}-{i}__{safe}", i + 1
    d.mkdir(parents=True)
    return d


def _rel(path):
    return str(path.resolve().relative_to(ROOT))


def _move_in(folder, paths):
    """Move files into the trash folder; returns [[name in folder, original relative path]]."""
    moved = []
    for i, src in enumerate(paths):
        if src.is_file():
            name = f"{i:02d}__{src.name}"
            shutil.move(str(src), folder / name)
            moved.append([name, _rel(src)])
    return moved


def _write_manifest(folder, kind, title, files, extra=None):
    (folder / "manifest.json").write_text(json.dumps(
        {"kind": kind, "title": title, "deleted_at": datetime.now().isoformat(timespec="seconds"),
         "files": files, "extra": extra or {}}, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- delete

def trash_exhibit(slug):
    ex = load_exhibit(slug)
    if ex is None:
        raise TrashError("That exhibit doesn't exist any more.")
    images = []
    for v in ex.get("versions", []):
        for key in ("screenshot", "wiring"):
            rel = v.get(key)
            if rel and (ROOT / rel).is_file() and (ROOT / rel) not in images:
                # don't take an image another exhibit still uses
                if not any(o["slug"] != slug and any(rel in (w.get("screenshot"), w.get("wiring")) for w in o.get("versions", []))
                           for o in list_exhibits()):
                    images.append(ROOT / rel)
    unlinked, orphaned = [], []
    for other in list_exhibits():
        if other["slug"] == slug:
            continue
        changed = False
        kept = [b for b in other.get("built_on_by", []) if b.get("slug") != slug]
        if len(kept) != len(other.get("built_on_by", [])):
            unlinked.append({"slug": other["slug"], "entries": [b for b in other["built_on_by"] if b.get("slug") == slug]})
            other["built_on_by"] = kept
            changed = True
        if (other.get("built_on") or {}).get("slug") == slug:
            orphaned.append({"slug": other["slug"], "built_on": other["built_on"]})
            other["built_on"] = {"slug": "", "title": "", "deleted": True}
            changed = True
        if changed:
            save_exhibit(other)
    folder = _folder("exhibit", slug)
    files = _move_in(folder, [EXHIBITS_DIR / f"{slug}.json"] + images)
    _write_manifest(folder, "exhibit", ex.get("title") or slug, files, {"slug": slug, "unlinked": unlinked, "orphaned": orphaned})


def trash_invite(inv_id):
    path = INV_DIR / f"{inv_id}.json"
    if not re.fullmatch(r"[a-z0-9]{6,24}", str(inv_id or "")) or not path.is_file():
        raise TrashError("That invite doesn't exist any more.")
    inv = json.loads(path.read_text(encoding="utf-8"))
    folder = _folder("invite", inv_id)
    _write_manifest(folder, "invite", f"{inv.get('who', '')}'s invite", _move_in(folder, [path]))


def trash_opportunity(slug):
    path = OPP_DIR / f"{slug}.json"
    if not re.fullmatch(r"[a-z0-9-]{1,80}", str(slug or "")) or not path.is_file():
        raise TrashError("That opportunity doesn't exist any more.")
    o = json.loads(path.read_text(encoding="utf-8"))
    folder = _folder("opportunity", slug)
    _write_manifest(folder, "opportunity", o.get("title") or slug, _move_in(folder, [path]))


def trash_comment(slug, version_id, pin_n, comment_id, reply_id=None):
    """version_id/pin_n None = the general thread. reply_id set = delete just that reply."""
    ex = load_exhibit(slug)
    try:
        thread = _thread(ex, version_id, pin_n) if ex else None
    except StopIteration:
        thread = None
    i = next((k for k, c in enumerate(thread or []) if c.get("id") == comment_id), None)
    if i is None:
        raise TrashError("That comment doesn't exist any more.")
    where = {"slug": slug, "version": version_id, "pin": pin_n, "comment": comment_id}
    if reply_id:
        replies = thread[i].get("replies", [])
        j = next((k for k, r in enumerate(replies) if r.get("id") == reply_id), None)
        if j is None:
            raise TrashError("That reply doesn't exist any more.")
        data = replies.pop(j)
        kind, title, extra = "reply", f"Reply by {data.get('who', '')} on {ex['title']}", dict(where, index=j, data=data)
    else:
        data = thread.pop(i)
        kind, title, extra = "comment", f"Comment by {data.get('who', '')} on {ex['title']}", dict(where, index=i, data=data)
    save_exhibit(ex)
    folder = _folder(kind, f"{slug}-{reply_id or comment_id}")
    _write_manifest(folder, kind, title, [], extra)


# ---------------------------------------------------------------- list / restore

def items():
    """Everything in the trash, newest first: [{kind, title, deleted_at, id}] (id = "<kind>/<folder>")."""
    out = []
    for kind in KINDS:
        for d in (TRASH / kind).glob("*__*") if (TRASH / kind).is_dir() else []:
            m = d / "manifest.json"
            if _NAME.match(d.name) and m.is_file():
                info = json.loads(m.read_text(encoding="utf-8"))
                out.append({"kind": kind, "title": info.get("title", d.name), "deleted_at": info.get("deleted_at", ""),
                            "id": f"{kind}/{d.name}"})
    return sorted(out, key=lambda x: x["deleted_at"], reverse=True)


def _folder_for(item_id):
    kind, _, name = str(item_id).partition("/")
    if kind not in KINDS or not _NAME.match(name):
        raise TrashError("Unknown trash item.")
    d = TRASH / kind / name
    if not (d / "manifest.json").is_file():
        raise TrashError("That item isn't in the trash any more.")
    return kind, d, json.loads((d / "manifest.json").read_text(encoding="utf-8"))


def restore(item_id):
    """Put an item back where it was. Raises TrashError (with a friendly message) if that isn't possible."""
    kind, d, info = _folder_for(item_id)
    extra = info.get("extra") or {}
    if kind in ("comment", "reply"):
        ex = load_exhibit(extra.get("slug"))
        if ex is None:
            raise TrashError("Its exhibit is gone (restore the exhibit first).")
        try:
            thread = _thread(ex, extra.get("version"), extra.get("pin"))
        except StopIteration:
            raise TrashError("Its pin doesn't exist any more.")
        if kind == "comment":
            thread.insert(min(int(extra.get("index", len(thread))), len(thread)), extra["data"])
        else:
            parent = next((c for c in thread if c.get("id") == extra.get("comment")), None)
            if parent is None:
                raise TrashError("The comment it replied to is gone (restore that comment first).")
            replies = parent.setdefault("replies", [])
            replies.insert(min(int(extra.get("index", len(replies))), len(replies)), extra["data"])
        save_exhibit(ex)
        shutil.rmtree(d)
        return
    targets = [(d / name, ROOT / orig) for name, orig in info.get("files", [])]
    clash = [orig for _, orig in targets if orig.exists()]
    if clash:
        raise TrashError(f"Something already exists at {_rel(clash[0])}, so it can't be restored.")
    for src, dst in targets:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), dst)
    if kind == "exhibit":  # put the project links back
        for u in extra.get("unlinked", []):
            other = load_exhibit(u["slug"])
            if other is not None:
                have = {b.get("slug") for b in other.get("built_on_by", [])}
                other.setdefault("built_on_by", []).extend(e for e in u["entries"] if e.get("slug") not in have)
                save_exhibit(other)
        for o in extra.get("orphaned", []):
            child = load_exhibit(o["slug"])
            if child is not None and (child.get("built_on") or {}).get("deleted"):
                child["built_on"] = o["built_on"]
                save_exhibit(child)
    shutil.rmtree(d)
