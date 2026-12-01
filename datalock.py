"""One lock for every change to the JSON data files, plus a safe way to write them.

Several people use the app at the same time, and Streamlit serves each of them in its own thread of the
same Python process. Without a lock, two people saving the same file at the same moment both load the old
version, and whoever saves last silently wipes out the other's change (tested: 20 comments posted at once
-> only 5 kept, 12 requests crashed). So every "load -> change -> save" goes inside `with LOCK:`.

This works because the app runs as ONE process (Streamlit Community Cloud, or `streamlit run` on a laptop).
With several servers, a real database is needed instead (roadmap).
"""
import json
import os
import threading
import uuid

# RLock (re-entrant) so a function that holds the lock can call another function that also takes it.
LOCK = threading.RLock()


def write_json(path, data, trailing_newline=False):
    """Write to a temporary file with a UNIQUE name, then swap it in.
    The swap is atomic, so a crash mid-write can't leave a half-written file, and the unique name
    means two writers never trip over each other's temporary file."""
    tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    text = json.dumps(data, indent=2, ensure_ascii=False) + ("\n" if trailing_newline else "")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)
