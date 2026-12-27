"""Saved page — Places, Compare, and Passport tabs."""

import html
from typing import Any, Dict, List

import pandas as pd
import streamlit as st

from ui.components import (
    format_price,
    format_votes,
    parse_rating,
    render_empty_state,
    render_key_figures,
    render_offline_notice,
    render_page_header,
    render_restaurant_row,
)
from ui.state import display_country_name, load_services, navigate_to


def _render_compare_table(cmps: List[Dict[str, Any]]) -> None:
    currencies = {str(x.get("currency") or "").strip() for x in cmps if str(x.get("currency") or "").strip()}
    if len(currencies) > 1:
        st.markdown(
            '<p class="fg-warning-note">These restaurants use different currencies, so prices are not compared directly.</p>',
            unsafe_allow_html=True,
        )

    ratings = [parse_rating(x) for x in cmps]
    valid_ratings = [r for r in ratings if r is not None]
    best_rating = max(valid_ratings) if len(valid_ratings) >= 2 else None

    header_cells = "<th></th>" + "".join(
        f"<th>{html.escape(str(x.get('name') or 'Unnamed'))}</th>" for x in cmps
    )

    # Rating row (highlight best rating with sand fill + "Highest")
    rating_cells = []
    for r in ratings:
        if r is None:
            rating_cells.append("<td>Not rated</td>")
        elif best_rating is not None and r == best_rating:
            rating_cells.append(
                f'<td class="fg-compare-best">{r:.1f} out of 5<span class="fg-compare-tag">Highest</span></td>'
            )
        else:
            rating_cells.append(f"<td>{r:.1f} out of 5</td>")

    votes_cells = [f"<td>{html.escape(format_votes(x) or 'Not listed')}</td>" for x in cmps]
    price_cells = [f"<td>{html.escape(format_price(x))}</td>" for x in cmps]
    cuis_cells = [f"<td>{html.escape(str(x.get('cuisines') or 'Not listed'))}</td>" for x in cmps]

    area_cells = []
    for x in cmps:
        parts = [
            str(x.get("locality") or "").strip(),
            str(x.get("city") or "").strip(),
            display_country_name(str(x.get("country") or "").strip()),
        ]
        area_txt = ", ".join(p for p in parts if p) or "Not listed"
        area_cells.append(f"<td>{html.escape(area_txt)}</td>")

    addr_cells = [f"<td>{html.escape(str(x.get('address') or 'Not listed'))}</td>" for x in cmps]

    rows_html = (
        f"<tr><th>Rating</th>{''.join(rating_cells)}</tr>"
        f"<tr><th>Votes</th>{''.join(votes_cells)}</tr>"
        f"<tr><th>Price</th>{''.join(price_cells)}</tr>"
        f"<tr><th>Cuisines</th>{''.join(cuis_cells)}</tr>"
        f"<tr><th>Area</th>{''.join(area_cells)}</tr>"
        f"<tr><th>Address</th>{''.join(addr_cells)}</tr>"
    )

    table_markup = (
        '<div class="fg-compare-wrap">'
        '<table class="fg-compare-table">'
        f"<thead><tr>{header_cells}</tr></thead>"
        f"<tbody>{rows_html}</tbody>"
        "</table>"
        "</div>"
    )
    st.markdown(table_markup, unsafe_allow_html=True)


def render_saved_page() -> None:
    service, _ = load_services()

    render_offline_notice(service)
    render_page_header(
        "Saved",
        "Keep places you want to try, compare them side by side, and view your passport.",
    )

    tab_places, tab_compare, tab_passport = st.tabs(["Places", "Compare", "Passport"])

    with tab_places:
        favs: List[Dict[str, Any]] = st.session_state["favorites"]
        if not favs:
            render_empty_state(
                "No saved places yet",
                "Use Save on any restaurant to keep it in this session.",
                button_label="Browse restaurants",
                button_key="saved_empty_browse",
                on_click=lambda: navigate_to("restaurants"),
            )
        else:
            st.markdown(
                '<p class="fg-meta" style="margin-bottom:16px;">Saved places stay in this browser session.</p>',
                unsafe_allow_html=True,
            )
            for i, item in enumerate(favs):
                render_restaurant_row(
                    item,
                    key_prefix=f"fav_{i}",
                    show_actions=True,
                    show_map_button=True,
                )
                if st.button("Remove from saved", key=f"rm_fav_{i}", type="tertiary"):
                    favs.pop(i)
                    st.rerun()

    with tab_compare:
        cmps: List[Dict[str, Any]] = st.session_state["compare_list"]
        if not cmps:
            render_empty_state(
                "Nothing to compare yet",
                "Use Compare on up to four restaurants to place them side by side.",
                button_label="Browse restaurants",
                button_key="cmp_empty_browse",
                on_click=lambda: navigate_to("restaurants"),
            )
        else:
            _render_compare_table(cmps)
            if st.button("Clear comparison", key="clear_cmp", type="tertiary"):
                st.session_state["compare_list"] = []
                st.rerun()

    with tab_passport:
        combined = st.session_state["favorites"] + st.session_state["journey_stops"]
        explored_countries = sorted(
            {
                display_country_name(str(x.get("country")))
                for x in combined
                if x.get("country") and pd.notna(x.get("country"))
            }
        )
        explored_cuisines = sorted(
            {
                c.strip()
                for x in combined
                for c in str(x.get("cuisines", "")).split(",")
                if c.strip()
            }
        )

        render_key_figures(
            [
                (str(len(st.session_state["favorites"])), "Saved places", "Current session"),
                (str(len(explored_countries)), "Countries", None),
                (str(len(explored_cuisines)), "Cuisines", None),
            ]
        )

        if not explored_countries and not explored_cuisines:
            render_empty_state(
                "Your passport is empty",
                "Save restaurants or add stops to your food journey to record countries and cuisines.",
                button_label="Browse restaurants",
                button_key="pass_empty_browse",
                on_click=lambda: navigate_to("restaurants"),
            )
        else:
            st.markdown("<h2>Countries</h2>", unsafe_allow_html=True)
            if explored_countries:
                c_html = "".join(f"<li>{html.escape(c)}</li>" for c in explored_countries)
                st.markdown(f'<ul class="fg-ruled-list">{c_html}</ul>', unsafe_allow_html=True)

            st.markdown("<h2>Cuisines</h2>", unsafe_allow_html=True)
            if explored_cuisines:
                cu_html = "".join(f"<li>{html.escape(c)}</li>" for c in explored_cuisines)
                st.markdown(f'<ul class="fg-ruled-list">{cu_html}</ul>', unsafe_allow_html=True)
