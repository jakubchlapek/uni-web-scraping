"""Streamlit app for NBA/WNBA geographic comparison."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from teams import NBA_TEAMS, WNBA_TEAMS

DATA_DIR = Path(__file__).parent / "data"
US_STATE_CODES = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID",
    "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO",
    "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA",
    "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
}
TEAM_METRIC_LABELS = ["Win %", "Points Per Game", "Opponent PPG", "Point Differential"]
PLAYER_METRIC_LABELS = ["PPG", "RPG", "APG"]
SORT_OPTIONS = ["Highest first", "Lowest first", "A → Z", "Z → A"]
TEAM_METRICS = {
    "Win %": "win_pct",
    "Points Per Game": "ppg",
    "Opponent PPG": "opp_ppg",
    "Point Differential": "diff",
}
TEAM_STATE_METRICS = {
    "Win %": "avg_win_pct",
    "Points Per Game": "avg_ppg",
    "Opponent PPG": "avg_opp_ppg",
    "Point Differential": "avg_diff",
}
PLAYER_METRICS = {"PPG": "pts", "RPG": "reb", "APG": "ast"}
PLAYER_STATE_METRICS = {"PPG": "avg_pts", "RPG": "avg_reb", "APG": "avg_ast"}
WIN_PCT_COLUMNS = {"win_pct", "avg_win_pct"}
NBA_COLOR = "#003da5"
WNBA_COLOR = "#c4530a"
LINK_COLOR = "#1a1a1a"
FADE_OPACITY = 0.25

APP_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=Libre+Baskerville:wght@700&display=swap');

header[data-testid="stHeader"], footer, #MainMenu { visibility: hidden; height: 0; }

.stApp {
    background: #f7f4ef;
    color: #1a1a1a;
    font-family: "IBM Plex Sans", system-ui, sans-serif;
}

.block-container {
    padding: 0.85rem 1.75rem 2rem;
    max-width: 1180px;
}

.site-header {
    border-bottom: 2px solid #1a1a1a;
    padding-bottom: 0.85rem;
    margin-bottom: 1rem;
}
.site-header h1 {
    font-family: "Libre Baskerville", Georgia, serif;
    font-size: 1.65rem;
    font-weight: 700;
    margin: 0;
    letter-spacing: -0.01em;
}
.site-header p {
    margin: 0.3rem 0 0;
    color: #6b6560;
    font-size: 0.8125rem;
}

.field-label {
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: #1a1a1a;
    margin: 0 0 0.35rem;
}

.stat-strip {
    background: #fff;
    border: 1px solid #d4cfc7;
    border-left: 3px solid #1a1a1a;
    padding: 0.55rem 0.85rem;
    margin: 0 0 1rem;
    font-size: 0.8125rem;
    line-height: 1.45;
}
.stat-strip strong { font-weight: 600; }

.league-tag {
    display: inline-block;
    font-size: 0.6875rem;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    margin: 0 0 0.4rem;
    padding-bottom: 0.15rem;
    border-bottom: 2px solid;
}
.league-tag.nba { color: #003da5; border-color: #003da5; }
.league-tag.wnba { color: #c4530a; border-color: #c4530a; }

.empty-note {
    color: #6b6560;
    font-size: 0.8125rem;
    margin: 0.5rem 0 1rem;
}

.filter-row {
    border-bottom: 1px solid #d4cfc7;
    padding-bottom: 0.75rem;
    margin-bottom: 1.25rem;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 0;
    background: transparent;
    border-bottom: 1px solid #d4cfc7;
}
.stTabs [data-baseweb="tab"] {
    background: transparent;
    color: #6b6560;
    font-weight: 500;
    font-size: 0.8125rem;
    padding: 0.45rem 0.9rem;
    border-radius: 0;
}
.stTabs [aria-selected="true"] {
    color: #1a1a1a;
    border-bottom: 2px solid #1a1a1a;
}
.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] { display: none; }

div[data-testid="stSelectbox"] label,
div[data-testid="stRadio"] > label { display: none; }

div[data-baseweb="select"] > div,
div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
    background: #fff;
    border-color: #d4cfc7;
    border-radius: 0;
    color: #1a1a1a;
}

div[data-baseweb="select"] span,
div[data-testid="stSelectbox"] input {
    color: #1a1a1a !important;
    -webkit-text-fill-color: #1a1a1a !important;
}

div[data-testid="stRadio"] div[role="radiogroup"] {
    gap: 0 !important;
    flex-wrap: nowrap;
}

div[data-testid="stRadio"] div[role="radiogroup"] > label {
    background: #fff;
    border: 1px solid #d4cfc7;
    margin: 0 !important;
    padding: 0.28rem 0.7rem !important;
    min-height: 0 !important;
}

div[data-testid="stRadio"] div[role="radiogroup"] > label + label {
    border-left: none;
}

div[data-testid="stRadio"] div[role="radiogroup"] > label:has(input:checked) {
    background: #1a1a1a;
    border-color: #1a1a1a;
    color: #f7f4ef !important;
}

div[data-testid="stRadio"] div[role="radiogroup"] > label > div:first-child {
    display: none !important;
}

div[data-testid="stRadio"] div[role="radiogroup"] > label p {
    font-size: 0.8125rem !important;
    color: #1a1a1a !important;
}

div[data-testid="stRadio"] div[role="radiogroup"] > label:has(input:checked) p {
    color: #f7f4ef !important;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    border-color: #d4cfc7 !important;
    border-radius: 0 !important;
    background: #fff;
    padding: 0.35rem 0.65rem 0.45rem;
    margin-bottom: 0.75rem;
}

.stButton > button {
    background: #fff;
    color: #1a1a1a;
    border: 1px solid #d4cfc7;
    border-radius: 0;
    font-size: 0.8125rem;
    padding: 0.35rem 0.75rem;
}
.stButton > button:hover {
    background: #1a1a1a;
    color: #f7f4ef;
    border-color: #1a1a1a;
}
</style>
"""


