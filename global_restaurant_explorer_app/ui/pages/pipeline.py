"""Data pipeline page — Bronze, Silver, Gold telemetry, runs, and quarantined records."""

import html
from typing import Tuple

import pandas as pd
import streamlit as st

from ui.components import (
    render_empty_state,
    render_error_state,
    render_offline_notice,
    render_page_header,
)
from ui.state import cached_telemetry, load_services


def _status_word_and_class(raw_status: str) -> Tuple[str, str]:
    s = str(raw_status or "").strip()
    upper = s.upper()
    if upper == "SUCCESS":
        return "Success", "fg-status-ok"
    if "FAIL" in upper and "OK" not in upper:
        return "Failed", "fg-status-fail"
    if not s:
        return "No data", "fg-status-warn"
    readable = s.replace("_", " ").capitalize()
    return readable, "fg-status-warn"


def render_pipeline_page() -> None:
    service, _ = load_services()

    render_offline_notice(service)
    render_page_header(
        "Data pipeline",
        "Stored telemetry for raw ingestion, cleaned records, and the served index.",
    )

    try:
        runs_df, quarantine_df = cached_telemetry(service, st.session_state["cache_bust"])
    except Exception:
        render_error_state(
            "Could not load pipeline telemetry",
            "The telemetry tables did not respond. Try again in a moment.",
            retry_key="pipe_retry",
        )
        return

    latest = runs_df.iloc[0] if (runs_df is not None and not runs_df.empty) else None

    if latest is not None:
        bronze_val = f"{int(latest['rows_ingested']):,} rows" if pd.notna(latest.get("rows_ingested")) else "No data"
        silver_valid = int(latest["rows_silver"]) if pd.notna(latest.get("rows_silver")) else None
        silver_quar = int(latest["rows_quarantined"]) if pd.notna(latest.get("rows_quarantined")) else None
        silver_val = f"{silver_valid:,} valid" if silver_valid is not None else "No data"
        silver_meta = f"{silver_quar:,} quarantined" if silver_quar is not None else ""

        status_word, status_cls = _status_word_and_class(latest.get("status", ""))
        dur = latest.get("duration_sec")
        gold_meta = f"Completed in {int(dur)}s" if pd.notna(dur) else ""
        gold_metric = f'<span class="{status_cls}">{html.escape(status_word)}</span>'
    else:
        bronze_val = "No data"
        silver_val = "No data"
        silver_meta = ""
        gold_metric = "No data"
        gold_meta = ""

    stages_markup = (
        '<div class="fg-pipeline-stages">'
        '<div class="fg-stage">'
        '<p class="fg-stage-title">Bronze (raw)</p>'
        '<p class="fg-stage-sub">Source files ingested</p>'
        f'<p class="fg-stage-metric">{html.escape(bronze_val)}</p>'
        "</div>"
        '<div class="fg-stage-arrow" aria-hidden="true">&#8594;</div>'
        '<div class="fg-stage">'
        '<p class="fg-stage-title">Silver (cleaned)</p>'
        '<p class="fg-stage-sub">Validated and deduplicated</p>'
        f'<p class="fg-stage-metric">{html.escape(silver_val)}</p>'
        f'<p class="fg-meta">{html.escape(silver_meta)}</p>'
        "</div>"
        '<div class="fg-stage-arrow" aria-hidden="true">&#8594;</div>'
        '<div class="fg-stage">'
        '<p class="fg-stage-title">Gold (served)</p>'
        '<p class="fg-stage-sub">Indexed restaurant table</p>'
        f'<p class="fg-stage-metric">{gold_metric}</p>'
        f'<p class="fg-meta">{html.escape(gold_meta)}</p>'
        "</div>"
        "</div>"
    )
    st.markdown(stages_markup, unsafe_allow_html=True)

    st.markdown("<h2>Pipeline runs</h2>", unsafe_allow_html=True)
    if runs_df is not None and not runs_df.empty:
        rdf = runs_df.copy()
        if "status" in rdf.columns:
            rdf["status"] = rdf["status"].apply(lambda v: _status_word_and_class(v)[0])
        st.dataframe(
            rdf,
            width="stretch",
            hide_index=True,
            column_config={
                "run_id": st.column_config.TextColumn("Run ID"),
                "dag_id": st.column_config.TextColumn("Pipeline"),
                "status": st.column_config.TextColumn("Status"),
                "started_at": st.column_config.TextColumn("Started"),
                "duration_sec": st.column_config.NumberColumn("Duration (s)", format="%d"),
                "rows_ingested": st.column_config.NumberColumn("Rows ingested", format="%d"),
                "rows_silver": st.column_config.NumberColumn("Cleaned rows", format="%d"),
                "rows_quarantined": st.column_config.NumberColumn("Quarantined", format="%d"),
                "storage_backend": st.column_config.TextColumn("Storage"),
            },
        )
    else:
        render_empty_state(
            "No pipeline runs recorded",
            "Execution history will appear here once a batch run is stored.",
        )

    st.markdown("<h2>Quarantined records</h2>", unsafe_allow_html=True)
    if quarantine_df is not None and not quarantine_df.empty:
        st.dataframe(
            quarantine_df,
            width="stretch",
            hide_index=True,
            column_config={
                "batch_id": st.column_config.TextColumn("Batch"),
                "source": st.column_config.TextColumn("Source"),
                "raw_name": st.column_config.TextColumn("Restaurant name"),
                "restaurant_id": st.column_config.NumberColumn("Restaurant ID", format="%d"),
                "source_row_number": st.column_config.NumberColumn("Row number", format="%d"),
                "column_name": st.column_config.TextColumn("Column"),
                "issue_type": st.column_config.TextColumn("Issue"),
                "severity": st.column_config.TextColumn("Severity"),
                "original_value": st.column_config.TextColumn("Original value"),
                "details": st.column_config.TextColumn("Details"),
                "detected_at": st.column_config.TextColumn("Detected"),
            },
        )
    else:
        render_empty_state(
            "No quarantined records",
            "No data quality issues have been logged for recent batches.",
        )
