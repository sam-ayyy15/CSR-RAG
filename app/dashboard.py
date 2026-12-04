"""
Dashboard tab of the Streamlit app: SQL GROUP BY queries -> pandas -> Plotly charts.
Doing the counting in SQL keeps Python simple and stays fast as the table grows.
"""
from datetime import datetime, timedelta, timezone

import pandas as pd
import plotly.express as px
import streamlit as st

from ingest.database import get_connection

GRID = "rgba(128,128,128,0.15)"  # faint grid lines that work in light and dark mode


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
    """Quiet axes and grid so the data stands out. Colours come from the app
    theme (.streamlit/config.toml), so the charts match light and dark mode."""
    fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10),
                      plot_bgcolor="rgba(0,0,0,0)", showlegend=False,
                      xaxis_title=x_title, yaxis_title=y_title)
    fig.update_xaxes(showgrid=True, gridcolor=GRID)
    fig.update_yaxes(showgrid=False)
    return fig


def bar_chart(df: pd.DataFrame, label_col: str):
    """Horizontal bar chart, biggest at the top (long names stay readable)."""
    fig = px.bar(df.sort_values("articles"), x="articles", y=label_col,
                 orientation="h", text="articles")
    fig.update_traces(textposition="outside", cliponaxis=False)
    return style_chart(fig, "Articles", "")


def show_kpis(where: str, params: list) -> None:
    """Four headline numbers for the current filters."""
    row = run_query(f"""SELECT COUNT(*) AS articles,
        COUNT(DISTINCT CASE WHEN company != 'Unknown' THEN company END) AS companies,
        COUNT(DISTINCT CASE WHEN state != 'Unknown' THEN state END) AS states,
        COUNT(DISTINCT source) AS sources FROM articles {where}""", params).iloc[0]
    with st.container(horizontal=True):
        st.metric("Articles", int(row["articles"]), icon=":material/newspaper:", border=True)
        st.metric("Companies named", int(row["companies"]), icon=":material/apartment:", border=True)
        st.metric("States covered", int(row["states"]), icon=":material/map:", border=True)
        st.metric("Publishers", int(row["sources"]), icon=":material/rss_feed:", border=True)


def chart_card(title: str, caption: str, fig, alt: str) -> None:
    """A bordered card with a title, a one-line explanation and the chart."""
    with st.container(border=True):
        st.markdown(f"**{title}**")
        st.caption(caption)
        st.plotly_chart(fig, width="stretch", alt=alt)


def week_chart(where: str, params: list):
    """Line chart of articles per week."""
    # date(published, 'weekday 0', '-6 days') = the Monday that starts each week
    per_week = run_query(f"""SELECT date(published, 'weekday 0', '-6 days') AS week,
        COUNT(*) AS articles FROM articles {where} AND published IS NOT NULL
        GROUP BY week ORDER BY week""", params)
    fig = px.line(per_week, x="week", y="articles", markers=True)
    fig.update_traces(line_width=2, marker_size=7)
    fig = style_chart(fig, "Week starting", "Articles")
    # For a line over time the horizontal grid helps reading values, not the vertical one
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridcolor=GRID)
    return fig


def latest_table(where: str, params: list) -> None:
    """The 10 newest articles, with a clickable link column."""
    latest = run_query(f"""SELECT date(published) AS published, title, sector, company,
        state, link FROM articles {where} ORDER BY published DESC LIMIT 10""", params)
    with st.container(border=True):
        st.markdown("**Latest articles**")
        st.dataframe(latest, hide_index=True, width="stretch", alt="The 10 newest CSR articles",
                     column_config={
                         "published": st.column_config.TextColumn("Date", width="small"),
                         "title": st.column_config.TextColumn("Title", width="large"),
                         "sector": "Sector", "company": "Company", "state": "State",
                         "link": st.column_config.LinkColumn("Link", display_text="Open"),
                     })


def show_dashboard(days: int = None, sector: str = None) -> None:
    """KPI cards, the three charts and the latest-articles table."""
    where, params = build_where(days, sector)
    show_kpis(where, params)

    by_sector = run_query(f"""SELECT sector, COUNT(*) AS articles FROM articles
        {where} GROUP BY sector""", params)
    by_state = run_query(f"""SELECT state, COUNT(*) AS articles FROM articles
        {where} AND state IS NOT NULL AND state != 'Unknown' GROUP BY state
        ORDER BY articles DESC LIMIT 10""", params)
    left, right = st.columns(2)
    with left:
        chart_card("Articles by sector", "Predicted by the TF-IDF + Logistic Regression model",
                   bar_chart(by_sector, "sector"), "Number of articles in each CSR sector")
    with right:
        chart_card("Top 10 states", "Indian state named in the article (tagged by the LLM)",
                   bar_chart(by_state, "state"), "The 10 states mentioned in the most articles")
    chart_card("Articles per week", "Weeks start on Monday", week_chart(where, params),
               "Number of CSR articles published each week")
    latest_table(where, params)
