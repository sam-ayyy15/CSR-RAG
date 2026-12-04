"""
Dashboard tab of the Streamlit app: SQL GROUP BY queries -> pandas -> Plotly charts.
Doing the counting in SQL keeps Python simple and stays fast as the table grows.
"""
from datetime import datetime, timedelta, timezone

import pandas as pd
import plotly.express as px
import streamlit as st

from ingest.database import get_connection

BAR_COLOR = "#257de0"  # one series per chart, so one colour and no legend


def build_where(days: int = None, sector: str = None) -> tuple[str, list]:
    """WHERE clause shared by all dashboard queries, from the sidebar filters."""
    clause, params = "WHERE 1=1", []
    if days:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        clause += " AND published >= ?"
        params.append(cutoff.strftime("%Y-%m-%d %H:%M:%S"))
    if sector:
        clause += " AND sector = ?"
        params.append(sector)
    return clause, params


def run_query(sql: str, params: list) -> pd.DataFrame:
    """Run a SQL query and return the result as a DataFrame."""
    with get_connection() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def style_chart(fig, x_title: str, y_title: str):
    """Quiet axes and grid so the data stands out."""
    fig.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10),
                      plot_bgcolor="rgba(0,0,0,0)", showlegend=False,
                      xaxis_title=x_title, yaxis_title=y_title)
    fig.update_xaxes(showgrid=True, gridcolor="rgba(128,128,128,0.15)")
    fig.update_yaxes(showgrid=False)
    return fig


def bar_chart(df: pd.DataFrame, label_col: str):
    """Horizontal bar chart, biggest at the top (long names stay readable)."""
    fig = px.bar(df.sort_values("articles"), x="articles", y=label_col,
                 orientation="h", color_discrete_sequence=[BAR_COLOR])
    return style_chart(fig, "Articles", "")


def show_dashboard(days: int = None, sector: str = None) -> None:
    """Draw the three charts and the latest-articles table."""
    where, params = build_where(days, sector)
    left, right = st.columns(2)

    by_sector = run_query(f"""SELECT sector, COUNT(*) AS articles FROM articles
        {where} GROUP BY sector""", params)
    left.subheader("Articles by sector")
    left.plotly_chart(bar_chart(by_sector, "sector"), width="stretch")

    by_state = run_query(f"""SELECT state, COUNT(*) AS articles FROM articles
        {where} AND state IS NOT NULL AND state != 'Unknown' GROUP BY state
        ORDER BY articles DESC LIMIT 10""", params)
    right.subheader("Top 10 states")
    right.plotly_chart(bar_chart(by_state, "state"), width="stretch")

    # date(published, 'weekday 0', '-6 days') = the Monday that starts each week
    per_week = run_query(f"""SELECT date(published, 'weekday 0', '-6 days') AS week,
        COUNT(*) AS articles FROM articles {where} AND published IS NOT NULL
        GROUP BY week ORDER BY week""", params)
    st.subheader("Articles per week")
    fig = px.line(per_week, x="week", y="articles", markers=True,
                  color_discrete_sequence=[BAR_COLOR])
    fig.update_traces(line_width=2, marker_size=8)
    fig = style_chart(fig, "Week starting", "Articles")
    # For a line over time the horizontal grid helps reading values, not the vertical one
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridcolor="rgba(128,128,128,0.15)")
    st.plotly_chart(fig, width="stretch")

    latest = run_query(f"""SELECT published, title, source, sector, company, state, link
        FROM articles {where} ORDER BY published DESC LIMIT 10""", params)
    st.subheader("10 latest articles")
    st.dataframe(latest, hide_index=True, width="stretch",
                 column_config={"link": st.column_config.LinkColumn("link")})
