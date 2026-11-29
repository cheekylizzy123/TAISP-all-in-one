"""Pin editor: a small bidirectional custom component (st.components.v2, plain HTML/JS, no build step).

It draws the screenshot/photo in a fixed aspect-ratio box with numbered pins (same look as the exhibit page).
- Drag a pin with pointer events (pointerdown/move/up + setPointerCapture, touch-action: none). The pin moves
  locally in JS; Python hears about it only on pointerup.
- Click empty image space while a pin is selected = move it there. Click a pin = select it.
- Arrow keys nudge the selected pin by 0.5% (sent ~0.4 s after the last key press).
Every change is sent as one trigger value: {"sel": pin_id, "moved": {pin_id: [x%, y%]}, "t": time}.
The DOM is built once and updated in place on reruns (stable key), so nothing flickers or jumps.
"""
import base64
import hashlib
import io

import streamlit as st
from PIL import Image

CSS = """
.pe { position: relative; width: 100%; border-radius: 10px; overflow: hidden; touch-action: none; user-select: none;
      -webkit-user-select: none; outline: none; background: #e9eef1; }
.pe:focus-visible { box-shadow: 0 0 0 3px #52ab98; }
.pe img { position: absolute; inset: 0; width: 100%; height: 100%; display: block; pointer-events: none; }
.pin { position: absolute; transform: translate(-50%, -50%); width: 34px; height: 34px; border-radius: 50%; box-sizing: border-box;
       border: 2px solid #fff; background: #2b6777; color: #fff; font: 600 14px "JetBrains Mono", ui-monospace, Menlo, monospace;
       display: grid; place-items: center; cursor: grab; box-shadow: 0 2px 10px rgba(15, 47, 54, .4); touch-action: none; }
.pin.on { background: #52ab98; color: #0f2f36; border-color: #0f2f36; transform: translate(-50%, -50%) scale(1.15); z-index: 2; }
.pin.dragging { cursor: grabbing; }
"""

JS = r"""
const clamp = (v) => Math.round(Math.min(100, Math.max(0, v)) * 10) / 10;

function pct(st, e) {
  const r = st.box.getBoundingClientRect();
  return [clamp(((e.clientX - r.left) / r.width) * 100), clamp(((e.clientY - r.top) / r.height) * 100)];
}

function paint(st) {
  for (const [id, el] of st.els) {
    const p = st.pos[id];
    if (p) { el.style.left = p[0] + "%"; el.style.top = p[1] + "%"; }
    el.classList.toggle("on", id === st.sel);
  }
}

function send(st, moved) {
  st.send("update", { sel: st.sel, moved: moved || {}, t: Date.now() });
}

function update(st, data) {
  if (data.img !== st.src) {
    st.src = data.img;
    st.box.style.aspectRatio = `${data.w} / ${data.h}`;  // fixed box: the image never resizes while dragging
    st.img.src = data.img;
  }
  const busy = st.drag || st.keyTimer;
  const ids = new Set(data.pins.map((p) => p.id));
  for (const [id, el] of st.els) if (!ids.has(id)) { el.remove(); st.els.delete(id); }
  for (const p of data.pins) {
    let el = st.els.get(p.id);
    if (!el) {
      el = document.createElement("div");
      el.className = "pin";
      el.dataset.id = p.id;
      st.box.appendChild(el);
      st.els.set(p.id, el);
    }
    el.textContent = String(p.n);
    el.title = p.label || "";
    if (!busy || !st.pos[p.id]) st.pos[p.id] = [p.x, p.y];
  }
  if (!busy) st.sel = data.sel;
  paint(st);
}

function build(parent, setTriggerValue) {
  const box = document.createElement("div");
  box.className = "pe";
  box.tabIndex = 0;
  box.setAttribute("aria-label", "Image with pins. Drag a pin, or select one and use the arrow keys.");
  const img = document.createElement("img");
  img.alt = "";
  img.draggable = false;
  box.appendChild(img);
  parent.appendChild(box);
  const st = { box, img, els: new Map(), pos: {}, sel: null, drag: null, keyTimer: null, src: null, send: setTriggerValue };

  box.addEventListener("pointerdown", (e) => {
    box.focus({ preventScroll: true });
    const pinEl = e.target.closest(".pin");
    if (pinEl) {
      e.preventDefault();
      st.sel = pinEl.dataset.id;
      st.drag = { id: st.sel, x: e.clientX, y: e.clientY, moved: false };
      box.setPointerCapture(e.pointerId);
      pinEl.classList.add("dragging");
      paint(st);
    } else if (st.sel && st.pos[st.sel]) {
      st.pos[st.sel] = pct(st, e);  // click on empty space: move the selected pin there
      paint(st);
      send(st, { [st.sel]: st.pos[st.sel] });
    }
  });
  box.addEventListener("pointermove", (e) => {
    if (!st.drag) return;
    if (!st.drag.moved && Math.hypot(e.clientX - st.drag.x, e.clientY - st.drag.y) < 3) return;
    st.drag.moved = true;
    st.pos[st.drag.id] = pct(st, e);
    paint(st);
  });
  const end = (e) => {
    if (!st.drag) return;
    const d = st.drag;
    st.drag = null;
    if (box.hasPointerCapture(e.pointerId)) box.releasePointerCapture(e.pointerId);
    const el = st.els.get(d.id);
    if (el) el.classList.remove("dragging");
    send(st, d.moved ? { [d.id]: st.pos[d.id] } : {});  // a click on a pin just selects it
  };
  box.addEventListener("pointerup", end);
  box.addEventListener("pointercancel", end);
  box.addEventListener("keydown", (e) => {
    const step = { ArrowLeft: [-0.5, 0], ArrowRight: [0.5, 0], ArrowUp: [0, -0.5], ArrowDown: [0, 0.5] }[e.key];
    if (!step || !st.sel || !st.pos[st.sel]) return;
    e.preventDefault();
    const [x, y] = st.pos[st.sel];
    st.pos[st.sel] = [clamp(x + step[0]), clamp(y + step[1])];
    paint(st);
    clearTimeout(st.keyTimer);
    st.keyTimer = setTimeout(() => { st.keyTimer = null; send(st, { [st.sel]: st.pos[st.sel] }); }, 400);
  });
  return st;
}

export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  let st = parentElement.__pinEditor;
  if (!st) st = parentElement.__pinEditor = build(parentElement, setTriggerValue);
  st.send = setTriggerValue;
  if (data) update(st, data);
}
"""

