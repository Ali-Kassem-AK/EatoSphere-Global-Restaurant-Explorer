"""EatoSphere — Printed Field Guide entry point and navigation shell."""

import streamlit as st

from ui.components import inject_styles, render_sidebar_footer
from ui.pages.concierge import render_concierge_page
from ui.pages.dashboard import render_dashboard_page
from ui.pages.destinations import render_destinations_page
from ui.pages.journey import render_journey_page
from ui.pages.map import render_map_page
from ui.pages.pipeline import render_pipeline_page
from ui.pages.restaurants import render_restaurants_page
from ui.pages.saved import render_saved_page
from ui.state import init_state, load_services

st.set_page_config(
    page_title="EatoSphere — Restaurant Field Guide",
    layout="wide",
    initial_sidebar_state="auto",
)

inject_styles()
init_state()
service, nlp_service = load_services()

# Dynamic plain-form counts in navigation labels
journey_count = len(st.session_state["journey_stops"])
saved_count = len(st.session_state["favorites"])
journey_label = f"Food journey ({journey_count})" if journey_count else "Food journey"
saved_label = f"Saved ({saved_count})" if saved_count else "Saved"

page_map = st.Page(render_map_page, title="Map", icon=":material/map:", url_path="map", default=True)
page_restaurants = st.Page(render_restaurants_page, title="Restaurants", icon=":material/restaurant:", url_path="restaurants")
page_destinations = st.Page(render_destinations_page, title="Destinations", icon=":material/public:", url_path="destinations")
page_journey = st.Page(render_journey_page, title=journey_label, icon=":material/route:", url_path="journey")
page_saved = st.Page(render_saved_page, title=saved_label, icon=":material/bookmark:", url_path="saved")
page_concierge = st.Page(render_concierge_page, title="Concierge", icon=":material/chat:", url_path="concierge")
page_dashboard = st.Page(render_dashboard_page, title="Dashboard", icon=":material/bar_chart:", url_path="dashboard")
page_pipeline = st.Page(render_pipeline_page, title="Data pipeline", icon=":material/database:", url_path="pipeline")

st.session_state["_nav_pages"] = {
    "map": page_map,
    "restaurants": page_restaurants,
    "destinations": page_destinations,
    "journey": page_journey,
    "saved": page_saved,
    "concierge": page_concierge,
    "dashboard": page_dashboard,
    "pipeline": page_pipeline,
}

nav = st.navigation(
    {
        "Find": [page_map, page_restaurants, page_destinations],
        "Plan": [page_journey, page_saved],
        "Ask": [page_concierge],
        "Insights": [page_dashboard, page_pipeline],
    }
)

render_sidebar_footer(service, nlp_service)

nav.run()