def load_league_data(csv_path: Path, team_map: dict) -> pd.DataFrame | None:
    if not csv_path.exists():
        return None

    df = pd.read_csv(csv_path)
    df["state"] = df["team"].map(lambda name: team_map.get(name, {}).get("state"))
    df["state_code"] = df["team"].map(lambda name: team_map.get(name, {}).get("code"))
    return df


def load_player_data(csv_path: Path) -> pd.DataFrame | None:
    if not csv_path.exists():
        return None

    df = pd.read_csv(csv_path)
    df["state"] = df["birth_state"]
    df["state_code"] = df["birth_state_code"]
    return df


def aggregate_teams_by_state(df: pd.DataFrame) -> pd.DataFrame:
    us_df = df[df["state_code"].isin(US_STATE_CODES)].copy()
    return (
        us_df.groupby(["state", "state_code"], as_index=False)
        .agg(
            team_count=("team", "count"),
            avg_win_pct=("win_pct", "mean"),
            avg_ppg=("ppg", "mean"),
            avg_opp_ppg=("opp_ppg", "mean"),
            avg_diff=("diff", "mean"),
        )
    )


def aggregate_players_by_state(df: pd.DataFrame) -> pd.DataFrame:
    us_df = df[df["state_code"].isin(US_STATE_CODES)].copy()
    return (
        us_df.groupby(["state", "state_code"], as_index=False)
        .agg(
            player_count=("player", "count"),
            avg_pts=("pts", "mean"),
            avg_reb=("reb", "mean"),
            avg_ast=("ast", "mean"),
        )
    )


def rank_rows(
    df: pd.DataFrame,
    metric_col: str,
    label_col: str,
    sort_by: str = "Highest first",
) -> pd.DataFrame:
    ranked = df.copy()
    ranked["rank"] = ranked[metric_col].rank(method="min", ascending=False).astype(int)
    ranked["label"] = [
        f"#{int(r)}  {name}" for r, name in zip(ranked["rank"], ranked[label_col])
    ]

    if sort_by == "Lowest first":
        ranked = ranked.sort_values(metric_col, ascending=True)
    elif sort_by == "A → Z":
        ranked = ranked.sort_values(label_col, ascending=True)
    elif sort_by == "Z → A":
        ranked = ranked.sort_values(label_col, ascending=False)
    else:
        ranked = ranked.sort_values(metric_col, ascending=False)

    return ranked.reset_index(drop=True)


