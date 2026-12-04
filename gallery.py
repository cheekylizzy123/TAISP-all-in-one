"""Gallery (Hackathon Wins): search + Year/Track filters, one card per exhibit."""
import re

import streamlit as st

import admin
import editor
import exhibits

import ownership
import trash

from exhibits import ROOT, TRACKS, exhibit_year, latest_version, list_exhibits

MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()


def _room_sort_key(room):
    """Newest room first, using 'Mon YYYY' in the room name when there is one."""
    m = re.search(r"\b([A-Za-z]{3})[a-z]*\s+(\d{4})\b", room)
    if m and m.group(1).lower() in MONTHS:
        return (-int(m.group(2)), -MONTHS.index(m.group(1).lower()), room)
    return (0, 0, room)


def _open(slug):
    st.query_params.clear()
    st.query_params["e"] = slug


def _go_submit():
    st.query_params.clear()
    st.query_params["page"] = "submit"


def _go_mine():
    st.query_params.clear()
    st.query_params["page"] = "mine"


def show():
    exhibits = list_exhibits()

    n_mine = len(ownership.my_exhibits())
    left, right = st.columns([4, 1], vertical_alignment="center")
    left.title("Hackathon Wins")
    left.caption("Every TAISP project as an exhibit you can walk through. See what it does, see how it's built, then build on it.")
    right.button("Submit your build →", type="primary", on_click=_go_submit, width="stretch")
    right.button(f"Your submissions ({n_mine})" if n_mine else "Your submissions", on_click=_go_mine,
                 icon=":material/person:", width="stretch")

    if not exhibits:
        st.info("No exhibits yet. Be the first to submit one.")
        return

    q = st.text_input("Search titles, problems, stacks, builders and hackathons", key="g_q")
    years = sorted({y for ex in exhibits if (y := exhibit_year(ex))}, reverse=True)
    c1, c2 = st.columns([1, 3])
    pick_years = c1.pills("Year", years, selection_mode="multi", key="g_year")
    pick_tracks = c2.pills("Track", TRACKS, selection_mode="multi", key="g_track")
    if q or pick_years or pick_tracks:
        st.button("Clear", type="tertiary", on_click=_clear_filters)

    shown = [ex for ex in exhibits if _matches(ex, q, pick_years, pick_tracks)]
    shown.sort(key=lambda ex: (-(exhibit_year(ex) or 0), _room_sort_key(ex.get("room") or ""), ex["title"].lower()))
    st.caption(f"{len(shown)} of {len(exhibits)} exhibits")
    if not shown:
        st.info("Nothing matches. Try fewer filters, or Clear.")
        return
    cols = st.columns(3)
    for i, ex in enumerate(shown):
        with cols[i % 3]:
            _card(ex)


def _clear_filters():
    for k in ("g_q", "g_year", "g_track"):
        st.session_state.pop(k, None)


def _haystack(ex):
    p = ex.get("placard", {})
    parts = [ex.get("title"), p.get("problem"), p.get("how"), " ".join(p.get("stack", [])), ex.get("room"),
             " ".join(b.get("name", "") for b in ex.get("builders", []))]
    return " ".join(x or "" for x in parts).lower()


def _matches(ex, q, years, tracks):
    """Text: case-insensitive substring. Within a chip row: any of the picked values. Rows: all must match."""
    if q and q.strip().lower() not in _haystack(ex):
        return False
    if years and exhibit_year(ex) not in years:
        return False
    if tracks and not set(tracks) & set(ex.get("tracks", [])):
        return False
    return True


def _card(ex):
    v = latest_version(ex)
    with st.container(border=True):
        shot = ROOT / (v.get("screenshot") or "")
        if v.get("screenshot") and shot.is_file():
            st.image(exhibits.page_image(v["screenshot"], exhibits.CARD_IMAGE_WIDTH), width="stretch")  # small copy, not the full file
        elif v.get("diagram", {}).get("nodes"):
            st.graphviz_chart(editor._dot(v["diagram"]), width="stretch")
        st.subheader(ex["title"], anchor=False)
        y = exhibit_year(ex)
        st.caption(" · ".join(x for x in [ex.get("room") or "", str(y) if y and str(y) not in (ex.get("room") or "") else ""] if x))
        badges = []
        if ex.get("award"):
            badges.append(f":green-badge[🏆 {ex['award']}]")
        if ex.get("type") == "hardware":
            badges.append(":orange-badge[🔧 Hardware]")
        if ex.get("type") == "backend":
            badges.append(":violet-badge[🧩 Backend]")
        n = len(ex.get("versions", []))
        badges.append(f":blue-badge[{n} version{'s' if n != 1 else ''}]")
        if ex.get("built_on", {}).get("title"):
            badges.append(f":gray-badge[Built on {ex['built_on']['title']}]")
        badges += [f":gray-badge[{t}]" for t in ex.get("tracks", [])]
        st.markdown(" ".join(badges))
        stack = ex.get("placard", {}).get("stack", [])
        if stack:
            st.caption(" · ".join(stack))
        st.button("Open exhibit →", key=f"open-{ex['slug']}", on_click=_open, args=(ex["slug"],), width="stretch")
        admin.delete_control(f"ex-{ex['slug']}", f"“{ex['title']}”", lambda s=ex["slug"]: trash.trash_exhibit(s))
