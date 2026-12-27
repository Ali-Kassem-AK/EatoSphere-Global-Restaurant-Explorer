"""Shared cached backend services, session state, and cross-page navigation helpers."""

from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import streamlit as st

from backend import NLPService, RestaurantService
from ui.theme import LIMITS


@st.cache_resource
def load_services() -> Tuple[RestaurantService, NLPService]:
    svc = RestaurantService()
    nlp = NLPService(svc)
    return svc, nlp


@st.cache_data(ttl=120, show_spinner=False)
def cached_analytics(_svc: RestaurantService, _bust: int) -> Dict[str, Any]:
    return _svc.get_analytics()


@st.cache_data(ttl=120, show_spinner=False)
def cached_filter_options(_svc: RestaurantService, _bust: int) -> Dict[str, List[str]]:
    return _svc.get_filter_options()


@st.cache_data(ttl=120, show_spinner=False)
def cached_cities(_svc: RestaurantService, country: Optional[str], _bust: int) -> List[str]:
    return _svc.get_cities(country)


@st.cache_data(ttl=120, show_spinner=False)
def cached_telemetry(_svc: RestaurantService, _bust: int):
    return _svc.get_pipeline_telemetry()


def init_state() -> None:
    defaults: Dict[str, Any] = {
        "cache_bust": 0,
        "selected_restaurant": None,
        "favorites": [],
        "compare_list": [],
        "journey_stops": [],
        "selected_destination": "Egypt",
        "map_override_df": None,
        "map_override_label": None,
        "exp_country": "All",
        "exp_city": "All",
        "exp_cuisines": [],
        "exp_rating": 0.0,
        "exp_name": "",
        "exp_locality": "",
        "exp_max_cost": 0,
        "exp_sort": "rating",
        "exp_page": 1,
        "ai_messages": [],
        "ai_last_df": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def row_to_dict(row: Any) -> Dict[str, Any]:
    return row.to_dict() if hasattr(row, "to_dict") else dict(row)


def item_identity(item: Dict[str, Any]) -> str:
    return f"{item.get('name')}|{item.get('city')}"


def is_in_collection(state_key: str, item: Dict[str, Any]) -> bool:
    target = item_identity(item)
    return any(item_identity(existing) == target for existing in st.session_state.get(state_key, []))


def add_unique(state_key: str, item: Dict[str, Any]) -> str:
    """Add item to session collection. Returns 'added', 'exists', or 'limit'."""
    existing = st.session_state[state_key]
    max_items = LIMITS[state_key]
    if is_in_collection(state_key, item):
        return "exists"
    if len(existing) >= max_items:
        return "limit"
    existing.append(item)
    return "added"


def navigate_to(page_key: str) -> None:
    """Programmatically jump to a registered st.Page while preserving session state."""
    pages = st.session_state.get("_nav_pages", {})
    target = pages.get(page_key)
    if target is not None:
        st.switch_page(target)


def display_country_name(country: str) -> str:
    """Fix displayed spelling for Philippines while keeping the underlying data key."""
    if country == "Phillipines":
        return "Philippines"
    return country
