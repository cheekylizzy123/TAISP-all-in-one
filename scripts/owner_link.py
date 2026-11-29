"""Make (or replace) the private edit link for an exhibit.

Run: .venv/bin/python scripts/owner_link.py <slug> [base_url]
Anyone with the link can edit that exhibit, so only send it to the owner.
Running it again replaces the key: old links stop working.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from exhibits import load_exhibit, save_exhibit, set_owner_key  # noqa: E402

if len(sys.argv) < 2:
    sys.exit(__doc__)
slug = sys.argv[1]
base = (sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8501").rstrip("/")
ex = load_exhibit(slug)
if ex is None:
    sys.exit(f"No exhibit called '{slug}'")
key = set_owner_key(ex)
save_exhibit(ex)
print(f"Edit link for {ex['title']}:\n{base}/?e={slug}&key={key}")
