"""
Streamlit web app for CSR News Copilot: a Chat tab (RAG answers with sources)
and a Dashboard tab (charts). It imports the Python functions directly instead of
calling the FastAPI server, so it deploys as one app on Streamlit Community Cloud.
"""
import sys
from pathlib import Path

import streamlit as st

# `streamlit run app/ui.py` only puts app/ on the path; add the project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config  # noqa: E402
from app.dashboard import show_dashboard  # noqa: E402
from ingest.database import get_articles, init_db  # noqa: E402
from ingest.refresh import minutes_since_refresh, run_refresh  # noqa: E402
from ml.train_classifier import ensure_model  # noqa: E402
from rag.answer import get_answer  # noqa: E402
from rag.embed import get_collection, get_model, index_pdfs  # noqa: E402

REFRESH_EVERY_MINUTES = 60
DATE_OPTIONS = {"Last 24 hours": 1, "Last 7 days": 7, "Last 30 days": 30, "All": None}


@st.cache_resource
def load_resources():
    """Load the embedding model and Chroma once per server, not on every click."""
    return get_model(), get_collection()


def refresh_data(reason: str) -> None:
    """Run the refresh pipeline with a spinner and show what happened."""
    with st.spinner(f"{reason}: fetching the latest CSR news..."):
        counts = run_refresh()
    st.toast(f"Saved {counts['new']} new articles ({counts['duplicates']} duplicates skipped)")


def startup() -> None:
    """First-run setup, then the hourly auto-refresh (checked on each page load;
    simpler than background threads, which Streamlit does not handle well)."""
    init_db()
    ensure_model()
    load_resources()
    if not get_articles():
        refresh_data("First run")
        index_pdfs()  # news is indexed by the refresh; add the rules PDFs too
    elif minutes_since_refresh() > REFRESH_EVERY_MINUTES:
        refresh_data("Hourly refresh")


def sidebar() -> tuple:
    """Filters, refresh button and last-updated time. Returns (days, sector)."""
    st.sidebar.header("Filters")
    days = DATE_OPTIONS[st.sidebar.selectbox("Date", list(DATE_OPTIONS), index=3)]
    sector = st.sidebar.selectbox("Sector", ["All"] + config.SECTORS)
    if st.sidebar.button("Refresh now"):
        refresh_data("Manual refresh")
    minutes = minutes_since_refresh()
    if minutes != float("inf"):
        st.sidebar.caption(f"Last updated: {int(minutes)} minutes ago")
    return days, None if sector == "All" else sector


def show_source(source: dict) -> None:
    """One source card under the answer."""
    with st.container(border=True):
        if source["type"] == "rules":
            st.markdown(f"**[{source['number']}] {source['title']}** (page {source['page']})")
        else:
            st.markdown(f"**[{source['number']}] [{source['title']}]({source['link']})**")
            st.caption(f"{source['date']} · {source['sector']}")


def chat_tab(days: int, sector: str) -> None:
    """Question box, answer, and source cards."""
    question = st.text_input("Ask about CSR news in India",
                             placeholder="e.g. Which companies funded education projects this month?")
    if not question:
        return
    with st.spinner("Searching the news and writing an answer..."):
        result = get_answer(question, days=days, sector=sector)
    st.markdown(result["answer"])
    if result.get("auto_days"):
        st.caption(f"Your question mentions a time, so only news from the last "
                   f"{result['auto_days']} days was searched.")
    st.caption(f"Answered in {result['time_taken']}s using {result['num_chunks']} sources")
    for source in result["sources"]:
        show_source(source)


def main() -> None:
    st.set_page_config(page_title="CSR News Copilot", layout="wide")
    st.title("CSR News Copilot")
    st.caption("Live Indian CSR news, sorted by sector, with cited answers.")
    startup()
    days, sector = sidebar()
    chat, dashboard = st.tabs(["Chat", "Dashboard"])
    with chat:
        chat_tab(days, sector)
    with dashboard:
        show_dashboard(days, sector)


main()
