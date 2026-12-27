"""Map page — Find a table."""

import html
from typing import Any, Dict

import pandas as pd
import streamlit as st

from backend import SearchParams, build_directions_url, is_valid_coord
from ui.charts import build_map_figure
from ui.components import (
    parse_rating,
    render_empty_state,
    render_error_state,
    render_offline_notice,
    render_page_header,
    render_restaurant_row,
)
from ui.state import (
    cached_cities,
    cached_filter_options,
    display_country_name,
    item_identity,
    load_services,
    row_to_dict,
)
from ui.theme import LIMITS, MAP_HEIGHT_DESKTOP


def _reset_map_filters() -> None:
    st.session_state["hub_name"] = ""
    st.session_state["hub_country"] = "All"
    st.session_state["hub_city"] = "All"
    st.session_state["hub_cuisines"] = []
    st.session_state["hub_rating"] = 0.0
    st.session_state["map_override_df"] = None
    st.session_state["map_override_label"] = None
    st.rerun()


def render_map_page() -> None:
    service, _ = load_services()

    render_offline_notice(service)
    render_page_header(
        "Find a table",
        "Search the map, then pick a place to see what is nearby.",
    )

    try:
        opts = cached_filter_options(service, st.session_state["cache_bust"])
    except Exception:
        render_error_state(
            "Could not load restaurant filters",
            "The restaurant index did not respond. Try again in a moment.",
            retry_key="map_opts_retry",
        )
        return

    # AI / destination override banner
    if st.session_state["map_override_df"] is not None:
        with st.container(key="map_ai_banner"):
            b_text, b_btn = st.columns([5, 1], vertical_alignment="center")
            label_text = "Showing concierge results"
            override_label = st.session_state.get("map_override_label") or ""
            if override_label.startswith("Destination:"):
                country_part = override_label.replace("Destination:", "").strip()
                label_text = f"Showing restaurants in {display_country_name(country_part)}"
            b_text.markdown(
                f'<p class="fg-banner-text">{html.escape(label_text)}</p>',
                unsafe_allow_html=True,
            )
            if b_btn.button("Clear", key="hub_clear_override", type="secondary", width="stretch"):
                st.session_state["map_override_df"] = None
                st.session_state["map_override_label"] = None
                st.rerun()

    # Filter bar: Restaurant name (widest), Country, City, Cuisines, More filters popover
    if "hub_rating" not in st.session_state:
        st.session_state["hub_rating"] = 0.0
    if "hub_show_route" not in st.session_state:
        st.session_state["hub_show_route"] = bool(st.session_state["journey_stops"])

    with st.container(key="map_filter_bar"):
        f_name, f_country, f_city, f_cuisines, f_more = st.columns(
            [2.0, 1.35, 1.2, 1.5, 1.5],
            vertical_alignment="bottom",
        )
        m_search = f_name.text_input(
            "Restaurant name",
            placeholder="Dishoom, Zuma, Kazoku",
            key="hub_name",
        )
        country_options = ["All"] + opts["countries"]
        m_country = f_country.selectbox(
            "Country",
            country_options,
            format_func=lambda x: "All" if x == "All" else display_country_name(x),
            key="hub_country",
        )
        city_options = ["All"] + cached_cities(service, m_country, st.session_state["cache_bust"])
        if st.session_state.get("hub_city") not in city_options:
            st.session_state["hub_city"] = "All"
        m_city = f_city.selectbox(
            "City",
            city_options,
            format_func=lambda x: "All" if x == "All" else x,
            key="hub_city",
        )
        m_cuisines = f_cuisines.multiselect(
            "Cuisines",
            opts["cuisines"],
            placeholder="Any cuisine",
            key="hub_cuisines",
        )

        active_more = int(st.session_state.get("hub_rating", 0.0) > 0) + int(
            bool(st.session_state.get("hub_show_route", False))
        )
        more_label = f"More filters ({active_more})" if active_more > 0 else "More filters"
        with f_more.popover(more_label, width="stretch"):
            m_rating = st.slider(
                "Minimum rating",
                min_value=0.0,
                max_value=5.0,
                step=0.1,
                key="hub_rating",
            )
            show_route = st.checkbox(
                "Overlay journey route",
                key="hub_show_route",
            )

    # Fetch matching restaurants
    try:
        if st.session_state["map_override_df"] is not None:
            map_df = st.session_state["map_override_df"]
        else:
            with st.spinner("Finding restaurants"):
                map_df = service.search_restaurants(
                    SearchParams(
                        country=m_country,
                        city=m_city,
                        cuisines=m_cuisines,
                        min_rating=m_rating if m_rating > 0 else None,
                        search_query=m_search.strip() or None,
                    ),
                    sort_by="rating",
                )
    except Exception:
        render_error_state(
            "Could not search restaurants",
            "The search query failed. Try again or reset your filters.",
            retry_key="map_search_retry",
        )
        return

    # 65% map / 35% detail panel
    map_col, detail_col = st.columns([65, 35], gap="large")

    with map_col:
        fig, total_valid, shown_count = build_map_figure(
            map_df,
            selected=st.session_state["selected_restaurant"],
            route_stops=st.session_state["journey_stops"] if show_route else None,
            height=MAP_HEIGHT_DESKTOP,
        )

        if fig is not None:
            if total_valid > LIMITS["map_markers"]:
                caption_text = f"Showing the {LIMITS['map_markers']:,} highest rated of {total_valid:,}"
            else:
                noun = "restaurant" if total_valid == 1 else "restaurants"
                caption_text = f"{total_valid:,} {noun}"

            st.markdown(
                f'<p class="fg-meta fg-tabular" style="margin:0 0 8px 0;">{html.escape(caption_text)}</p>',
                unsafe_allow_html=True,
            )

            with st.container(key="map_canvas_wrap"):
                event = st.plotly_chart(
                    fig,
                    width="stretch",
                    key="hub_main_map",
                    on_select="rerun",
                    selection_mode="points",
                    config={"displayModeBar": False, "scrollZoom": True},
                )

            # Text legend for the rating bands
            st.markdown(
                """
                <div class="fg-map-legend" aria-label="Map rating legend">
                    <span class="fg-legend-item"><span class="fg-legend-dot fg-legend-dot--high"></span>4.0 and up</span>
                    <span class="fg-legend-item"><span class="fg-legend-dot fg-legend-dot--mid"></span>3.0 to 3.9</span>
                    <span class="fg-legend-item"><span class="fg-legend-dot fg-legend-dot--low"></span>Below 3.0</span>
                    <span class="fg-legend-item"><span class="fg-legend-dot fg-legend-dot--unrated"></span>Not rated</span>
                    <span class="fg-legend-item"><span class="fg-legend-dot fg-legend-dot--selected"></span>Selected</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Handle marker click selection
            if event and getattr(event, "selection", None):
                points = event.selection.get("points", [])
                if points:
                    cdata = points[0].get("customdata")
                    clicked_id = cdata[0] if isinstance(cdata, (list, tuple)) and cdata else None
                    if clicked_id and clicked_id != st.session_state.get("_last_map_click_id"):
                        st.session_state["_last_map_click_id"] = clicked_id
                        for _, row in map_df.iterrows():
                            rd = row_to_dict(row)
                            if item_identity(rd) == clicked_id:
                                st.session_state["selected_restaurant"] = rd
                                st.rerun()
        else:
            render_empty_state(
                "No restaurants on this map",
                "None of the matching restaurants have map coordinates. Reset the filters to see the full collection.",
                button_label="Reset filters",
                button_key="map_empty_reset",
                on_click=_reset_map_filters,
            )

    with detail_col:
        # Keyboard-accessible selector
        if not map_df.empty:
            top_list = map_df.head(150).reset_index(drop=True)
            option_labels = ["Choose a restaurant"]
            for _, row in top_list.iterrows():
                r_val = parse_rating(row.to_dict())
                r_txt = f"{r_val:.1f}" if r_val is not None else "Not rated"
                option_labels.append(f"{row['name']} ({row['city']}) — {r_txt}")

            current_sel = st.session_state["selected_restaurant"]
            current_idx = 0
            if current_sel:
                cur_id = item_identity(current_sel)
                for i, (_, row) in enumerate(top_list.iterrows(), start=1):
                    if item_identity(row_to_dict(row)) == cur_id:
                        current_idx = i
                        break

            chosen = st.selectbox(
                "Or choose from the list",
                option_labels,
                index=current_idx,
                key="hub_pick_rest",
            )
            if chosen != "Choose a restaurant":
                picked_idx = option_labels.index(chosen) - 1
                picked_dict = row_to_dict(top_list.iloc[picked_idx])
                if not current_sel or item_identity(current_sel) != item_identity(picked_dict):
                    st.session_state["selected_restaurant"] = picked_dict
                    st.rerun()

        sel: Dict[str, Any] | None = st.session_state["selected_restaurant"]
        if sel:
            render_restaurant_row(
                sel,
                key_prefix="hub_sel",
                show_actions=True,
                show_map_button=False,
            )

            dir_url = build_directions_url(sel)
            if dir_url:
                st.link_button(
                    "Get directions",
                    dir_url,
                    type="primary",
                    icon=":material/directions:",
                    width="stretch",
                )
            else:
                st.markdown(
                    '<p class="fg-meta">Directions are unavailable because coordinates and address are missing.</p>',
                    unsafe_allow_html=True,
                )

            # Nearby section
            if is_valid_coord(sel.get("latitude"), sel.get("longitude")):
                st.markdown('<h2 class="fg-panel-heading">Nearby</h2>', unsafe_allow_html=True)
                rad = st.select_slider(
                    "Radius (km)",
                    options=[0.5, 1.0, 3.0, 5.0, 10.0],
                    value=3.0,
                    key="hub_nearby_rad",
                )
                nearby_df = service.find_nearby_restaurants(
                    float(sel["latitude"]),
                    float(sel["longitude"]),
                    radius_km=float(rad),
                    exclude_name=sel.get("name"),
                    limit=5,
                )
                if nearby_df.empty:
                    st.markdown(
                        f'<p class="fg-meta">No other listed restaurants within {rad:g} km in a straight line.</p>',
                        unsafe_allow_html=True,
                    )
                else:
                    with st.container(key="nearby_list"):
                        for i, (_, nrow) in enumerate(nearby_df.iterrows()):
                            nd = row_to_dict(nrow)
                            nr = parse_rating(nd)
                            nr_txt = f"{nr:.1f}" if nr is not None else "Not rated"
                            dist_txt = f"{float(nd['straight_line_km']):.1f} km"
                            btn_label = f"{nr_txt}  ·  {nd.get('name', 'Unnamed')}  ·  {dist_txt}"
                            if st.button(btn_label, key=f"hub_nb_pick_{i}", width="stretch"):
                                st.session_state["selected_restaurant"] = nd
                                st.rerun()
        else:
            render_empty_state(
                "Pick a restaurant",
                "Select a marker on the map or choose a place from the list above to read its details and see what is nearby.",
            )
