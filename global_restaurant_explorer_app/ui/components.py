"""Reusable Field Guide UI components.

Every data value rendered into HTML is escaped with html.escape().
No hex colour values appear in this file; all styling uses ui/tokens.css classes.
"""

import html
from typing import Any, Callable, Dict, Optional, Sequence, Tuple

import pandas as pd
import streamlit as st

from ui.state import add_unique, display_country_name, is_in_collection, navigate_to, row_to_dict
from ui.theme import LIMITS, load_tokens_css, rating_band_css_class


def inject_styles() -> None:
    """Inject the single design-token stylesheet once per run."""
    st.markdown(f"<style>{load_tokens_css()}</style>", unsafe_allow_html=True)


def render_offline_notice(service: Any) -> None:
    """Show one quiet ochre line at the top of each page when running on sample data."""
    if not getattr(service, "using_mysql", False):
        st.markdown(
            '<p class="fg-offline-notice">Showing the offline sample data.</p>',
            unsafe_allow_html=True,
        )


def render_page_header(title: str, subtitle: str) -> None:
    """Display title (single h1), one sentence in ink-2, and 1px rule with 24px below."""
    markup = (
        '<header class="fg-page-header">'
        f"<h1>{html.escape(title)}</h1>"
        f"<p>{html.escape(subtitle)}</p>"
        "</header>"
    )
    st.markdown(markup, unsafe_allow_html=True)


def format_price(row: Dict[str, Any]) -> str:
    """Format price as '450 EGP for two' using row currency, or 'Price not listed'."""
    cost = row.get("avg_cost_for_two")
    if pd.isna(cost):
        return "Price not listed"
    try:
        val = float(cost)
    except (TypeError, ValueError):
        return "Price not listed"
    if val <= 0:
        return "Price not listed"
    cur = str(row.get("currency") or "").strip()
    num = f"{int(val):,}" if val.is_integer() else f"{val:,.2f}"
    if cur:
        return f"{num} {cur} for two"
    return f"{num} for two"


def format_votes(row: Dict[str, Any]) -> str:
    """Format vote count as '314 votes', or empty string if missing/zero."""
    votes = row.get("votes")
    if pd.isna(votes):
        return ""
    try:
        n = int(votes)
    except (TypeError, ValueError):
        return ""
    if n <= 0:
        return ""
    return f"{n:,} {'vote' if n == 1 else 'votes'}"


def parse_rating(row: Dict[str, Any]) -> Optional[float]:
    """Return numeric rating if > 0, else None."""
    raw = row.get("rating")
    if pd.isna(raw):
        return None
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return None
    return val if val > 0 else None


def render_restaurant_row(
    row: Any,
    key_prefix: str,
    show_actions: bool = True,
    show_map_button: bool = True,
) -> None:
    """Render the typographic restaurant row with rating column, details, and one-line actions."""
    r = row_to_dict(row)
    name = html.escape(str(r.get("name") or "Unnamed restaurant"))
    cuisines = html.escape(str(r.get("cuisines") or "Cuisines not listed"))

    locality = str(r.get("locality") or "").strip()
    city = str(r.get("city") or "").strip()
    country = display_country_name(str(r.get("country") or "").strip())
    loc_parts = [p for p in (locality, city, country) if p]
    location_line = html.escape(", ".join(loc_parts)) if loc_parts else "Location not listed"

    price_str = format_price(r)
    votes_str = format_votes(r)
    facts_parts = [price_str] + ([votes_str] if votes_str else [])
    facts_line = html.escape(" · ".join(facts_parts))

    address = str(r.get("address") or "").strip()
    address_html = f'<p class="fg-row-address">{html.escape(address)}</p>' if address else ""

    dist_html = ""
    if "straight_line_km" in r and pd.notna(r["straight_line_km"]):
        try:
            d_val = float(r["straight_line_km"])
            dist_html = f'<p class="fg-row-dist">{d_val:.1f} km away in a straight line</p>'
        except (TypeError, ValueError):
            pass

    rating_val = parse_rating(r)
    rating_cls = rating_band_css_class(rating_val)
    if rating_val is not None:
        rating_html = (
            f'<div class="fg-rating-num {rating_cls}">{rating_val:.1f}</div>'
            '<div class="fg-rating-sub">out of 5</div>'
        )
    else:
        rating_html = '<div class="fg-rating--unrated">Not rated</div>'

    markup = (
        '<article class="fg-row">'
        f'<div class="fg-row-rating">{rating_html}</div>'
        '<div class="fg-row-body">'
        f'<h3 class="fg-row-name">{name}</h3>'
        f'<p class="fg-row-cuisines">{cuisines}</p>'
        f'<p class="fg-row-meta">{location_line}</p>'
        f'<p class="fg-row-facts">{facts_line}</p>'
        f"{address_html}"
        f"{dist_html}"
        "</div>"
        "</article>"
    )
    st.markdown(markup, unsafe_allow_html=True)

    if show_actions:
        in_journey = is_in_collection("journey_stops", r)
        in_saved = is_in_collection("favorites", r)
        in_compare = is_in_collection("compare_list", r)

        with st.container(horizontal=True, gap="small", key=f"actions_{key_prefix}"):
            if show_map_button:
                if st.button(
                    "Show on map",
                    key=f"{key_prefix}_map",
                    type="secondary",
                    icon=":material/map:",
                ):
                    st.session_state["selected_restaurant"] = r
                    navigate_to("map")

            if st.button(
                "In journey" if in_journey else "Add to journey",
                key=f"{key_prefix}_jrn",
                type="secondary",
                disabled=in_journey,
            ):
                res = add_unique("journey_stops", r)
                if res == "added":
                    st.toast(f"Added {r.get('name', 'restaurant')} to your food journey.")
                    st.rerun()
                elif res == "limit":
                    st.toast(f"Food journey limit reached ({LIMITS['journey_stops']} stops maximum).")

            if st.button(
                "Saved" if in_saved else "Save",
                key=f"{key_prefix}_fav",
                type="tertiary",
                disabled=in_saved,
            ):
                res = add_unique("favorites", r)
                if res == "added":
                    st.toast(f"Saved {r.get('name', 'restaurant')}.")
                    st.rerun()
                elif res == "limit":
                    st.toast(f"Saved places limit reached ({LIMITS['favorites']} places maximum).")

            if st.button(
                "In compare" if in_compare else "Compare",
                key=f"{key_prefix}_cmp",
                type="tertiary",
                disabled=in_compare,
            ):
                res = add_unique("compare_list", r)
                if res == "added":
                    st.toast(f"Added {r.get('name', 'restaurant')} to compare.")
                    st.rerun()
                elif res == "limit":
                    st.toast(f"Compare limit reached ({LIMITS['compare_list']} restaurants maximum).")


