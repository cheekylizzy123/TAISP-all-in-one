"""Read-only access to a public GitHub repo through the GitHub REST API.

Only ever reads text. Nothing from a submitted repo is executed.
"""
import os
import re

import requests

API = "https://api.github.com"
MAX_FILE_BYTES = 60_000      # bigger files are cut off (and the agent is told so)
MAX_LIST_ENTRIES = 200
GITHUB_TIMEOUT = 10          # seconds, every GitHub request

_URL = re.compile(r"^https?://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?(?:/.*)?$")


class RepoError(Exception):
    pass


def parse_repo_url(url):
    """'https://github.com/owner/repo[...]' -> ('owner', 'repo'), else raise RepoError."""
    m = _URL.match((url or "").strip())
    if not m:
        raise RepoError("That doesn't look like a GitHub repo URL (https://github.com/owner/repo).")
    return m.group(1), m.group(2)


def check_public(url):
    """Can the agent read this repo? One unauthenticated call (no token, on purpose: a token could see private repos).
    Returns ("ok" | "bad_url" | "not_public", owner, name). 404, private, rate limits and network errors are all
    "not_public": the agent wouldn't be able to read it either."""
    try:
        owner, name = parse_repo_url(url)
    except RepoError:
        return "bad_url", None, None
    try:
        r = requests.get(f"{API}/repos/{owner}/{name}", timeout=GITHUB_TIMEOUT,
                         headers={"Accept": "application/vnd.github+json", "User-Agent": "hall-of-builds"})
        if r.status_code == 200 and r.json().get("private") is False:
            return "ok", owner, name
    except (requests.RequestException, ValueError):
        pass
    return "not_public", owner, name


def _clean_path(path):
    path = (path or "").strip().strip("/")
    if any(part in ("..", ".") for part in path.split("/")):
        raise RepoError(f"Invalid path: {path}")
    return path


class GitHubRepo:
    def __init__(self, url):
        self.owner, self.name = parse_repo_url(url)
        self.session = requests.Session()
        self.session.headers["Accept"] = "application/vnd.github+json"
        self.session.headers["User-Agent"] = "hall-of-builds"
        if os.getenv("GITHUB_TOKEN"):
            self.session.headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
        info = self._get(f"/repos/{self.owner}/{self.name}")
        self.branch = info.get("default_branch", "main")
        self.description = info.get("description") or ""
        head = self._get(f"/repos/{self.owner}/{self.name}/commits/{self.branch}")
        self.commit = (head.get("sha") or "")[:7]
        self.files = {}  # path -> full text of every file read so far

    @property
    def slug(self):
        return f"{self.owner}/{self.name}"

    def _get(self, path, **kw):
        r = self.session.get(API + path, timeout=GITHUB_TIMEOUT, **kw)
        if r.status_code == 404:
            raise RepoError("Not found (is the repo public, and the path right?)")
        if r.status_code == 403 and r.headers.get("x-ratelimit-remaining") == "0":
            raise RepoError("GitHub rate limit hit. Add a GITHUB_TOKEN to .env.")
        r.raise_for_status()
        return r.json()

    def list_files(self, path=""):
        path = _clean_path(path)
        items = self._get(f"/repos/{self.owner}/{self.name}/contents/{path}", params={"ref": self.branch})
        if not isinstance(items, list):
            return f"{path} is a file, not a folder. Use read_file."
        lines = [f"{'dir ' if i['type'] == 'dir' else 'file'}  {i['path']}" + (f"  ({i['size']} bytes)" if i["type"] == "file" else "")
                 for i in items[:MAX_LIST_ENTRIES]]
        if len(items) > MAX_LIST_ENTRIES:
            lines.append(f"... {len(items) - MAX_LIST_ENTRIES} more entries not shown")
        return "\n".join(lines) or "(empty folder)"

    def fetch_text(self, path):
        """Full text of a file (cached). Raises RepoError for folders and binary files."""
        path = _clean_path(path)
        if path in self.files:
            return self.files[path]
        r = self.session.get(f"{API}/repos/{self.owner}/{self.name}/contents/{path}",
                             params={"ref": self.branch}, headers={"Accept": "application/vnd.github.raw+json"}, timeout=GITHUB_TIMEOUT)
        if r.status_code == 404:
            raise RepoError(f"No file at {path}")
        r.raise_for_status()
        raw = r.content[:MAX_FILE_BYTES]
        if b"\x00" in raw[:4000]:
            raise RepoError(f"{path} is a binary file")
        text = raw.decode("utf-8", errors="replace")
        self.files[path] = text
        return text

    def read_file(self, path):
        """Text with line numbers, so the agent can point at exact lines."""
        text = self.fetch_text(path)
        numbered = "\n".join(f"{i:>5}| {line}" for i, line in enumerate(text.split("\n"), 1))
        if len(text.encode()) >= MAX_FILE_BYTES:
            numbered += "\n[file truncated]"
        return numbered

    def recent_commits(self, path, n=8):
        """[{sha, message}] of the latest commits touching `path` (read-only GitHub API)."""
        items = self._get(f"/repos/{self.owner}/{self.name}/commits",
                          params={"path": _clean_path(path), "sha": self.branch, "per_page": n})
        return [{"sha": c["sha"], "message": (c.get("commit", {}).get("message") or "").strip()} for c in items]

    def excerpt(self, path, start, end, max_lines=40):
        """Exact lines [start, end] of a file, capped at max_lines. Returns (code, start, end)."""
        lines = self.fetch_text(path).split("\n")
        start = max(1, min(int(start), len(lines)))
        end = max(start, min(int(end), len(lines), start + max_lines - 1))
        return "\n".join(lines[start - 1:end]), start, end
