"""
Streamlit web app for CSR News Copilot: the page layout, sidebar filters and
start-up refresh. The Chat tab is in app/chat.py and the Dashboard tab in app/dashboard.py. It imports the Python functions directly instead of
calling the FastAPI server, so it deploys as one app on Streamlit Community Cloud.
"""
import sys
from pathlib import Path

import streamlit as st

# `streamlit run app/ui.py` only puts app/ on the path; add the project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config  # noqa: E402
from app.chat import chat_tab  # noqa: E402
from app.dashboard import show_dashboard  # noqa: E402
from ingest.database import get_articles, init_db  # noqa: E402
from ingest.refresh import minutes_since_refresh, run_refresh  # noqa: E402
from ml.train_classifier import ensure_model  # noqa: E402
from rag.embed import get_collection, get_model, index_pdfs  # noqa: E402

REFRESH_EVERY_MINUTES = 60
DATE_OPTIONS = {"24 h": 1, "7 days": 7, "30 days": 30, "All": None}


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
    with st.sidebar:
        st.header("Filters", icon=":material/tune:")
        period = st.segmented_control("Published in the last", list(DATE_OPTIONS),
                                      default="All", required=True)
        sector = st.selectbox("Sector", ["All"] + config.SECTORS)
        st.space("small")
        if st.button("Refresh now", icon=":material/refresh:", width="stretch"):
            refresh_data("Manual refresh")
        minutes = minutes_since_refresh()
        if minutes != float("inf"):
            st.caption(f":material/schedule: News last updated {int(minutes)} min ago. "
                       "Refreshes automatically every hour.")
        st.space("medium")
        st.caption("Sources: Google News, indiacsr.in, thecsruniverse.com, csrmandate.org, "
                   "plus Schedule VII, the CSR Rules and the MCA CSR FAQs.")
    return DATE_OPTIONS[period], None if sector == "All" else sector


def main() -> None:
    st.set_page_config(page_title="CSR News Copilot", page_icon=":material/eco:",
                       layout="wide")
    st.title("CSR News Copilot", icon=":material/eco:", anchor=False)
    st.caption("Live Indian CSR news, sorted by sector, with answers that cite their sources.")
    startup()
    days, sector = sidebar()
    chat, dashboard = st.tabs([":material/forum: Chat", ":material/monitoring: Dashboard"])
    with chat:
        chat_tab(days, sector)
    with dashboard:
        show_dashboard(days, sector)


main()