_component = st.components.v2.component("hall_pin_editor", css=CSS, js=JS)
_IMG_CACHE = {}


def _image_info(image_bytes):
    """data URI + natural size, cached per image (sent to the browser only when it changes)."""
    h = hashlib.sha1(image_bytes).hexdigest()
    if h not in _IMG_CACHE:
        img = Image.open(io.BytesIO(image_bytes))
        mime = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}.get(img.format, "image/png")
        _IMG_CACHE[h] = {"img": f"data:{mime};base64,{base64.b64encode(image_bytes).decode()}", "w": img.width, "h": img.height}
    return _IMG_CACHE[h]


def _clamp(v):
    return round(min(100.0, max(0.0, float(v))), 1)


def _apply(es, key):
    """Runs before the script on every pin change, so the redraw already has the new positions (no jump back)."""
    try:
        upd = st.session_state[key]["update"]
    except (KeyError, TypeError):
        return
    if not upd:
        return
    by_id = {pin["pid"]: pin for pin in es["pins"]}
    for pid, xy in (upd.get("moved") or {}).items():
        if pid in by_id and isinstance(xy, (list, tuple)) and len(xy) == 2:
            by_id[pid]["x"], by_id[pid]["y"] = _clamp(xy[0]), _clamp(xy[1])
    if upd.get("sel") in by_id and upd["sel"] != es.get("sel"):
        es["sel"] = upd["sel"]
        es["round"] = es.get("round", 0) + 1  # fresh pin-list radio so it shows the new selection


def pin_editor(es, key):
    """Draw the image + pins for the edit state `es` (pins with pid/x/y, es["sel"]) under a stable key."""
    info = _image_info(es["image"])
    data = dict(info, sel=es.get("sel"),
                pins=[{"id": pin["pid"], "n": i, "x": pin.get("x", 50), "y": pin.get("y", 50), "label": pin.get("label", "")}
                      for i, pin in enumerate(es["pins"], 1)])
    _component(key=key, data=data, on_update_change=lambda: _apply(es, key))