def render_key_figures(items: Sequence[Tuple[str, str, Optional[str]]]) -> None:
    """Render an unboxed row of key figures separated by 1px vertical rules."""
    cells = []
    for val, label, meta in items:
        meta_html = f'<p class="fg-figure-meta">{html.escape(meta)}</p>' if meta else ""
        cells.append(
            '<div class="fg-figure">'
            f'<p class="fg-figure-val{" fg-figure-val--text" if len(val) > 10 else ""}">{html.escape(val)}</p>'
            f'<p class="fg-figure-label">{html.escape(label)}</p>'
            f"{meta_html}"
            "</div>"
        )
    st.markdown(f'<div class="fg-figures">{"".join(cells)}</div>', unsafe_allow_html=True)


def render_empty_state(
    title: str,
    description: str,
    button_label: Optional[str] = None,
    button_key: Optional[str] = None,
    on_click: Optional[Callable[[], None]] = None,
) -> bool:
    """Left-aligned empty state inside a dashed rule border with optional fix button."""
    markup = (
        '<div class="fg-empty">'
        f"<h3>{html.escape(title)}</h3>"
        f"<p>{html.escape(description)}</p>"
        "</div>"
    )
    st.markdown(markup, unsafe_allow_html=True)
    if button_label and button_key:
        if st.button(button_label, key=button_key, type="secondary"):
            if on_click is not None:
                on_click()
            return True
    return False


def render_error_state(what_failed: str, what_to_do: str, retry_key: str) -> None:
    """Display a clear error message with a Try again button (never a traceback)."""
    markup = (
        '<div class="fg-error" role="alert">'
        f'<p class="fg-error-title">{html.escape(what_failed)}</p>'
        f'<p class="fg-error-body">{html.escape(what_to_do)}</p>'
        "</div>"
    )
    st.markdown(markup, unsafe_allow_html=True)
    if st.button("Try again", key=retry_key, type="secondary"):
        st.rerun()


def render_sidebar_footer(service: Any, nlp_service: Any) -> None:
    """Render the collapsed System status expander at the bottom of the sidebar."""
    with st.sidebar:
        with st.expander("System status", expanded=False):
            if getattr(service, "using_mysql", False):
                st.markdown(
                    '<p class="fg-status-line">Database: <span class="fg-status-ok">Connected</span></p>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<p class="fg-status-line">Database: <span class="fg-status-warn">Offline sample data</span></p>',
                    unsafe_allow_html=True,
                )

            if getattr(nlp_service, "client", None):
                model = html.escape(str(getattr(nlp_service, "model_id", "Connected")))
                st.markdown(
                    f'<p class="fg-status-line">Concierge: <span class="fg-status-ok">{model}</span></p>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<p class="fg-status-line">Concierge: <span class="fg-status-warn">Rule-based fallback</span></p>',
                    unsafe_allow_html=True,
                )

            if st.button("Refresh data", key="sidebar_refresh_data", type="secondary", width="stretch"):
                service._base_df_cache = None
                st.cache_data.clear()
                st.session_state["cache_bust"] += 1
                st.rerun()
