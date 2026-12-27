"""Food journey page — Numbered itinerary timeline and sticky route map."""

import html
from typing import Any, Dict, List

import pandas as pd
import streamlit as st

from backend import build_directions_url, haversine_km, is_valid_coord
from ui.charts import build_map_figure
from ui.components import (
    format_price,
    parse_rating,
    render_empty_state,
    render_offline_notice,
    render_page_header,
)
from ui.state import load_services, navigate_to
from ui.theme import MAP_HEIGHT_DESKTOP


@st.dialog("Clear your food journey?")
def _confirm_clear_journey() -> None:
    st.markdown(
        '<p class="fg-body">This removes all stops from your current food journey. You can add restaurants again at any time.</p>',
        unsafe_allow_html=True,
    )
    with st.container(horizontal=True, gap="small"):
        if st.button("Clear journey", key="confirm_clear_yes", type="primary"):
            st.session_state["journey_stops"] = []
            st.rerun()
        if st.button("Cancel", key="confirm_clear_no", type="secondary"):
            st.rerun()


def render_journey_page() -> None:
    service, _ = load_services()

    render_offline_notice(service)
    render_page_header(
        "Your food journey",
        "Arrange your stops in order, check the sequence on the map, and export your plan.",
    )

    stops: List[Dict[str, Any]] = st.session_state["journey_stops"]
    if not stops:
        render_empty_state(
            "No stops yet",
            "Add restaurants from the map, the restaurants list, or the concierge to build a multi-stop route.",
            button_label="Browse restaurants",
            button_key="journey_empty_browse",
            on_click=lambda: navigate_to("restaurants"),
        )
        return

    left_col, right_col = st.columns([45, 55], gap="large")

    with left_col:
        total_straight_km = 0.0
        for i, stop in enumerate(stops):
            if i > 0:
                prev = stops[i - 1]
                if is_valid_coord(prev.get("latitude"), prev.get("longitude")) and is_valid_coord(
                    stop.get("latitude"), stop.get("longitude")
                ):
                    leg = haversine_km(
                        float(prev["latitude"]),
                        float(prev["longitude"]),
                        float(stop["latitude"]),
                        float(stop["longitude"]),
                    )
                    total_straight_km += leg
                    st.markdown(
                        f'<p class="fg-stop-leg">{leg:.1f} km straight line from stop {i}</p>',
                        unsafe_allow_html=True,
                    )

            name = html.escape(str(stop.get("name") or "Unnamed restaurant"))
            city = html.escape(str(stop.get("city") or ""))
            r_val = parse_rating(stop)
            rating_str = f"{r_val:.1f} out of 5" if r_val is not None else "Not rated"
            price_str = format_price(stop)
            meta_line = html.escape(" · ".join([p for p in (city, rating_str, price_str) if p]))

            has_next = i < len(stops) - 1
            line_html = '<div class="fg-stop-line"></div>' if has_next else ""
            stop_markup = (
                '<div class="fg-stop-wrap">'
                f'<div class="fg-stop-rail"><div class="fg-stop-num">{i + 1}</div>{line_html}</div>'
                '<div class="fg-stop-card">'
                f'<h3 class="fg-row-name">{name}</h3>'
                f'<p class="fg-row-meta">{meta_line}</p>'
                "</div>"
                "</div>"
            )
            st.markdown(stop_markup, unsafe_allow_html=True)

            with st.container(horizontal=True, gap="small", key=f"j_controls_{i}"):
                if st.button(
                    "Move up",
                    key=f"j_up_{i}",
                    type="secondary",
                    disabled=i == 0,
                    help=f"Move stop {i + 1} up",
                ):
                    stops[i - 1], stops[i] = stops[i], stops[i - 1]
                    st.rerun()

                if st.button(
                    "Move down",
                    key=f"j_dn_{i}",
                    type="secondary",
                    disabled=i == len(stops) - 1,
                    help=f"Move stop {i + 1} down",
                ):
                    stops[i + 1], stops[i] = stops[i], stops[i + 1]
                    st.rerun()

                d_url = build_directions_url(stop)
                if d_url:
                    st.link_button(
                        "Directions",
                        d_url,
                        type="secondary",
                        icon=":material/directions:",
                        help=f"Open directions to {stop.get('name', 'stop')}",
                    )

                if st.button(
                    "Remove",
                    key=f"j_rm_{i}",
                    type="tertiary",
                    help=f"Remove stop {i + 1} from journey",
                ):
                    stops.pop(i)
                    st.rerun()

        st.markdown(
            f'<p class="fg-journey-total"><strong>{total_straight_km:.1f} km total</strong> — straight line, not road distance.</p>',
            unsafe_allow_html=True,
        )

        plan_text = "\n".join(
            f"{i + 1}. {s.get('name')} ({s.get('city')}) — {s.get('cuisines')} | "
            f"Rating: {f'{parse_rating(s):.1f} out of 5' if parse_rating(s) is not None else 'Not rated'} | "
            f"{format_price(s)} | {s.get('address')}"
            for i, s in enumerate(stops)
        )

        with st.container(horizontal=True, gap="small", key="journey_footer_actions"):
            st.download_button(
                "Export itinerary",
                plan_text.encode("utf-8"),
                "eatosphere_journey.txt",
                "text/plain",
                type="primary",
            )
            if st.button("Clear journey", key="j_clear_all", type="tertiary"):
                _confirm_clear_journey()

    with right_col:
        with st.container(key="journey_map_sticky"):
            fig, _, _ = build_map_figure(
                pd.DataFrame(stops),
                route_stops=stops,
                height=MAP_HEIGHT_DESKTOP,
            )
            if fig is not None:
                with st.container(key="journey_map_wrap"):
                    st.plotly_chart(
                        fig,
                        width="stretch",
                        key="journey_map",
                        config={"displayModeBar": False, "scrollZoom": True},
                    )
            else:
                render_empty_state(
                    "Map unavailable for these stops",
                    "None of the current stops have valid map coordinates.",
                )
