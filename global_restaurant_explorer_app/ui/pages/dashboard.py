"""Dashboard page — The collection at a glance."""

import streamlit as st

from ui.charts import build_horizontal_bar_chart
from ui.components import (
    render_empty_state,
    render_error_state,
    render_key_figures,
    render_offline_notice,
    render_page_header,
)
from ui.state import (
    cached_analytics,
    display_country_name,
    load_services,
    navigate_to,
)
from ui.theme import COLORS


def render_dashboard_page() -> None:
    service, _ = load_services()

    render_offline_notice(service)
    render_page_header(
        "The collection at a glance",
        "Coverage, leading cuisines, and country totals across the collection.",
    )

    try:
        stats = cached_analytics(service, st.session_state["cache_bust"])
    except Exception:
        render_error_state(
            "Could not load collection totals",
            "The analytics query did not respond. Try again in a moment.",
            retry_key="dash_retry",
        )
        return

    df_all = stats["df"]
    if df_all is None or df_all.empty:
        render_empty_state(
            "No collection data available",
            "Refresh the data from System status in the sidebar to try loading the index again.",
        )
        return

    # Five key figures
    render_key_figures(
        [
            (f"{stats['total_restaurants']:,}", "Restaurants", None),
            (f"{stats['total_countries']:,}", "Countries", f"{stats['total_cities']:,} cities"),
            (f"{stats['total_cuisines']:,}", "Cuisines", "Distinct categories"),
            (f"{stats['avg_rating']:.2f}", "Average rating", f"{stats['total_votes']:,} votes"),
            (f"{stats['valid_coords_count']:,}", "Geolocated", "Valid coordinates"),
        ]
    )

    # Country drill-down with "View restaurants"
    countries = sorted(df_all["country"].dropna().unique().tolist())
    d_sel, d_btn, _ = st.columns([2.2, 1.2, 2.6], vertical_alignment="bottom")
    drill_country = d_sel.selectbox(
        "Country drill-down",
        ["Choose a country"] + countries,
        format_func=lambda x: x if x == "Choose a country" else display_country_name(x),
        key="dash_drill_c",
    )
    if d_btn.button(
        "View restaurants",
        key="dash_view_rest",
        type="primary",
        disabled=drill_country == "Choose a country",
        width="stretch",
    ):
        st.session_state["exp_country"] = drill_country
        st.session_state["exp_city"] = "All"
        st.session_state["exp_page"] = 1
        navigate_to("restaurants")

    # Two horizontal bar charts stacked full width
    st.markdown("<h2>Top cuisines</h2>", unsafe_allow_html=True)
    top_cuisines = stats["top_cuisines"]
    if top_cuisines is not None and not top_cuisines.empty:
        fig_cuis = build_horizontal_bar_chart(
            top_cuisines,
            label_col="cuisine",
            value_col="restaurants",
            bar_color=COLORS["pomegranate"],
            height=360,
        )
        st.plotly_chart(
            fig_cuis,
            width="stretch",
            key="dash_chart_cuisines",
            config={"displayModeBar": False},
        )

    st.markdown("<h2>Restaurants by country</h2>", unsafe_allow_html=True)
    ctry_df = df_all["country"].value_counts().head(12).reset_index()
    ctry_df.columns = ["country", "restaurants"]
    ctry_df["country"] = ctry_df["country"].apply(display_country_name)
    if not ctry_df.empty:
        fig_ctry = build_horizontal_bar_chart(
            ctry_df,
            label_col="country",
            value_col="restaurants",
            bar_color=COLORS["sea"],
            height=340,
        )
        st.plotly_chart(
            fig_ctry,
            width="stretch",
            key="dash_chart_countries",
            config={"displayModeBar": False},
        )