def format_value(metric_col: str, value: float) -> str:
    if metric_col in WIN_PCT_COLUMNS:
        return f"{value * 100:.1f}%"
    return f"{value:.1f}"


def parse_selection_state(event) -> str | None:
    if not event or not event.selection.points:
        return None
    point = event.selection.points[0]
    custom = point.get("customdata")
    if custom is None:
        return None
    if isinstance(custom, (list, tuple)):
        return str(custom[0]) if custom else None
    return str(custom)


def bar_colors(
    states: list[str | None],
    selected_state: str | None,
    base_color: str,
) -> list[str]:
    if not selected_state:
        return [base_color] * len(states)
    return [base_color if s == selected_state else "#c8c3bb" for s in states]


def bar_opacities(
    states: list[str | None],
    selected_state: str | None,
) -> list[float]:
    if not selected_state:
        return [0.85] * len(states)
    return [1.0 if s == selected_state else FADE_OPACITY for s in states]


def chart_display_df(df: pd.DataFrame) -> pd.DataFrame:
    """Plotly puts the first y-category at the bottom; reverse so sort order reads top-down."""
    return df.iloc[::-1].reset_index(drop=True)


def make_ranking_chart(
    ranked_df: pd.DataFrame,
    metric_col: str,
    metric_label: str,
    color: str,
    x_max: float,
    selected_state: str | None,
) -> go.Figure:
    chart_df = chart_display_df(ranked_df)
    values = chart_df[metric_col].tolist()
    text = [format_value(metric_col, v) for v in values]
    states = chart_df["state"].tolist()

    fig = go.Figure(
        go.Bar(
            x=values,
            y=chart_df["label"],
            orientation="h",
            marker={
                "color": bar_colors(states, selected_state, color),
                "opacity": bar_opacities(states, selected_state),
                "line": {
                    "color": LINK_COLOR,
                    "width": [2.5 if s == selected_state else 0 for s in states],
                },
            },
            text=text,
            textposition="outside",
            customdata=states,
            hovertemplate="%{y}<br>" + metric_label + ": %{text}<extra></extra>",
        )
    )

    fig.update_layout(
        height=max(360, len(chart_df) * 34 + 80),
        margin={"l": 10, "r": 60, "t": 10, "b": 10},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis={
            "range": [0, x_max * 1.15],
            "showgrid": True,
            "gridcolor": "#ddd9d0",
            "zeroline": False,
            "title": "",
        },
        yaxis={
            "tickfont": {"size": 12, "color": "#1a1a1a", "family": "IBM Plex Sans, system-ui, sans-serif"},
            "automargin": True,
        },
        showlegend=False,
    )
    return fig


def build_state_comparison(
    nba_states: pd.DataFrame,
    wnba_states: pd.DataFrame,
    metric_col: str,
    sort_by: str = "Highest first",
) -> pd.DataFrame:
    merged = pd.merge(
        nba_states[["state", metric_col]].rename(columns={metric_col: "nba"}),
        wnba_states[["state", metric_col]].rename(columns={metric_col: "wnba"}),
        on="state",
        how="outer",
    )
    merged["nba"] = merged["nba"].fillna(0)
    merged["wnba"] = merged["wnba"].fillna(0)

    if sort_by in ("Highest first", "Lowest first"):
        merged["_sort_val"] = merged["nba"] + merged["wnba"]
        merged = merged.sort_values(
            ["_sort_val", "state"],
            ascending=[sort_by == "Lowest first", True],
        ).drop(columns="_sort_val")
    elif sort_by == "Z → A":
        merged = merged.sort_values("state", ascending=False)
    else:
        merged = merged.sort_values("state")

    return merged.reset_index(drop=True)


