"""Gallery: rooms (tabs) by hackathon theme, one card per exhibit."""
import re

import streamlit as st

import editor

import ownership

from exhibits import ROOT, latest_version, list_exhibits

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

    st.button("← Home", on_click=st.query_params.clear, type="tertiary")
    n_mine = len(ownership.my_exhibits())
    left, right = st.columns([4, 1], vertical_alignment="center")
    left.title("Hall of Builds")
    left.caption("Every TAISP project as an exhibit you can walk through. See what it does, see how it's built, then build on it.")
    right.button("Submit your build →", type="primary", on_click=_go_submit, width="stretch")
    right.button(f"Your submissions ({n_mine})" if n_mine else "Your submissions", on_click=_go_mine,
                 icon=":material/person:", width="stretch")

    if not exhibits:
        st.info("No exhibits yet. Be the first to submit one.")
        return

    rooms = sorted({ex.get("room") or "Other" for ex in exhibits}, key=_room_sort_key)
    n_versions = sum(len(ex.get("versions", [])) for ex in exhibits)
    st.caption(f"{len(exhibits)} exhibits · {len(rooms)} rooms · {n_versions} versions")

    for room, tab in zip(rooms, st.tabs(rooms)):
        with tab:
            in_room = [ex for ex in exhibits if (ex.get("room") or "Other") == room]
            cols = st.columns(3)
            for i, ex in enumerate(in_room):
                with cols[i % 3]:
                    _card(ex)


def _card(ex):
    v = latest_version(ex)
    with st.container(border=True):
        shot = ROOT / (v.get("screenshot") or "")
        if v.get("screenshot") and shot.is_file():
            st.image(str(shot), width="stretch")
        elif v.get("diagram", {}).get("nodes"):
            st.graphviz_chart(editor._dot(v["diagram"]), width="stretch")
        st.subheader(ex["title"], anchor=False)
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
        st.markdown(" ".join(badges))
        stack = ex.get("placard", {}).get("stack", [])
        if stack:
            st.caption(" · ".join(stack))
        st.button("Open exhibit →", key=f"open-{ex['slug']}", on_click=_open, args=(ex["slug"],), width="stretch")
