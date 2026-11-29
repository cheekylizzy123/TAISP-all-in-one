"""Whole files for Builder mode's code panel.

For each version, every file its pins point at is fetched read-only from GitHub at that version's commit
and cached in data/cache/files/<owner>__<repo>/<commit>/<path>. Nothing is ever executed.
If there's no GitHub repo/commit, or the fetch fails, the panel falls back to the pins' own excerpts.

Shape handed to the template (per version): {path: {"full": bool, "segments": [{"start": n, "text": "..."}]}}
"""
import functools
import os
import re

import requests

from exhibits import ROOT

CACHE = ROOT / "data" / "cache" / "files"
MAX_BYTES = 600_000          # bigger files fall back to excerpts
_REPO = re.compile(r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$")


def _safe(path):
    path = (path or "").strip().lstrip("/")
    if not path or any(part in ("", ".", "..") for part in path.split("/")):
        return None
    return path


def _cache_file(owner, name, commit, path):
    return CACHE / f"{owner}__{name}".lower() / commit / path


def put(repo_url, commit, path, text):
    """Store a file the agent already read (it was read at the same commit)."""
    m, path = _REPO.match(repo_url or ""), _safe(path)
    if not (m and commit and path):
        return
    f = _cache_file(m.group(1), m.group(2), commit, path)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")


@functools.lru_cache(maxsize=256)
def _fetch(owner, name, commit, path):
    """One read-only GitHub request per file per process; None on any failure (remembered, so no retry storm)."""
    headers = {"Accept": "application/vnd.github.raw+json", "User-Agent": "hall-of-builds"}
    if os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    try:
        r = requests.get(f"https://api.github.com/repos/{owner}/{name}/contents/{path}",
                         params={"ref": commit}, headers=headers, timeout=6)
        if r.status_code != 200 or len(r.content) > MAX_BYTES or b"\x00" in r.content[:4000]:
            return None
        return r.content.decode("utf-8", errors="replace")
    except requests.RequestException:
        return None


def full_text(repo_url, commit, path):
    m, path = _REPO.match(repo_url or ""), _safe(path)
    if not (m and commit and path):
        return None
    f = _cache_file(m.group(1), m.group(2), commit, path)
    if f.is_file():
        return f.read_text(encoding="utf-8", errors="replace")
    text = _fetch(m.group(1), m.group(2), commit, path)
    if text is not None:
        put(repo_url, commit, path, text)
    return text


def _excerpts(pins):
    """Stitch the pins' excerpts for one file into sorted, non-overlapping segments."""
    lines = {}
    for h in pins:
        start = int(h.get("start_line") or 1)
        for i, t in enumerate((h.get("code") or "").split("\n")):
            lines.setdefault(start + i, t)
    segs, cur = [], None
    for n in sorted(lines):
        if cur and n == cur["start"] + len(cur["lines"]):
            cur["lines"].append(lines[n])
        else:
            cur = {"start": n, "lines": [lines[n]]}
            segs.append(cur)
    return [{"start": s["start"], "text": "\n".join(s["lines"])} for s in segs]


def version_files(ex, v):
    files = {}
    repo = (v.get("repo") or ex.get("repo") or "").rstrip("/")
    by_file = {}
    for h in v.get("hotspots", []):
        if h.get("file") and h.get("code"):
            by_file.setdefault(h["file"], []).append(h)
    for path, pins in by_file.items():
        text = full_text(repo, v.get("commit"), path)
        files[path] = ({"full": True, "segments": [{"start": 1, "text": text}]} if text is not None
                       else {"full": False, "segments": _excerpts(pins)})
    return files


def for_exhibit(ex):
    """{version_id: files} for every version (versions switch in place in the browser)."""
    return {v["id"]: version_files(ex, v) for v in ex.get("versions", [])}
