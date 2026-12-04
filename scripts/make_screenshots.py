"""Draw the screenshot, photo and wiring diagram that mock mode uses for its sample submissions (data/mock/).

Run: .venv/bin/python scripts/make_screenshots.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 800
OUT = Path(__file__).resolve().parent.parent / "data" / "screenshots"


def font(size):
    return ImageFont.load_default(size=size)


def canvas(title, header="#3B5B4F", bg="#FBF8F2"):
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 80], fill=header)
    d.text((40, 24), title, font=font(32), fill="white")
    return img, d


def card(d, box, fill="white"):
    d.rounded_rectangle(box, radius=18, fill=fill, outline="#D8D2C4", width=2)


def stamp(d):
    pass  # (no corner label: these drawings are the demo screenshots)


def module_mentor():
    """Sample screenshot for the mock repo agent (data/mock/screenshot.png)."""
    img, d = canvas("Module Mentor", header="#2B6777", bg="#F4F7F9")
    # Module picker (sidebar)
    card(d, [30, 110, 290, 770])
    d.text((55, 135), "Your modules", font=font(22), fill="#2B6777")
    for i, (code, on) in enumerate([("MH1810 Maths", True), ("SC1003 Python", False), ("CC0001 Inquiry", False)]):
        y = 185 + i * 70
        d.rounded_rectangle([50, y, 270, y + 54], radius=10, fill="#C8D8E4" if on else "#F4F7F9")
        d.text((70, y + 15), code, font=font(20), fill="#0F2F36")
    d.text((55, 420), "Notes loaded: 12 PDFs", font=font(17), fill="#777")
    # Chat
    card(d, [320, 110, 900, 660])
    d.rounded_rectangle([520, 140, 870, 200], radius=14, fill="#2B6777")
    d.text((540, 158), "What is a Taylor series for?", font=font(20), fill="white")
    d.rounded_rectangle([350, 230, 820, 500], radius=14, fill="#EEF3F6")
    for i, ln in enumerate(["It approximates a function near a point", "using a polynomial, so hard functions",
                            "become easy to compute. e.g. sin(x) is", "about x - x^3/6 for small x."]):
        d.text((372, 252 + i * 36), ln, font=font(20), fill="#222")
    for i, src in enumerate(["Lecture 9, p.4", "Tutorial 5, Q2"]):
        x = 372 + i * 190
        d.rounded_rectangle([x, 420, x + 175, 460], radius=18, fill="#52AB98")
        d.text((x + 16, 430), src, font=font(17), fill="#0F2F36")
    # Ask box
    card(d, [320, 690, 900, 770])
    d.text((350, 718), "Ask about MH1810...", font=font(21), fill="#999")
    d.rounded_rectangle([790, 706, 880, 754], radius=12, fill="#2B6777")
    d.text((812, 718), "Ask", font=font(20), fill="white")
    # Sources panel
    card(d, [930, 110, 1250, 770])
    d.text((955, 135), "Sources used", font=font(22), fill="#2B6777")
    for i, (name, page) in enumerate([("Lecture 9.pdf", "page 4"), ("Tutorial 5.pdf", "Q2"), ("Lecture 8.pdf", "page 11")]):
        y = 185 + i * 110
        d.rounded_rectangle([950, y, 1230, y + 90], radius=10, fill="#F4F7F9")
        d.text((970, y + 15), name, font=font(20), fill="#0F2F36")
        d.text((970, y + 50), page, font=font(17), fill="#777")
    stamp(d)
    return img


# ---------------------------------------------------------------- hardware (photo + wiring diagram)

def _breadboard(d, box):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=10, fill="#F4F1EA", outline="#CFC8B8", width=2)
    for y in range(y0 + 30, y1 - 20, 22):
        for x in range(x0 + 24, x1 - 20, 22):
            d.rectangle([x, y, x + 5, y + 5], fill="#C9C2B2")
    d.line([x0 + 10, y0 + 14, x1 - 10, y0 + 14], fill="#C8553D", width=3)
    d.line([x0 + 10, y1 - 14, x1 - 10, y1 - 14], fill="#2F5FA8", width=3)


def _board(d, box, fill, label, text_fill="white", size=18):
    d.rounded_rectangle(box, radius=8, fill=fill, outline="#111", width=2)
    d.text((box[0] + 12, box[1] + 10), label, font=font(size), fill=text_fill)


def hardware_photo(title, parts, wires):
    """parts: list of (kind, box, label). A top-down 'photo' of a breadboard build."""
    img = Image.new("RGB", (W, H), "#6B4F3A")  # wooden desk
    d = ImageDraw.Draw(img)
    for i in range(0, H, 18):
        d.line([0, i, W, i + 6], fill="#735641", width=2)
    _breadboard(d, (380, 200, 1060, 660))
    for (x0, y0, x1, y1, colour) in wires:
        d.line([x0, y0, (x0 + x1) // 2, y0 - 30, x1, y1], fill=colour, width=6, joint="curve")
    for kind, box, label, *screen in parts:
        if kind == "esp32":
            _board(d, box, "#1B1F2A", label)
            d.rectangle([box[0] + 70, box[1] + 40, box[2] - 70, box[3] - 30], fill="#C0C4CC")
            for x in range(box[0] + 8, box[2] - 8, 16):
                d.rectangle([x, box[1] - 6, x + 6, box[1]], fill="#D4AF37")
                d.rectangle([x, box[3], x + 6, box[3] + 6], fill="#D4AF37")
        elif kind == "probe":
            x0, y0, x1, y1 = box
            d.rectangle([x0, y0, x1, y0 + 80], fill="#B3261E", outline="#111", width=2)
            d.polygon([(x0, y0 + 80), (x0 + 25, y1), (x0 + 35, y0 + 80)], fill="#B3261E", outline="#111")
            d.polygon([(x1 - 35, y0 + 80), (x1 - 25, y1), (x1, y0 + 80)], fill="#B3261E", outline="#111")
            d.text((x0 + 8, y0 + 10), label, font=font(15), fill="white")
        elif kind == "oled":
            _board(d, box, "#0E3B8C", label, size=15)
            d.rectangle([box[0] + 14, box[1] + 34, box[2] - 14, box[3] - 14], fill="#05070A")
            d.text((box[0] + 26, box[1] + 50), screen[0] if screen else "Moisture 42%", font=font(16), fill="#7FD3FF")
        elif kind == "relay":
            _board(d, box, "#1F5FBF", label, size=15)
            d.rectangle([box[0] + 40, box[1] + 36, box[2] - 40, box[3] - 16], fill="#2A7FE0", outline="#0B3B7A", width=2)
        elif kind == "pump":
            x0, y0, x1, y1 = box
            d.rounded_rectangle(box, radius=30, fill="#202020", outline="#000", width=2)
            d.line([x1 - 20, y0 + 10, x1 + 40, y0 - 60], fill="#D9E6EA", width=10)
            d.text((x0 + 14, y0 + 30), label, font=font(15), fill="white")
        elif kind == "led":
            x0, y0, x1, y1 = box
            d.ellipse(box, fill="#E0322B", outline="#7A0F0A", width=3)
            d.ellipse([x0 + 8, y0 + 6, x0 + 18, y0 + 16], fill="#FFB3AE")
        elif kind == "sonar":
            _board(d, box, "#1F5FBF", label, size=15)
            cy = (box[1] + box[3]) // 2 + 8
            for cx in (box[0] + 50, box[2] - 50):
                d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill="#C9CDD3", outline="#555", width=3)
                d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill="#7B8089")
        elif kind == "buzzer":
            d.ellipse(box, fill="#111", outline="#000", width=2)
            d.ellipse([box[0] + 26, box[1] + 26, box[2] - 26, box[3] - 26], fill="#333")
        elif kind == "dht":
            _board(d, box, "#F1F1F1", label, text_fill="#333", size=15)
            for y in range(box[1] + 34, box[3] - 10, 12):
                d.line([box[0] + 12, y, box[2] - 12, y], fill="#BBB", width=4)
    d.text((24, 20), title, font=font(26), fill="#F3E9DC")
    pass  # (no corner label: these drawings are the demo screenshots)
    return img


def wiring_diagram(title, boxes, links):
    """boxes: {id: (x, y, w, h, title, [pin names])}; links: [(from_id, pin, to_id, pin, colour)]."""
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.text((30, 24), title + "  ·  wiring", font=font(26), fill="#0F2F36")
    anchor = {}
    for bid, (x, y, w, h, name, pins) in boxes.items():
        d.rounded_rectangle([x, y, x + w, y + h], radius=10, fill="#F4F7F9", outline="#2B6777", width=3)
        d.text((x + 14, y + 10), name, font=font(20), fill="#0F2F36")
        for i, pin in enumerate(pins):
            py = y + 50 + i * 30
            d.text((x + 16, py), pin, font=font(16), fill="#5B7480")
            anchor[(bid, pin)] = (x, w, py + 9)
    for a, pa, b, pb, colour in links:
        (ax, aw, y0), (bx, bw, y1) = anchor[(a, pa)], anchor[(b, pb)]
        # attach each end on the side that faces the other box
        x0, x1 = (ax + aw, bx) if ax < bx else (ax, bx + bw)
        mid = (x0 + x1) // 2
        d.line([x0, y0, mid, y0, mid, y1, x1, y1], fill=colour, width=4, joint="curve")
        for (x, y) in ((x0, y0), (x1, y1)):
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=colour)
    pass  # (no corner label: these drawings are the demo screenshots)
    return img


def desk_buddy_photo():
    return hardware_photo("Desk Buddy", [
        ("sonar", (430, 230, 650, 350), "HC-SR04"),
        ("esp32", (500, 420, 760, 540), "ESP32"),
        ("dht", (820, 250, 940, 380), "DHT22"),
        ("buzzer", (840, 460, 940, 560), ""),
        ("oled", (160, 300, 340, 430), "OLED", "Sit up! 38 cm"),
    ], [(540, 350, 560, 420, "#E8A33D"), (940, 320, 760, 450, "#C8553D"), (840, 510, 760, 500, "#4BAF6E"),
        (340, 360, 500, 470, "#3D7BE8")])


def desk_buddy_wiring():
    return wiring_diagram("Desk Buddy", {
        "sonar": (60, 140, 220, 140, "HC-SR04", ["TRIG", "ECHO", "VCC"]),
        "esp": (520, 200, 240, 230, "ESP32", ["GPIO5", "GPIO18", "GPIO4", "GPIO25", "GPIO21 SDA", "GPIO22 SCL"]),
        "dht": (980, 140, 220, 90, "DHT22", ["DATA"]),
        "buzzer": (980, 300, 220, 90, "Buzzer", ["+"]),
        "oled": (60, 400, 220, 120, "OLED", ["SDA", "SCL"]),
    }, [("sonar", "TRIG", "esp", "GPIO5", "#E8A33D"), ("sonar", "ECHO", "esp", "GPIO18", "#C8553D"),
        ("esp", "GPIO4", "dht", "DATA", "#4BAF6E"), ("esp", "GPIO25", "buzzer", "+", "#7A5CC8"),
        ("oled", "SDA", "esp", "GPIO21 SDA", "#3D7BE8"), ("oled", "SCL", "esp", "GPIO22 SCL", "#7A5CC8")])


MOCK = {"screenshot.png": module_mentor, "photo.png": desk_buddy_photo, "wiring.png": desk_buddy_wiring}

if __name__ == "__main__":
    for name, draw in MOCK.items():
        mock = OUT.parent / "mock" / name
        mock.parent.mkdir(parents=True, exist_ok=True)
        draw().save(mock)
        print(f"wrote {mock}")
