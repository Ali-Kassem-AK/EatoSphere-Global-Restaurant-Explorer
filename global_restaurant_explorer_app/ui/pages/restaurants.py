"""Restaurants page — Filter by place, taste and budget."""

import html
import math

import pandas as pd
import streamlit as st

from backend import SearchParams
from ui.components import (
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
    load_services,
)

SORT_OPTIONS = {
    "rating": "Highest rated",
    "votes": "Most votes",
    "cost_low": "Price low to high",
    "cost_high": "Price high to low",
    "name": "Name",
}


def _reset_explorer_filters() -> None:
    st.session_state.update(
        {
            "exp_country": "All",
            "exp_city": "All",
            "exp_cuisines": [],
            "exp_rating": 0.0,
            "exp_name": "",
            "exp_locality": "",
            "exp_max_cost": 0,
            "exp_page": 1,
            "_exp_filter_sig": None,
        }
    )
    st.rerun()


def render_restaurants_page() -> None:
    service, _ = load_services()

    render_offline_notice(service)
    render_page_header("Restaurants", "Filter by place, taste and budget.")

    try:
        opts = cached_filter_options(service, st.session_state["cache_bust"])
    except Exception:
        render_error_state(
            "Could not load restaurant filters",
            "The restaurant index did not respond. Try again in a moment.",
            retry_key="exp_opts_retry",
        )
        return

    # Desktop: 280px filter column on left, results on right; stacks above results on phones
    filter_col, results_col = st.columns([280, 900], gap="large")

    with filter_col:
        with st.expander("Filters", expanded=True):
            # Order: Name, Country, City, Locality, Cuisines, Minimum rating, Max cost for two, Reset filters
            name_val = st.text_input(
                "Name",
                value=st.session_state["exp_name"],
                placeholder="Dishoom, Zuma, Kazoku",
                key="ex_name_input",
            )
            st.session_state["exp_name"] = name_val

            country_opts = ["All"] + opts["countries"]
            if st.session_state["exp_country"] not in country_opts:
                st.session_state["exp_country"] = "All"
            sel_country = st.selectbox(
                "Country",
                country_opts,
                index=country_opts.index(st.session_state["exp_country"]),
                format_func=lambda x: "All" if x == "All" else display_country_name(x),
                key="ex_country_input",
            )
            if sel_country != st.session_state["exp_country"]:
                st.session_state["exp_country"] = sel_country
                st.session_state["exp_city"] = "All"
                if sel_country == "All":
                    st.session_state["exp_max_cost"] = 0

            city_opts = ["All"] + cached_cities(
                service, st.session_state["exp_country"], st.session_state["cache_bust"]
            )
            if st.session_state["exp_city"] not in city_opts:
                st.session_state["exp_city"] = "All"
            sel_city = st.selectbox(
                "City",
                city_opts,
                index=city_opts.index(st.session_state["exp_city"]),
                key="ex_city_input",
            )
            st.session_state["exp_city"] = sel_city

            loc_val = st.text_input(
                "Locality",
                value=st.session_state["exp_locality"],
                placeholder="Zamalek, Covent Garden",
                key="ex_loc_input",
            )
            st.session_state["exp_locality"] = loc_val

            valid_cuis = [c for c in st.session_state["exp_cuisines"] if c in opts["cuisines"]]
            sel_cuis = st.multiselect(
                "Cuisines",
                opts["cuisines"],
                default=valid_cuis,
                placeholder="Any cuisine",
                key="ex_cuis_input",
            )
            st.session_state["exp_cuisines"] = sel_cuis

            sel_rtg = st.slider(
                "Minimum rating",
                min_value=0.0,
                max_value=5.0,
                value=float(st.session_state["exp_rating"]),
                step=0.1,
                key="ex_rtg_input",
            )
            st.session_state["exp_rating"] = sel_rtg

            country_chosen = st.session_state["exp_country"] != "All"
            max_cost_val = st.number_input(
                "Max cost for two",
                min_value=0,
                value=int(st.session_state["exp_max_cost"]) if country_chosen else 0,
                step=50,
                disabled=not country_chosen,
                help="Choose a country first. Prices use different currencies.",
                key="ex_cost_input",
            )
            st.session_state["exp_max_cost"] = int(max_cost_val) if country_chosen else 0
            if not country_chosen:
                st.markdown(
                    '<p class="fg-meta" style="margin-top:-8px;">Choose a country first. Prices use different currencies.</p>',
                    unsafe_allow_html=True,
                )

            if st.button("Reset filters", key="ex_reset", type="tertiary"):
                _reset_explorer_filters()

    # Reset to page 1 when any filter changes
    filter_sig = (
        st.session_state["exp_name"].strip(),
        st.session_state["exp_country"],
        st.session_state["exp_city"],
        st.session_state["exp_locality"].strip(),
        tuple(st.session_state["exp_cuisines"]),
        float(st.session_state["exp_rating"]),
        int(st.session_state["exp_max_cost"]),
    )
    prev_sig = st.session_state.get("_exp_filter_sig")
    if prev_sig is not None and prev_sig != filter_sig:
        st.session_state["exp_page"] = 1
    st.session_state["_exp_filter_sig"] = filter_sig

    with results_col:
        try:
            with st.spinner("Finding restaurants"):
                res_df = service.search_restaurants(
                    SearchParams(
                        country=st.session_state["exp_country"],
                        city=st.session_state["exp_city"],
                        locality=st.session_state["exp_locality"].strip() or None,
                        cuisines=st.session_state["exp_cuisines"],
                        min_rating=st.session_state["exp_rating"]
                        if st.session_state["exp_rating"] > 0
                        else None,
                        max_cost_for_two=st.session_state["exp_max_cost"]
                        if (st.session_state["exp_max_cost"] > 0 and st.session_state["exp_country"] != "All")
                        else None,
                        search_query=st.session_state["exp_name"].strip() or None,
                    ),
                    sort_by=st.session_state["exp_sort"],
                )
        except Exception:
            render_error_state(
                "Could not load restaurants",
                "The search query failed. Try again or reset your filters.",
                retry_key="exp_search_retry",
            )
            return

        # Results bar: count, Sort by, view switch (List, Table), Export CSV
        noun = "restaurant" if len(res_df) == 1 else "restaurants"
        r_count, r_sort, r_view, r_csv = st.columns([1.4, 1.8, 1.3, 1.3], vertical_alignment="bottom")
        r_count.markdown(
            f'<p class="fg-meta fg-tabular" style="margin:0 0 10px 0;font-size:14px;color:var(--ink);font-weight:500;">{len(res_df):,} {noun}</p>',
            unsafe_allow_html=True,
        )

        sort_keys = list(SORT_OPTIONS.keys())
        cur_sort = st.session_state["exp_sort"] if st.session_state["exp_sort"] in sort_keys else "rating"
        chosen_sort = r_sort.selectbox(
            "Sort by",
            sort_keys,
            index=sort_keys.index(cur_sort),
            format_func=lambda k: SORT_OPTIONS[k],
            key="ex_sort_input",
        )
        if chosen_sort != st.session_state["exp_sort"]:
            st.session_state["exp_sort"] = chosen_sort
            st.session_state["exp_page"] = 1
            st.rerun()

        view_mode = r_view.radio(
            "View",
            ["List", "Table"],
            horizontal=True,
            key="ex_view_mode",
        )

        r_csv.download_button(
            "Export CSV",
            res_df.to_csv(index=False).encode("utf-8"),
            "eatosphere_results.csv",
            "text/csv",
            type="secondary",
            disabled=res_df.empty,
            width="stretch",
        )

        if res_df.empty:
            render_empty_state(
                "No matching restaurants",
                "Try loosening your rating, cuisine, or location filters to see more places.",
                button_label="Reset filters",
                button_key="exp_empty_reset",
                on_click=_reset_explorer_filters,
            )
            return

        page_size = 8
        total_pages = max(1, math.ceil(len(res_df) / page_size))
        cur_page = max(1, min(int(st.session_state["exp_page"]), total_pages))
        st.session_state["exp_page"] = cur_page
        page_df = res_df.iloc[(cur_page - 1) * page_size : cur_page * page_size]

        if view_mode == "List":
            for idx, (_, row) in enumerate(page_df.iterrows()):
                render_restaurant_row(
                    row,
                    key_prefix=f"ex_{cur_page}_{idx}",
                    show_actions=True,
                    show_map_button=True,
                )
        else:
            table_cols = [
                c
                for c in [
                    "name",
                    "country",
                    "city",
                    "locality",
                    "cuisines",
                    "rating",
                    "votes",
                    "avg_cost_for_two",
                    "currency",
                ]
                if c in page_df.columns
            ]
            tdf = page_df[table_cols].copy()
            if "country" in tdf.columns:
                tdf["country"] = tdf["country"].apply(lambda x: display_country_name(str(x)) if pd.notna(x) else "")
            if "rating" in tdf.columns:
                tdf["rating"] = pd.to_numeric(tdf["rating"], errors="coerce").apply(
                    lambda v: v if pd.notna(v) and v > 0 else None
                )
            st.dataframe(
                tdf,
                width="stretch",
                hide_index=True,
                column_config={
                    "name": st.column_config.TextColumn("Name"),
                    "country": st.column_config.TextColumn("Country"),
                    "city": st.column_config.TextColumn("City"),
                    "locality": st.column_config.TextColumn("Locality"),
                    "cuisines": st.column_config.TextColumn("Cuisines"),
                    "rating": st.column_config.NumberColumn("Rating", format="%.1f"),
                    "votes": st.column_config.NumberColumn("Votes", format="%d"),
                    "avg_cost_for_two": st.column_config.NumberColumn("Price for two", format="%d"),
                    "currency": st.column_config.TextColumn("Currency"),
                },
            )

        # Pagination below: Previous, "Page 2 of 40", Next
        p_prev, p_mid, p_next = st.columns([1, 2, 1], vertical_alignment="center")
        if p_prev.button(
            "Previous",
            key="exp_prev_page",
            type="secondary",
            disabled=cur_page <= 1,
            width="stretch",
        ):
            st.session_state["exp_page"] = cur_page - 1
            st.rerun()

        p_mid.markdown(
            f'<p class="fg-page-indicator">{html.escape(f"Page {cur_page} of {total_pages}")}</p>',
            unsafe_allow_html=True,
        )

        if p_next.button(
            "Next",
            key="exp_next_page",
            type="secondary",
            disabled=cur_page >= total_pages,
            width="stretch",
        ):
            st.session_state["exp_page"] = cur_page + 1
            st.rerun()
