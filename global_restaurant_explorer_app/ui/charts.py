"""Plotly maps and charts styled strictly with Field Guide design tokens."""

from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import plotly.graph_objects as go

from backend import is_valid_coord
from ui.components import format_price
from ui.theme import COLORS, FONTS, LIMITS, MAP_HEIGHT_DESKTOP, MAP_STYLE


def _classify_rating_band(rating: Any) -> str:
    if pd.isna(rating):
        return "unrated"
    try:
        val = float(rating)
    except (TypeError, ValueError):
        return "unrated"
    if val <= 0:
        return "unrated"
    if val >= 4.0:
        return "high"
    if val >= 3.0:
        return "mid"
    return "low"


def build_map_figure(
    df: pd.DataFrame,
    selected: Optional[Dict[str, Any]] = None,
    route_stops: Optional[List[Dict[str, Any]]] = None,
    height: int = MAP_HEIGHT_DESKTOP,
) -> Tuple[Optional[go.Figure], int, int]:
    """Build the carto-positron map figure with three rating bands + unrated.

    Returns (figure_or_none, total_geolocated_count, plotted_count).
    """
    if df is None or df.empty or not {"latitude", "longitude"}.issubset(df.columns):
        return None, 0, 0

    vdf = df.copy()
    vdf["latitude"] = pd.to_numeric(vdf["latitude"], errors="coerce")
    vdf["longitude"] = pd.to_numeric(vdf["longitude"], errors="coerce")
    vdf = vdf.dropna(subset=["latitude", "longitude"])
    vdf = vdf[~((vdf["latitude"] == 0.0) & (vdf["longitude"] == 0.0))]
    vdf = vdf[vdf["latitude"].between(-90, 90) & vdf["longitude"].between(-180, 180)]
    total_valid = len(vdf)
    if total_valid == 0:
        return None, 0, 0

    if total_valid > LIMITS["map_markers"]:
        vdf = vdf.sort_values(by="rating", ascending=False).head(LIMITS["map_markers"])
    vdf = vdf.reset_index(drop=True)
    shown_count = len(vdf)

    if selected and is_valid_coord(selected.get("latitude"), selected.get("longitude")):
        center = {"lat": float(selected["latitude"]), "lon": float(selected["longitude"])}
        zoom = 12
    else:
        center = {
            "lat": float(vdf["latitude"].mean()),
            "lon": float(vdf["longitude"].mean()),
        }
        lat_span = float(vdf["latitude"].max() - vdf["latitude"].min())
        lon_span = float(vdf["longitude"].max() - vdf["longitude"].min())
        max_span = max(lat_span, lon_span)
        if max_span < 0.08:
            zoom = 12
        elif max_span < 0.5:
            zoom = 10
        elif max_span < 3.0:
            zoom = 7
        elif max_span < 15.0:
            zoom = 4
        else:
            zoom = 2

    vdf["_band"] = vdf["rating"].apply(_classify_rating_band)
    vdf["_identity"] = vdf.apply(lambda r: f"{r.get('name', '')}|{r.get('city', '')}", axis=1)
    vdf["_hover_rating"] = vdf["rating"].apply(
        lambda x: f"{float(x):.1f} out of 5" if pd.notna(x) and float(x) > 0 else "Not rated"
    )
    vdf["_hover_price"] = vdf.apply(lambda r: format_price(r.to_dict()), axis=1)

    band_specs = [
        ("high", "4.0 and up", COLORS["olive"]),
        ("mid", "3.0 to 3.9", COLORS["ochre"]),
        ("low", "Below 3.0", COLORS["ink_2"]),
        ("unrated", "Not rated", COLORS["control_border"]),
    ]

    fig = go.Figure()

    for band_key, band_label, color in band_specs:
        sub = vdf[vdf["_band"] == band_key]
        if sub.empty:
            continue
        customdata = list(
            zip(
                sub["_identity"].tolist(),
                sub["city"].fillna("").astype(str).tolist(),
                sub["cuisines"].fillna("").astype(str).tolist(),
                sub["_hover_rating"].tolist(),
                sub["_hover_price"].tolist(),
            )
        )
        fig.add_trace(
            go.Scattermap(
                lat=sub["latitude"].tolist(),
                lon=sub["longitude"].tolist(),
                mode="markers",
                marker=dict(size=9, color=color, opacity=0.9),
                text=sub["name"].fillna("").astype(str).tolist(),
                customdata=customdata,
                hovertemplate=(
                    "<b>%{text}</b><br>"
                    "%{customdata[1]}<br>"
                    "%{customdata[2]}<br>"
                    "%{customdata[3]} · %{customdata[4]}"
                    "<extra></extra>"
                ),
                name=band_label,
                showlegend=False,
            )
        )

    # Route overlay: sea line + numbered stops
    if route_stops:
        valid_stops = [
            s for s in route_stops if is_valid_coord(s.get("latitude"), s.get("longitude"))
        ]
        if valid_stops:
            stop_lats = [float(s["latitude"]) for s in valid_stops]
            stop_lons = [float(s["longitude"]) for s in valid_stops]
            stop_nums = [str(i + 1) for i in range(len(valid_stops))]
            stop_names = [f"Stop {i + 1}: {s.get('name', '')}" for i, s in enumerate(valid_stops)]
            if len(valid_stops) >= 2:
                fig.add_trace(
                    go.Scattermap(
                        lat=stop_lats,
                        lon=stop_lons,
                        mode="lines",
                        line=dict(width=3, color=COLORS["sea"]),
                        hoverinfo="skip",
                        showlegend=False,
                        name="Food journey route",
                    )
                )
            fig.add_trace(
                go.Scattermap(
                    lat=stop_lats,
                    lon=stop_lons,
                    mode="markers+text",
                    marker=dict(size=18, color=COLORS["sea"]),
                    text=stop_nums,
                    textfont=dict(family=FONTS["sans"], size=11, color=COLORS["sheet"]),
                    textposition="middle center",
                    hovertext=stop_names,
                    hovertemplate="<b>%{hovertext}</b><extra></extra>",
                    showlegend=False,
                    name="Food journey stops",
                )
            )

    # Selected restaurant marker: 18px pomegranate with its name
    if selected and is_valid_coord(selected.get("latitude"), selected.get("longitude")):
        sel_name = str(selected.get("name") or "Selected")
        sel_id = f"{selected.get('name', '')}|{selected.get('city', '')}"
        fig.add_trace(
            go.Scattermap(
                lat=[float(selected["latitude"])],
                lon=[float(selected["longitude"])],
                mode="markers+text",
                marker=dict(size=18, color=COLORS["pomegranate"]),
                text=[sel_name],
                textfont=dict(family=FONTS["sans"], size=13, color=COLORS["ink"]),
                textposition="top center",
                customdata=[[sel_id]],
                hovertemplate="<b>%{text}</b><extra></extra>",
                showlegend=False,
                name="Selected",
            )
        )

    fig.update_layout(
        map=dict(style=MAP_STYLE, center=center, zoom=zoom),
        height=height,
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor=COLORS["sheet"],
        font=dict(family=FONTS["sans"], size=13, color=COLORS["ink"]),
        clickmode="event+select",
        hoverlabel=dict(
            bgcolor=COLORS["sheet"],
            bordercolor=COLORS["rule"],
            font=dict(family=FONTS["sans"], size=13, color=COLORS["ink"]),
        ),
    )
    return fig, total_valid, shown_count