def mirror_sort_caption(sort_by: str) -> str:
    if sort_by in ("Highest first", "Lowest first"):
        return "States ordered by combined NBA + WNBA"
    if sort_by == "A → Z":
        return "States ordered A → Z"
    return "States ordered Z → A"


def make_mirror_state_chart(
    comparison: pd.DataFrame,
    metric_col: str,
    metric_label: str,
    selected_state: str | None,
) -> go.Figure:
    comparison = chart_display_df(comparison)
    states = comparison["state"].tolist()
    nba_values = comparison["nba"].tolist()
    wnba_values = comparison["wnba"].tolist()
    x_limit = max(max(nba_values, default=0), max(wnba_values, default=0), 0.01)

    nba_text = [format_value(metric_col, v) if v else "" for v in nba_values]
    wnba_text = [format_value(metric_col, v) if v else "" for v in wnba_values]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=states,
            x=[-v for v in nba_values],
            orientation="h",
            name="NBA",
            marker={
                "color": bar_colors(states, selected_state, NBA_COLOR),
                "opacity": bar_opacities(states, selected_state),
            },
            text=nba_text,
            textposition="outside",
            customdata=states,
            hovertemplate="NBA<br>%{y}<br>" + metric_label + ": %{text}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            y=states,
            x=wnba_values,
            orientation="h",
            name="WNBA",
            marker={
                "color": bar_colors(states, selected_state, WNBA_COLOR),
                "opacity": bar_opacities(states, selected_state),
            },
            text=wnba_text,
            textposition="outside",
            customdata=states,
            hovertemplate="WNBA<br>%{y}<br>" + metric_label + ": %{text}<extra></extra>",
        )
    )

    if selected_state and selected_state in states:
        nba_val = comparison.loc[comparison["state"] == selected_state, "nba"].iloc[0]
        wnba_val = comparison.loc[comparison["state"] == selected_state, "wnba"].iloc[0]
        fig.add_shape(
            type="line",
            x0=-nba_val,
            y0=selected_state,
            x1=wnba_val,
            y1=selected_state,
            line={"color": LINK_COLOR, "width": 3},
            layer="above",
        )
        fig.add_annotation(
            x=0,
            y=selected_state,
            text=selected_state,
            showarrow=False,
            bgcolor="#f7f4ef",
            bordercolor="#1a1a1a",
            borderwidth=1,
            font={"size": 12, "color": "#1a1a1a"},
        )

    fig.update_layout(
        height=max(420, len(states) * 36 + 120),
        margin={"l": 20, "r": 20, "t": 40, "b": 20},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        barmode="overlay",
        xaxis={
            "range": [-x_limit * 1.2, x_limit * 1.2],
            "tickvals": [],
            "showgrid": True,
            "gridcolor": "#ddd9d0",
            "zeroline": True,
            "zerolinecolor": "#b8b3ab",
            "zerolinewidth": 2,
            "title": "",
        },
        yaxis={
            "tickfont": {"size": 12, "color": "#1a1a1a", "family": "IBM Plex Sans, system-ui, sans-serif"},
            "automargin": True,
            "categoryorder": "array",
            "categoryarray": states,
        },
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "center",
            "x": 0.5,
        },
        annotations=[
            {
                "text": "NBA",
                "x": -x_limit * 0.55,
                "y": 1.04,
                "xref": "x",
                "yref": "paper",
                "showarrow": False,
                "font": {"size": 14, "color": NBA_COLOR},
            },
            {
                "text": "WNBA",
                "x": x_limit * 0.55,
                "y": 1.04,
                "xref": "x",
                "yref": "paper",
                "showarrow": False,
                "font": {"size": 14, "color": WNBA_COLOR},
            },
        ],
    )
    return fig


def metric_max(frames: list[pd.DataFrame | None], metric_col: str) -> float:
    peak = 0.0
    for frame in frames:
        if frame is None or frame.empty:
            continue
        peak = max(peak, frame[metric_col].max())
    if metric_col in WIN_PCT_COLUMNS:
        return max(peak, 0.01)
    return max(peak, 1.0)


