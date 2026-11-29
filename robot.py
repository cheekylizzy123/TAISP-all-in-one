"""The TAISP robot mascot: one inline SVG (no downloaded or watermarked images).

Chunky beige handheld-computer body with a darker right side, thick ink outlines, a white screen face, an
inverted triangle of speaker dots, a T·A·I·S·P keypad plus a row of maroon keys, a slot, a purple headphone
band and ear cups, thin arms with white cartoon gloves (right arm raised) and white sneakers with purple soles.

Moods (click the robot to cycle; caption pill underneath): BEEP BOOP, TRUST THE PROCESS (sunglasses),
TAKE A BREAK (closed eyes), THE ADVENTURE STARTS NOW! (open grin).
Motion is CSS only (float, blink every ~4 s, wave; faster on hover) and is switched off under
prefers-reduced-motion. The only JS is the click that changes the mood: no Streamlit reruns, no global key handlers.

If the official artwork is added as assets/taisp_robot.svg or .png, it is used instead of the drawing.
"""
import base64

from ui import ASSETS

MOODS = ["BEEP BOOP", "TRUST THE PROCESS", "TAKE A BREAK", "THE ADVENTURE STARTS NOW!"]

INK, PURPLE, MAROON = "#1d1535", "#3a2d8f", "#8c1d40"

