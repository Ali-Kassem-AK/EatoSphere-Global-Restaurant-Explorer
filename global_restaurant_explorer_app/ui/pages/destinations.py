"""Destinations page — Cultural profiles and top-rated tables by country."""

import html

import streamlit as st

from ui.components import (
    render_empty_state,
    render_error_state,
    render_key_figures,
    render_offline_notice,
    render_page_header,
    render_restaurant_row,
)
from ui.state import (
    cached_filter_options,
    display_country_name,
    load_services,
    navigate_to,
)


def render_destinations_page() -> None:
    service, _ = load_services()

    render_offline_notice(service)
    render_page_header(
        "Destinations",
        "Read each country's dining traditions, dishes to try, and highest rated restaurants.",
    )

    try:
        opts = cached_filter_options(service, st.session_state["cache_bust"])
    except Exception:
        render_error_state(
            "Could not load destinations",
            "The country list did not load. Try again in a moment.",
            retry_key="dest_opts_retry",
        )
        return

    countries = opts["countries"]
    if not countries:
        render_empty_state(
            "No destinations available",
            "No countries are listed in the current dataset.",
        )
        return

    cur_dest = st.session_state["selected_destination"]
    default_idx = countries.index(cur_dest) if cur_dest in countries else 0

    sel_col, _ = st.columns([1.4, 2.6])
    sel_dest = sel_col.selectbox(
        "Country",
        countries,
        index=default_idx,
        format_func=display_country_name,
        key="dest_selector",
    )
    st.session_state["selected_destination"] = sel_dest
    shown_country = display_country_name(sel_dest)

    profile = service.get_destination_profile(sel_dest)
    cult = profile["culture"]

    # Solid fig hero panel (ignoring gradient and accent values in backend.py)
    hero_markup = (
        '<section class="fg-dest-hero">'
        f"<h2>{html.escape(shown_country)}</h2>"
        f'<p class="fg-dest-tagline">{html.escape(cult["tagline"])}</p>'
        f'<p class="fg-dest-tradition">{html.escape(cult["dining_tradition"])}</p>'
        f'<p class="fg-dest-attrib">{html.escape(cult["attribution"])}</p>'
        "</section>"
    )
    st.markdown(hero_markup, unsafe_allow_html=True)

    # Key figures: restaurants, cities (name top three), average rating, leading cuisines (names, not count)
    top_cities_meta = ", ".join(profile["top_cities"][:3]) if profile["top_cities"] else "None listed"
    leading_cuisines_text = ", ".join(profile["top_cuisines"][:3]) if profile["top_cuisines"] else "Not listed"
    avg_rating_txt = f"{profile['avg_rating']:.1f}" if profile["avg_rating"] > 0 else "Not rated"

    render_key_figures(
        [
            (f"{profile['count']:,}", "Restaurants", None),
            (f"{profile['city_count']:,}", "Cities", top_cities_meta),
            (avg_rating_txt, "Average rating", "out of 5" if profile["avg_rating"] > 0 else None),
            (leading_cuisines_text, "Leading cuisines", None),
        ]
    )

    # Dishes to try: two-column list with thin rules, no pills
    st.markdown("<h2>Dishes to try</h2>", unsafe_allow_html=True)
    dishes = cult.get("signature_dishes") or []
    if dishes:
        items_html = "".join(f"<li>{html.escape(d)}</li>" for d in dishes)
        st.markdown(f'<ul class="fg-ruled-list">{items_html}</ul>', unsafe_allow_html=True)

    # Action buttons
    with st.container(horizontal=True, gap="small", key="dest_actions"):
        if st.button(
            f"See all restaurants in {shown_country}",
            key="dest_see_all",
            type="primary",
        ):
            st.session_state["exp_country"] = sel_dest
            st.session_state["exp_city"] = "All"
            st.session_state["exp_page"] = 1
            navigate_to("restaurants")

        if st.button(
            "Show on map",
            key="dest_show_map",
            type="secondary",
            icon=":material/map:",
        ):
            st.session_state["map_override_df"] = profile["df"]
            st.session_state["map_override_label"] = f"Destination: {sel_dest}"
            navigate_to("map")

    # Highest rated: six restaurant rows in two columns
    st.markdown("<h2>Highest rated</h2>", unsafe_allow_html=True)
    top_dest = profile["df"].sort_values(by="rating", ascending=False).head(6)
    if top_dest.empty:
        render_empty_state(
            f"No restaurants listed in {shown_country}",
            "Choose another country above to view its highest rated tables.",
        )
    else:
        col_l, col_r = st.columns(2, gap="medium")
        for idx, (_, row) in enumerate(top_dest.iterrows()):
            with (col_l if idx % 2 == 0 else col_r):
                render_restaurant_row(
                    row,
                    key_prefix=f"dest_{sel_dest}_{idx}",
                    show_actions=True,
                    show_map_button=True,
                )
