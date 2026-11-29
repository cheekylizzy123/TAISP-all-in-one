"""Draw a placeholder screenshot for the Senior Memory seed exhibit.

Run once: .venv/bin/python scripts/make_placeholder.py
Replace data/screenshots/senior-memory.png with a real screenshot later;
the hotspot x/y in the JSON are percentages of this 1280x800 layout.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 800
OUT = Path(__file__).resolve().parent.parent / "data" / "screenshots" / "senior-memory.png"


def font(size):
    return ImageFont.load_default(size=size)


img = Image.new("RGB", (W, H), "#FBF8F2")
d = ImageDraw.Draw(img)

# Header (share button top-right -> hotspot 4 at ~89%, 5%)
d.rectangle([0, 0, W, 80], fill="#3B5B4F")
d.text((40, 24), "Senior Memory", font=font(32), fill="white")
d.rounded_rectangle([1040, 20, 1240, 60], radius=20, fill="#F5C542")
d.text((1070, 30), "Share with family", font=font(18), fill="#222")

# Photo panel (hotspot 1 at ~25%, 42%)
d.rounded_rectangle([40, 120, 600, 560], radius=18, fill="white", outline="#D8D2C4", width=2)
d.rounded_rectangle([80, 160, 560, 460], radius=12, fill="#E4DCCB")
d.polygon([(120, 440), (260, 280), (360, 380), (430, 320), (530, 440)], fill="#B9AC92")
d.ellipse([440, 190, 500, 250], fill="#F5C542")
d.text((80, 490), "Kampong, 1968  ·  tap to add a photo", font=font(20), fill="#555")

# Question card (hotspot 2 at ~73%, 28%)
d.rounded_rectangle([640, 120, 1240, 560], radius=18, fill="white", outline="#D8D2C4", width=2)
d.text((680, 160), "A question for you", font=font(20), fill="#3B5B4F")
d.text((680, 200), "Who took this photo,", font=font(34), fill="#222")
d.text((680, 244), "and what was that day like?", font=font(34), fill="#222")
d.ellipse([890, 400, 990, 500], fill="#C8553D")
d.text((912, 438), "Speak", font=font(20), fill="white")
d.text((680, 520), "Skip this question", font=font(18), fill="#888")

# Story timeline (hotspot 3 at ~50%, 85%)
d.text((40, 590), "Your stories", font=font(22), fill="#3B5B4F")
for i, (yr, label) in enumerate([("1958", "First school"), ("1968", "Kampong days"),
                                  ("1975", "Wedding"), ("1990", "New flat"), ("2004", "Grandson")]):
    x = 40 + i * 244
    d.rounded_rectangle([x, 630, x + 220, 760], radius=14, fill="white", outline="#D8D2C4", width=2)
    d.text((x + 20, 650), yr, font=font(28), fill="#C8553D")
    d.text((x + 20, 700), label, font=font(20), fill="#333")

d.text((W - 300, H - 28), "PLACEHOLDER SCREENSHOT", font=font(16), fill="#BBB")

OUT.parent.mkdir(parents=True, exist_ok=True)
img.save(OUT)
print(f"wrote {OUT}")
