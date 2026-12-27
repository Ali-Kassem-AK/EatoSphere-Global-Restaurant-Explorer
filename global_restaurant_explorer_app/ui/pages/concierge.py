"""Concierge page — Ask for a dish, a city or a short food route."""

import html

import pandas as pd
import streamlit as st

from ui.components import (
    render_error_state,
    render_offline_notice,
    render_page_header,
    render_restaurant_row,
)
from ui.state import load_services, navigate_to, row_to_dict

EXAMPLE_PROMPTS = [
    ("Italian in Cairo under 700", "Find Italian restaurants in Cairo under 700"),
    ("Top Indian in London", "Top rated Indian restaurants in London"),
    ("3-stop food journey in Dubai", "Build a 3 stops food journey in Dubai"),
    ("Food culture in Egypt", "What traditional food culture should I try in Egypt?"),
]


def render_concierge_page() -> None:
    service, nlp_service = load_services()

    render_offline_notice(service)
    render_page_header(
        "Ask the concierge",
        "Ask for a dish, a city or a short food route.",
    )

    with st.container(key="concierge_thread"):
        quick_prompt = None

        # Four example prompts shown only before the first message
        if not st.session_state["ai_messages"]:
            with st.container(key="concierge_examples"):
                c1, c2 = st.columns(2, gap="small")
                for idx, (label, prompt_text) in enumerate(EXAMPLE_PROMPTS):
                    col = c1 if idx % 2 == 0 else c2
                    if col.button(label, key=f"concierge_ex_{idx}", type="secondary", width="stretch"):
                        quick_prompt = prompt_text

        user_msg = st.chat_input("Ask for a dish, a city, or a short food route")
        active_prompt = quick_prompt or user_msg

        if active_prompt:
            st.session_state["ai_messages"].append({"role": "user", "content": active_prompt})
            try:
                with st.spinner("Reading your request"):
                    resp = nlp_service.concierge_respond(
                        active_prompt,
                        last_results=st.session_state["ai_last_df"],
                        selected_restaurant=st.session_state["selected_restaurant"],
                    )
                if resp.get("results") is not None and not resp["results"].empty:
                    st.session_state["ai_last_df"] = resp["results"]
                st.session_state["ai_messages"].append({"role": "assistant", "payload": resp})
                st.rerun()
            except Exception:
                st.session_state["ai_messages"].pop()
                render_error_state(
                    "Could not answer your request",
                    "The concierge encountered a problem reading your query. Try again.",
                    retry_key="concierge_retry",
                )

        if st.session_state["ai_messages"]:
            if st.button("Clear conversation", key="ai_clear_chat", type="tertiary"):
                st.session_state["ai_messages"] = []
                st.session_state["ai_last_df"] = None
                st.rerun()

        for m_idx, msg in enumerate(st.session_state["ai_messages"]):
            if msg["role"] == "user":
                with st.chat_message("user", avatar=":material/person:"):
                    st.markdown(f'<div class="fg-user-msg">{html.escape(str(msg["content"]))}</div>', unsafe_allow_html=True)
            else:
                payload = msg["payload"]
                with st.chat_message("assistant", avatar=":material/restaurant:"):
                    st.markdown(payload["message"])

                    with st.expander("How this was searched", expanded=False):
                        st.markdown(
                            f'<p class="fg-meta">Engine: {html.escape(str(payload.get("engine", "Unknown")))} · '
                            f'Intent: {html.escape(str(payload.get("intent", "search")))}</p>',
                            unsafe_allow_html=True,
                        )
                        params_obj = payload.get("params")
                        if params_obj is not None and hasattr(params_obj, "model_dump"):
                            st.json(params_obj.model_dump(exclude_none=True))

                    res: pd.DataFrame | None = payload.get("results")
                    if res is not None and not res.empty:
                        has_itinerary = payload.get("itinerary") is not None and not payload["itinerary"].empty
                        with st.container(horizontal=True, gap="small", key=f"concierge_act_{m_idx}"):
                            if st.button(
                                "Show on map",
                                key=f"ai_to_map_{m_idx}",
                                type="secondary",
                                icon=":material/map:",
                            ):
                                st.session_state["map_override_df"] = res
                                st.session_state["map_override_label"] = f"Concierge ({payload.get('intent', 'search')})"
                                navigate_to("map")

                            if has_itinerary:
                                if st.button(
                                    "Use this itinerary",
                                    key=f"ai_to_jrn_{m_idx}",
                                    type="primary",
                                ):
                                    st.session_state["journey_stops"] = [
                                        row_to_dict(r) for _, r in payload["itinerary"].iterrows()
                                    ]
                                    navigate_to("journey")

                        for r_i, (_, row) in enumerate(res.head(6).iterrows()):
                            render_restaurant_row(
                                row,
                                key_prefix=f"ai_{m_idx}_{r_i}",
                                show_actions=True,
                                show_map_button=True,
                            )
