"""Draw the demo screenshots, photos and wiring diagrams for the seed exhibits and the mock submissions.

Run: .venv/bin/python scripts/make_screenshots.py
Swap in real screenshots in data/screenshots/ any time; hotspot
x/y in the JSON are percentages of these 1280x800 layouts.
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


def senior_memory(v2=False):
    img, d = canvas("Senior Memory")
    # Share button (top right)
    d.rounded_rectangle([1040, 20, 1240, 60], radius=20, fill="#F5C542")
    d.text((1062 if v2 else 1070, 30), "Share · 7 days" if v2 else "Share with family", font=font(18), fill="#222")
    if v2:  # language picker in the header
        for i, lang in enumerate(["English", "Mandarin", "Hokkien", "Melayu"]):
            x = 540 + i * 120
            on = i == 2
            d.rounded_rectangle([x, 24, x + 112, 56], radius=16, fill="#F5C542" if on else "#4E7366")
            d.text((x + 16, 31), lang, font=font(17), fill="#222" if on else "white")

    # Photo panel
    card(d, [40, 120, 600, 560])
    d.rounded_rectangle([80, 160, 560, 460], radius=12, fill="#E4DCCB")
    d.polygon([(120, 440), (260, 280), (360, 380), (430, 320), (530, 440)], fill="#B9AC92")
    d.ellipse([440, 190, 500, 250], fill="#F5C542")
    d.text((80, 490), "Kampong, 1968  ·  tap to add a photo", font=font(20), fill="#555")

    # Question card
    card(d, [640, 120, 1240, 560])
    d.text((680, 160), "A question for you", font=font(20), fill="#3B5B4F")
    if v2:
        d.text((680, 200), "Siang lang hip tsit tiunn siong?", font=font(30), fill="#222")
        d.text((680, 242), "(Who took this photo?)", font=font(22), fill="#777")
    else:
        d.text((680, 200), "Who took this photo,", font=font(34), fill="#222")
        d.text((680, 244), "and what was that day like?", font=font(34), fill="#222")
    d.ellipse([890, 400, 990, 500], fill="#C8553D")
    d.text((912, 438), "Speak", font=font(20), fill="white")
    d.text((680, 520), "Skip this question", font=font(18), fill="#888")

    # Story timeline
    d.text((40, 590), "Your stories", font=font(22), fill="#3B5B4F")
    for i, (yr, label) in enumerate([("1958", "First school"), ("1968", "Kampong days"),
                                      ("1975", "Wedding"), ("1990", "New flat"), ("2004", "Grandson")]):
        x = 40 + i * 244
        card(d, [x, 630, x + 220, 760])
        d.text((x + 20, 650), yr, font=font(28), fill="#C8553D")
        d.text((x + 20, 700), label, font=font(20), fill="#333")
        if v2:
            d.rounded_rectangle([x + 150, 646, x + 204, 676], radius=8, fill="#EEE7D8")
            d.text((x + 160, 651), "Edit", font=font(16), fill="#555")
    stamp(d)
    return img


def lecture_lens():
    img, d = canvas("Lecture Lens", header="#2F3E66", bg="#F6F7FB")
    d.rounded_rectangle([900, 20, 1240, 60], radius=8, fill="#3E4F80")
    d.text((920, 30), "SC1003 · Week 7 · Recursion", font=font(17), fill="white")
    # Slide viewer
    card(d, [40, 120, 760, 620])
    d.rounded_rectangle([70, 150, 730, 520], radius=8, fill="#EEF0F7")
    d.text((110, 190), "Recursion", font=font(40), fill="#2F3E66")
    for i, ln in enumerate(["- base case stops the calls", "- each call works on a smaller input",
                            "- the call stack remembers where to return"]):
        d.text((110, 260 + i * 50), ln, font=font(24), fill="#333")
    d.rectangle([110, 410, 520, 440], fill="#FFE58A")
    d.text((70, 545), "Slide 12 / 38", font=font(20), fill="#666")
    d.text((600, 545), "‹  ›", font=font(28), fill="#666")
    # Ask box
    card(d, [800, 120, 1240, 620])
    d.text((830, 150), "Ask about this slide", font=font(22), fill="#2F3E66")
    d.rounded_rectangle([830, 200, 1210, 290], radius=10, fill="#EEF0F7")
    d.text((850, 225), "why does it need a base case?", font=font(19), fill="#333")
    d.rounded_rectangle([830, 310, 1210, 560], radius=10, fill="#E7F3EE")
    for i, ln in enumerate(["Without a base case the function", "calls itself forever and the stack",
                            "overflows. See slide 12, line 3.", "", "Source: Lecture 7, slide 12"]):
        d.text((850, 330 + i * 34), ln, font=font(19), fill="#2B5A49" if i == 4 else "#333")
    # Quiz strip
    card(d, [40, 650, 1240, 770])
    d.text((70, 670), "Quick check", font=font(22), fill="#2F3E66")
    for i, opt in enumerate(["A. It speeds up recursion", "B. It stops the recursion", "C. It is optional"]):
        x = 70 + i * 390
        d.rounded_rectangle([x, 712, x + 360, 755], radius=10, fill="#EEF0F7")
        d.text((x + 16, 722), opt, font=font(19), fill="#333")
    stamp(d)
    return img


def deadline_radar():
    img, d = canvas("Deadline Radar", header="#6B3A5B", bg="#FAF6F8")
    d.rounded_rectangle([1060, 20, 1240, 60], radius=20, fill="#F2C14E")
    d.text((1080, 30), "Sync NTULearn", font=font(18), fill="#222")
    # Radar
    card(d, [40, 120, 620, 760])
    cx, cy = 330, 430
    for r in (260, 190, 120, 50):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline="#D9C3CF", width=2)
    d.line([cx - 260, cy, cx + 260, cy], fill="#E8DAE1", width=1)
    d.line([cx, cy - 260, cx, cy + 260], fill="#E8DAE1", width=1)
    for (dx, dy, c) in [(40, -20, "#C8553D"), (-110, 90, "#F2C14E"), (150, 120, "#6BA368"), (-60, -170, "#F2C14E")]:
        d.ellipse([cx + dx - 14, cy + dy - 14, cx + dx + 14, cy + dy + 14], fill=c)
    d.text((70, 140), "This week", font=font(22), fill="#6B3A5B")
    # Deadline list
    card(d, [660, 120, 1240, 560])
    d.text((690, 140), "Coming up", font=font(22), fill="#6B3A5B")
    for i, (when, what, c) in enumerate([("Tue 23:59", "SC1003 Lab 4", "#C8553D"),
                                         ("Thu 12:00", "MH1810 Quiz 2", "#F2C14E"),
                                         ("Fri 17:00", "Group report draft", "#F2C14E"),
                                         ("Mon 09:00", "CC0001 reflection", "#6BA368")]):
        y = 190 + i * 88
        d.rounded_rectangle([690, y, 1210, y + 72], radius=10, fill="#FAF6F8")
        d.ellipse([706, y + 26, 726, y + 46], fill=c)
        d.text((745, y + 12), what, font=font(22), fill="#222")
        d.text((745, y + 42), when, font=font(17), fill="#777")
    # Nudge
    card(d, [660, 590, 1240, 760], fill="#FFF7E0")
    d.text((690, 615), "Nudge", font=font(20), fill="#6B3A5B")
    d.text((690, 655), "Lab 4 is due in 30 hours and you", font=font(21), fill="#333")
    d.text((690, 688), "haven't opened the starter code yet.", font=font(21), fill="#333")
    stamp(d)
    return img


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


def plant_pal_photo():
    return hardware_photo("Plant Pal", [
        ("probe", (150, 240, 250, 640), "Soil v1.2"),
        ("esp32", (500, 310, 760, 430), "ESP32"),
        ("oled", (820, 230, 1000, 360), "OLED"),
        ("relay", (820, 470, 1000, 590), "Relay"),
        ("pump", (1090, 520, 1210, 700), "Pump"),
        ("led", (600, 540, 630, 570), ""),
    ], [(250, 300, 520, 340, "#E8A33D"), (250, 330, 540, 430, "#C8553D"), (760, 330, 820, 290, "#3D7BE8"),
        (760, 400, 820, 520, "#4BAF6E"), (1000, 540, 1100, 600, "#C8553D"), (620, 540, 640, 430, "#E8E8E8")])


def plant_pal_wiring():
    return wiring_diagram("Plant Pal", {
        "soil": (60, 140, 220, 140, "Soil sensor", ["VCC", "GND", "AOUT"]),
        "esp": (520, 220, 240, 260, "ESP32", ["GPIO34", "GPIO21 SDA", "GPIO22 SCL", "GPIO26", "GPIO2", "3V3", "GND"]),
        "oled": (980, 120, 220, 140, "OLED 0.96\"", ["SDA", "SCL", "VCC"]),
        "relay": (980, 360, 220, 120, "Relay", ["IN", "VCC"]),
        "led": (60, 420, 220, 90, "Status LED", ["Anode"]),
    }, [("soil", "AOUT", "esp", "GPIO34", "#E8A33D"), ("esp", "GPIO21 SDA", "oled", "SDA", "#3D7BE8"),
        ("esp", "GPIO22 SCL", "oled", "SCL", "#7A5CC8"), ("esp", "GPIO26", "relay", "IN", "#4BAF6E"),
        ("led", "Anode", "esp", "GPIO2", "#C8553D")])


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


SHOTS = {
    "senior-memory-v1.png": lambda: senior_memory(v2=False),
    "senior-memory-v2.png": lambda: senior_memory(v2=True),
    "lecture-lens-v1.png": lecture_lens,
    "deadline-radar-v1.png": deadline_radar,
    "plant-pal-v1.png": plant_pal_photo,
    "plant-pal-v1-wiring.png": plant_pal_wiring,
}
MOCK = {"screenshot.png": module_mentor, "photo.png": desk_buddy_photo, "wiring.png": desk_buddy_wiring}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, draw in SHOTS.items():
        draw().save(OUT / name)
        print(f"wrote {OUT / name}")
    for name, draw in MOCK.items():
        mock = OUT.parent / "mock" / name
        mock.parent.mkdir(parents=True, exist_ok=True)
        draw().save(mock)
        print(f"wrote {mock}")