def all_us_states(*frames: pd.DataFrame | None) -> list[str]:
    states: set[str] = set()
    for df in frames:
        if df is not None:
            states.update(df.loc[df["state_code"].isin(US_STATE_CODES), "state"].dropna())
    return sorted(states)


def filter_ranked_to_state(
    ranked_df: pd.DataFrame | None,
    selected_state: str,
    metric_col: str,
    label_col: str,
    sort_by: str = "Highest first",
) -> pd.DataFrame | None:
    if ranked_df is None:
        return None

    filtered = ranked_df[ranked_df["state"] == selected_state].copy()
    if filtered.empty:
        return filtered

    return rank_rows(filtered, metric_col, label_col, sort_by)


def _clear_compare_state() -> None:
    st.session_state.compare_state = "—"


def render_site_header() -> None:
    st.markdown(
        """
        <div class="site-header">
            <h1>NBA / WNBA by state</h1>
            <p>Standings and player stats from ESPN, grouped by US state</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_state_picker(states: list[str]) -> str | None:
    if "compare_state" not in st.session_state:
        st.session_state.compare_state = "—"

    pending = st.session_state.pop("_pending_compare_state", None)
    if pending is not None:
        st.session_state.compare_state = pending

    label, picker, clear = st.columns([0.55, 2.5, 0.45], vertical_alignment="bottom")
    with label:
        st.markdown('<p class="field-label">State</p>', unsafe_allow_html=True)
    with picker:
        picked = st.selectbox(
            "State",
            options=["—"] + states,
            key="compare_state",
            label_visibility="collapsed",
        )
    with clear:
        st.button("Clear", key="clear_state", on_click=_clear_compare_state)

    return None if picked == "—" else picked


def set_compare_state(state: str | None) -> None:
    st.session_state._pending_compare_state = "—" if state is None else state
    st.rerun()


def render_state_banner(
    selected_state: str,
    nba_ranked: pd.DataFrame | None,
    wnba_ranked: pd.DataFrame | None,
    metric_col: str,
    metric_label: str,
) -> None:
    parts = [f"<strong>{selected_state}</strong>"]
    for league, ranked in (("NBA", nba_ranked), ("WNBA", wnba_ranked)):
        row = ranked[ranked["state"] == selected_state] if ranked is not None else pd.DataFrame()
        if row.empty:
            parts.append(f"{league}: —")
        else:
            value = format_value(metric_col, row.iloc[0][metric_col])
            parts.append(f"{league}: #{int(row.iloc[0]['rank'])} ({value})")
    st.markdown(f'<div class="stat-strip">{" · ".join(parts)}</div>', unsafe_allow_html=True)


def render_player_banner(
    selected_state: str,
    nba_ranked: pd.DataFrame | None,
    wnba_ranked: pd.DataFrame | None,
    metric_col: str,
    metric_label: str,
    by_state: bool,
) -> None:
    parts = [f"<strong>{selected_state}</strong>"]
    for league, ranked in (("NBA", nba_ranked), ("WNBA", wnba_ranked)):
        if ranked is None:
            parts.append(f"{league}: —")
            continue
        rows = ranked[ranked["state"] == selected_state]
        if rows.empty:
            parts.append(f"{league}: —")
            continue
        row = rows.iloc[0]
        value = format_value(metric_col, row[metric_col])
        if by_state:
            parts.append(f"{league}: #{int(row['rank'])} ({value})")
        else:
            parts.append(f"{league}: #{int(row['rank'])} {row['player']} ({value})")
    st.markdown(f'<div class="stat-strip">{" · ".join(parts)}</div>', unsafe_allow_html=True)


def render_charts(
    view: str,
    nba_ranked: pd.DataFrame | None,
    wnba_ranked: pd.DataFrame | None,
    metric_col: str,
    metric_label: str,
    selected_state: str | None,
    key_prefix: str,
    label_col: str,
    sort_by: str,
) -> None:
    chart_config = {"displayModeBar": False}

    if view == "States" and nba_ranked is not None and wnba_ranked is not None:
        comparison = build_state_comparison(nba_ranked, wnba_ranked, metric_col, sort_by)
        st.markdown(
            f'<p class="field-label">{mirror_sort_caption(sort_by)}</p>',
            unsafe_allow_html=True,
        )
        event = st.plotly_chart(
            make_mirror_state_chart(comparison, metric_col, metric_label, selected_state),
            use_container_width=True,
            config=chart_config,
            on_select="rerun",
            selection_mode="points",
            key=f"{key_prefix}_mirror_{sort_by}",
        )
        clicked = parse_selection_state(event)
        if clicked:
            set_compare_state(clicked)
        return

    chart_nba = nba_ranked
    chart_wnba = wnba_ranked
    if selected_state:
        chart_nba = filter_ranked_to_state(
            nba_ranked, selected_state, metric_col, label_col, sort_by
        )
        chart_wnba = filter_ranked_to_state(
            wnba_ranked, selected_state, metric_col, label_col, sort_by
        )

    x_max = metric_max([chart_nba, chart_wnba], metric_col)
    left, right = st.columns(2, gap="large")

    with left:
        st.markdown('<span class="league-tag nba">NBA</span>', unsafe_allow_html=True)
        if chart_nba is None or chart_nba.empty:
            st.markdown('<p class="empty-note">No NBA data for this state.</p>', unsafe_allow_html=True)
        else:
            event = st.plotly_chart(
                make_ranking_chart(
                    chart_nba, metric_col, metric_label, NBA_COLOR, x_max, None
                ),
                use_container_width=True,
                config=chart_config,
                on_select="rerun",
                selection_mode="points",
                key=f"{key_prefix}_nba",
            )
            clicked = parse_selection_state(event)
            if clicked:
                set_compare_state(clicked)

    with right:
        st.markdown('<span class="league-tag wnba">WNBA</span>', unsafe_allow_html=True)
        if chart_wnba is None or chart_wnba.empty:
            st.markdown('<p class="empty-note">No WNBA data for this state.</p>', unsafe_allow_html=True)
        else:
            event = st.plotly_chart(
                make_ranking_chart(
                    chart_wnba, metric_col, metric_label, WNBA_COLOR, x_max, None
                ),
                use_container_width=True,
                config=chart_config,
                on_select="rerun",
                selection_mode="points",
                key=f"{key_prefix}_wnba",
            )
            clicked = parse_selection_state(event)
            if clicked:
                set_compare_state(clicked)


def render_filter_bar(
    view_key: str,
    view_options: list[str],
    metric_key: str,
    metric_options: list[str],
    sort_key: str,
) -> tuple[str, str, str]:
    with st.container(border=True):
        view_col, metric_col, sort_col = st.columns([1.1, 1.2, 1.2])
        with view_col:
            st.markdown('<p class="field-label">View</p>', unsafe_allow_html=True)
            view = st.radio(
                "View",
                view_options,
                horizontal=True,
                key=view_key,
                label_visibility="collapsed",
            )
        with metric_col:
            st.markdown('<p class="field-label">Metric</p>', unsafe_allow_html=True)
            metric_label = st.selectbox(
                "Metric", metric_options, key=metric_key, label_visibility="collapsed"
            )
        with sort_col:
            st.markdown('<p class="field-label">Order</p>', unsafe_allow_html=True)
            sort_order = st.selectbox(
                "Order", SORT_OPTIONS, key=sort_key, label_visibility="collapsed"
            )
    return view, metric_label, sort_order


def render_teams_tab(
    nba_df: pd.DataFrame | None,
    wnba_df: pd.DataFrame | None,
    selected_state: str | None,
) -> None:
    view, metric_label, sort_order = render_filter_bar(
        "teams_view",
        ["Teams", "States"],
        "teams_metric",
        TEAM_METRIC_LABELS,
        "teams_sort",
    )

    if view == "Teams":
        metric_col = TEAM_METRICS[metric_label]
        nba_ranked = (
            rank_rows(nba_df, metric_col, "team", sort_order) if nba_df is not None else None
        )
        wnba_ranked = (
            rank_rows(wnba_df, metric_col, "team", sort_order) if wnba_df is not None else None
        )
        label_col = "team"
    else:
        metric_col = TEAM_STATE_METRICS[metric_label]
        nba_states = aggregate_teams_by_state(nba_df) if nba_df is not None else None
        wnba_states = aggregate_teams_by_state(wnba_df) if wnba_df is not None else None
        nba_ranked = (
            rank_rows(nba_states, metric_col, "state", sort_order)
            if nba_states is not None
            else None
        )
        wnba_ranked = (
            rank_rows(wnba_states, metric_col, "state", sort_order)
            if wnba_states is not None
            else None
        )
        label_col = "state"

    if selected_state:
        render_state_banner(selected_state, nba_ranked, wnba_ranked, metric_col, metric_label)

    render_charts(
        view, nba_ranked, wnba_ranked, metric_col, metric_label,
        selected_state, "teams", label_col, sort_order,
    )


def render_players_tab(
    nba_players: pd.DataFrame | None,
    wnba_players: pd.DataFrame | None,
    selected_state: str | None,
) -> None:
    if nba_players is None and wnba_players is None:
        st.warning("Player data missing. Run `uv run python scraper.py` to fetch it.")
        return

    view, metric_label, sort_order = render_filter_bar(
        "players_view",
        ["Players", "States"],
        "players_metric",
        PLAYER_METRIC_LABELS,
        "players_sort",
    )

    if view == "Players":
        metric_col = PLAYER_METRICS[metric_label]
        nba_ranked = (
            rank_rows(nba_players, metric_col, "player", sort_order)
            if nba_players is not None
            else None
        )
        wnba_ranked = (
            rank_rows(wnba_players, metric_col, "player", sort_order)
            if wnba_players is not None
            else None
        )
        label_col = "player"
    else:
        metric_col = PLAYER_STATE_METRICS[metric_label]
        nba_states = (
            aggregate_players_by_state(nba_players) if nba_players is not None else None
        )
        wnba_states = (
            aggregate_players_by_state(wnba_players) if wnba_players is not None else None
        )
        nba_ranked = (
            rank_rows(nba_states, metric_col, "state", sort_order)
            if nba_states is not None
            else None
        )
        wnba_ranked = (
            rank_rows(wnba_states, metric_col, "state", sort_order)
            if wnba_states is not None
            else None
        )
        label_col = "state"

    if selected_state:
        render_player_banner(
            selected_state,
            nba_ranked,
            wnba_ranked,
            metric_col,
            metric_label,
            by_state=(view == "States"),
        )

    render_charts(
        view, nba_ranked, wnba_ranked, metric_col, metric_label,
        selected_state, "players", label_col, sort_order,
    )


def main() -> None:
    st.set_page_config(page_title="NBA / WNBA by state", layout="wide")
    st.markdown(APP_CSS, unsafe_allow_html=True)
    render_site_header()

    nba_df = load_league_data(DATA_DIR / "nba.csv", NBA_TEAMS)
    wnba_df = load_league_data(DATA_DIR / "wnba.csv", WNBA_TEAMS)
    nba_players = load_player_data(DATA_DIR / "nba_players.csv")
    wnba_players = load_player_data(DATA_DIR / "wnba_players.csv")

    if nba_df is None and wnba_df is None and nba_players is None and wnba_players is None:
        st.error("No data found. Run `uv run python scraper.py` first.")
        return

    states = all_us_states(nba_df, wnba_df, nba_players, wnba_players)
    selected_state = render_state_picker(states)

    tab_teams, tab_players = st.tabs(["Teams", "Players"])

    with tab_teams:
        if nba_df is None and wnba_df is None:
            st.warning("Team data missing. Run the scraper to fetch it.")
        else:
            render_teams_tab(nba_df, wnba_df, selected_state)

    with tab_players:
        render_players_tab(nba_players, wnba_players, selected_state)


if __name__ == "__main__":
    main()
