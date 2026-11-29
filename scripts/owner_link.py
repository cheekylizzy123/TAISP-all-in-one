"""Make a private edit link for one builder of an exhibit.

Run: .venv/bin/python scripts/owner_link.py <slug> ["Builder name"] [base_url]
Anyone with the link can edit that exhibit, so only send it to that builder.
Running it again for the same name replaces that person's link (their old one stops working).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from exhibits import add_owner_key, load_exhibit, save_exhibit  # noqa: E402

if len(sys.argv) < 2:
    sys.exit(__doc__)
slug = sys.argv[1]
who = sys.argv[2] if len(sys.argv) > 2 else "owner"
base = (sys.argv[3] if len(sys.argv) > 3 else "http://localhost:8501").rstrip("/")
ex = load_exhibit(slug)
if ex is None:
    sys.exit(f"No exhibit called '{slug}'")
key = add_owner_key(ex, who)
save_exhibit(ex)
print(f"Edit link for {who} on {ex['title']}:\n{base}/?e={slug}&key={key}")