SVG = f"""<svg class="robot" viewBox="0 0 240 300" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false">
  <g stroke="{INK}" stroke-linejoin="round" stroke-linecap="round">
    <!-- headphone band -->
    <path d="M40 92 C40 22 200 22 200 92" fill="none" stroke-width="15"/>
    <path d="M40 92 C40 22 200 22 200 92" fill="none" stroke="{PURPLE}" stroke-width="9"/>
    <!-- left arm (down) + glove -->
    <path d="M46 150 L24 188" fill="none" stroke-width="5"/>
    <circle cx="20" cy="196" r="11" fill="#fff" stroke-width="3.5"/>
    <ellipse cx="30" cy="190" rx="4.5" ry="3" fill="#fff" stroke-width="2.5"/>
    <!-- legs + sneakers -->
    <path d="M92 212 L92 240 M134 212 L134 240" fill="none" stroke-width="5"/>
    <rect x="72" y="236" width="38" height="16" rx="8" fill="#fff" stroke-width="3.5"/>
    <rect x="70" y="250" width="42" height="7" rx="3.5" fill="{PURPLE}" stroke-width="2.5"/>
    <rect x="116" y="236" width="38" height="16" rx="8" fill="#fff" stroke-width="3.5"/>
    <rect x="114" y="250" width="42" height="7" rx="3.5" fill="{PURPLE}" stroke-width="2.5"/>
    <!-- body: top + darker right side for 3D depth, then the front -->
    <path d="M46 56 L64 42 L204 42 L186 56 Z" fill="#c4bdb2" stroke-width="4"/>
    <path d="M186 56 L204 42 L204 198 L186 212 Z" fill="#9a9288" stroke-width="4"/>
    <rect x="44" y="54" width="144" height="160" rx="16" fill="#d8d2c8" stroke-width="4.5"/>
    <!-- ear cups -->
    <rect x="28" y="76" width="18" height="42" rx="7" fill="{PURPLE}" stroke-width="4"/>
    <rect x="200" y="70" width="16" height="42" rx="7" fill="{PURPLE}" stroke-width="4"/>
    <!-- right arm (raised, waves) + glove: drawn after the body so it sits in front -->
    <g class="arm">
      <path d="M204 132 L224 92" fill="none" stroke-width="5"/>
      <circle cx="227" cy="83" r="11" fill="#fff" stroke-width="3.5"/>
      <ellipse cx="216" cy="83" rx="3" ry="4.5" fill="#fff" stroke-width="2.5"/>
    </g>
    <!-- screen -->
    <rect x="60" y="68" width="112" height="64" rx="14" fill="#fff" stroke-width="4"/>
  </g>
  <!-- faces (one per mood) -->
  <g class="face f0">
    <g class="eyes"><ellipse cx="100" cy="96" rx="6.5" ry="11" fill="{INK}"/><ellipse cx="132" cy="96" rx="6.5" ry="11" fill="{INK}"/>
      <circle cx="98" cy="91" r="2.2" fill="#fff"/><circle cx="130" cy="91" r="2.2" fill="#fff"/></g>
    <path d="M106 115 Q116 123 126 115" fill="none" stroke="{INK}" stroke-width="3.5" stroke-linecap="round"/>
  </g>
  <g class="face f1">
    <path d="M84 88 H148" stroke="{INK}" stroke-width="3.5"/>
    <rect x="84" y="88" width="26" height="15" rx="6" fill="{INK}"/><rect x="122" y="88" width="26" height="15" rx="6" fill="{INK}"/>
    <path d="M89 92 L96 92" stroke="#fff" stroke-width="2" stroke-linecap="round"/>
    <path d="M108 117 Q118 122 128 114" fill="none" stroke="{INK}" stroke-width="3.5" stroke-linecap="round"/>
  </g>
  <g class="face f2">
    <path d="M92 97 Q100 104 108 97 M124 97 Q132 104 140 97" fill="none" stroke="{INK}" stroke-width="3.5" stroke-linecap="round"/>
    <path d="M110 117 Q116 120 122 117" fill="none" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>
    <text x="150" y="84" font-family="Archivo Black, sans-serif" font-size="11" fill="{PURPLE}">z</text>
    <text x="157" y="77" font-family="Archivo Black, sans-serif" font-size="8" fill="{PURPLE}">z</text>
  </g>
  <g class="face f3">
    <g class="eyes"><ellipse cx="100" cy="93" rx="6.5" ry="10" fill="{INK}"/><ellipse cx="132" cy="93" rx="6.5" ry="10" fill="{INK}"/>
      <circle cx="98" cy="89" r="2.2" fill="#fff"/><circle cx="130" cy="89" r="2.2" fill="#fff"/></g>
    <path d="M100 110 Q116 130 132 110 Z" fill="{INK}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>
    <path d="M108 118 Q116 125 124 118 Z" fill="{MAROON}"/>
  </g>
  <!-- scanning line (only while the agent works: .robot.scanning) -->
  <rect class="scan" x="64" y="72" width="104" height="4" rx="2" fill="#e8743b" opacity=".8"/>
  <!-- speaker dots (inverted triangle) -->
  <g fill="{INK}"><circle cx="104" cy="142" r="2.4"/><circle cx="116" cy="142" r="2.4"/><circle cx="128" cy="142" r="2.4"/>
    <circle cx="110" cy="149" r="2.4"/><circle cx="122" cy="149" r="2.4"/><circle cx="116" cy="156" r="2.4"/></g>
  <!-- keypad: T A I S P, then maroon keys -->
  <g stroke="{INK}" stroke-width="2.5">
    {''.join(f'<rect x="{56 + i * 25}" y="163" width="20" height="17" rx="4" fill="#fff"/>' for i in range(5))}
    {''.join(f'<rect x="{60 + i * 29}" y="185" width="22" height="10" rx="3" fill="{MAROON}"/>' for i in range(4))}
  </g>
  <g font-family="Archivo Black, sans-serif" font-size="11" fill="{INK}" text-anchor="middle">
    {''.join(f'<text x="{66 + i * 25}" y="176">{ch}</text>' for i, ch in enumerate("TAISP"))}
  </g>
  <!-- slot -->
  <rect x="96" y="201" width="40" height="5" rx="2.5" fill="{INK}"/>
</svg>"""