def build_horizontal_bar_chart(
    df: pd.DataFrame,
    label_col: str,
    value_col: str,
    bar_color: str,
    height: int = 360,
) -> go.Figure:
    """Build a Field Guide horizontal bar chart: solid colour, sorted, value labels, linear axis."""
    ordered = df.sort_values(by=value_col, ascending=True).reset_index(drop=True)
    max_val = float(ordered[value_col].max()) if not ordered.empty else 1.0

    fig = go.Figure(
        go.Bar(
            x=ordered[value_col].tolist(),
            y=ordered[label_col].tolist(),
            orientation="h",
            marker=dict(color=bar_color, line=dict(width=0)),
            text=[f"{int(v):,}" for v in ordered[value_col].tolist()],
            textposition="outside",
            textfont=dict(family=FONTS["sans"], size=13, color=COLORS["ink"]),
            cliponaxis=False,
            hovertemplate="<b>%{y}</b>: %{x:,}<extra></extra>",
        )
    )
    fig.update_layout(
        height=max(height, 40 * len(ordered) + 60),
        margin=dict(l=8, r=56, t=12, b=24),
        paper_bgcolor=COLORS["paper"],
        plot_bgcolor=COLORS["paper"],
        font=dict(family=FONTS["sans"], size=13, color=COLORS["ink"]),
        showlegend=False,
        xaxis=dict(
            type="linear",
            range=[0, max_val * 1.18],
            showgrid=True,
            gridcolor=COLORS["rule"],
            gridwidth=1,
            zeroline=True,
            zerolinecolor=COLORS["rule"],
            tickfont=dict(family=FONTS["sans"], size=13, color=COLORS["ink_2"]),
            title=None,
        ),
        yaxis=dict(
            showgrid=False,
            tickfont=dict(family=FONTS["sans"], size=14, color=COLORS["ink"]),
            title=None,
            automargin=True,
        ),
        hoverlabel=dict(
            bgcolor=COLORS["sheet"],
            bordercolor=COLORS["rule"],
            font=dict(family=FONTS["sans"], size=13, color=COLORS["ink"]),
        ),
    )
    return fig