CSS = f"""
.bot {{ display: flex; flex-direction: column; align-items: center; gap: 6px; }}
.bot button {{ background: none; border: 0; padding: 0; cursor: pointer; border-radius: 16px; }}
.bot button:focus-visible {{ outline: 3px solid #e8743b; outline-offset: 4px; }}
.robot {{ display: block; width: var(--bot-w, 110px); height: auto; overflow: visible; animation: float 3.2s ease-in-out infinite; }}
.robot .face, .robot .scan {{ display: none; }}
.robot.scanning .scan {{ display: inline; animation: scan 1.4s ease-in-out infinite alternate; }}
.robot.m0 .f0, .robot.m1 .f1, .robot.m2 .f2, .robot.m3 .f3 {{ display: inline; }}
.robot .eyes {{ transform-box: fill-box; transform-origin: center; animation: blink 4s infinite; }}
.robot .arm {{ transform-origin: 204px 132px; animation: wave 1.6s ease-in-out infinite; }}
.bot button:hover .arm {{ animation-duration: .55s; }}
.pill {{ font-family: "Archivo Black", system-ui, sans-serif; font-size: 11px; letter-spacing: .03em; color: {INK};
         background: #fff; border: 2px solid {INK}; border-radius: 99px; padding: 3px 10px; box-shadow: 2px 2px 0 {INK};
         white-space: nowrap; }}
.hint {{ font-size: 11px; color: #575070; }}
@keyframes float {{ 0%, 100% {{ transform: translateY(0); }} 50% {{ transform: translateY(-6px); }} }}
@keyframes blink {{ 0%, 93%, 100% {{ transform: scaleY(1); }} 95% {{ transform: scaleY(.1); }} }}
@keyframes scan {{ from {{ transform: translateY(0); }} to {{ transform: translateY(54px); }} }}
@keyframes wave {{ 0%, 100% {{ transform: rotate(-6deg); }} 50% {{ transform: rotate(14deg); }} }}
@media (prefers-reduced-motion: reduce) {{ .robot, .robot .eyes, .robot .arm, .robot .scan {{ animation: none !important; }} }}
"""

JS = f"""
(() => {{
  const moods = {MOODS!r};
  const btn = document.getElementById("botBtn"), svg = btn.querySelector(".robot"), cap = document.getElementById("botCap");
  let m = 0;
  btn.addEventListener("click", () => {{
    m = (m + 1) % moods.length;
    if (svg.classList) {{ svg.classList.remove("m0", "m1", "m2", "m3"); svg.classList.add("m" + m); }}
    cap.textContent = moods[m];
  }});
}})();
"""


def robot_block(width=110, hint=True):
    """HTML for the robot button + caption pill (+ hint) (put CSS in a <style> and JS in a <script> next to it)."""
    art = None
    for name, mime in (("taisp_robot.svg", "image/svg+xml"), ("taisp_robot.png", "image/png")):
        f = ASSETS / name
        if f.is_file():
            art = f'<img class="robot m0" style="--bot-w:{width}px" src="data:{mime};base64,{base64.b64encode(f.read_bytes()).decode()}" alt="">'
    svg = art or SVG.replace('class="robot"', f'class="robot m0" style="--bot-w:{width}px"', 1)
    return f"""<div class="bot">
      <button id="botBtn" type="button" aria-label="Change the robot's mood" title="Click me to change my mood">{svg}</button>
      <span class="pill" id="botCap" aria-live="polite">{MOODS[0]}</span>
      {'<span class="hint">Click me to change my mood</span>' if hint else ""}
    </div>"""


def status_page(mood, caption, note="", scanning=False, width=120):
    """A whole little HTML page with a non-clickable robot showing one mood (0-3), a caption pill and an optional
    note under it. Used beside the agent log on the submit page (st.iframe). CSS-only motion."""
    import html as _html
    svg = SVG.replace('class="robot"', f'class="robot m{int(mood)}{" scanning" if scanning else ""}" style="--bot-w:{width}px"', 1)
    note_html = f'<p class="note">{_html.escape(note)}</p>' if note else ""
    return f"""<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Archivo+Black&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>
  html, body {{ margin: 0; background: transparent; font-family: Inter, system-ui, sans-serif; color: {INK}; }}
  {CSS}
  .bot {{ padding: 6px 4px 10px; }}
  .note {{ margin: 4px 6px 0; font-size: 13px; line-height: 1.4; text-align: center; color: #575070; max-width: 220px; }}
</style></head><body>
<div class="bot" role="status" aria-live="polite">{svg}<span class="pill">{_html.escape(caption)}</span>{note_html}</div>
</body></html>"""
