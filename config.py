"""
Central settings for CSR News Copilot.
Reads secrets from .env (or Streamlit Cloud secrets, which arrive as env vars)
and defines every file path the project uses, so nothing is hard-coded elsewhere.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Secrets and model choice
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-20b")
# Used only when LLM_MODEL hits its free-tier rate limit (set to "" to disable)
LLM_FALLBACK_MODEL = os.getenv("LLM_FALLBACK_MODEL", "openai/gpt-oss-120b")
EMBED_MODEL = "all-MiniLM-L6-v2"

# Paths
ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
DB_PATH = DATA_DIR / "news.db"
CHROMA_DIR = DATA_DIR / "chroma"
MODEL_PATH = DATA_DIR / "sector_model.joblib"
DOCS_DIR = ROOT_DIR / "rag" / "docs"
LABEL_CSV = ROOT_DIR / "ml" / "label_data.csv"

# The six sectors used by the classifier and the UI filter
SECTORS = [
    "Education",
    "Health",
    "Environment",
    "Rural Development",
    "Skill Development",
    "Other",
]

# RSS feeds we collect from.
# Google News gives wide coverage, but its links are redirects, so we usually
# only get the headline. The CSR publisher feeds link straight to the article,
# so trafilatura can extract the full text (much better for RAG and the classifier).
RSS_FEEDS = [
    "https://news.google.com/rss/search?q=CSR+India&hl=en-IN&gl=IN&ceid=IN:en",
    "https://news.google.com/rss/search?q=NGO+funding+India&hl=en-IN&gl=IN&ceid=IN:en",
    "https://news.google.com/rss/search?q=Schedule+VII+CSR&hl=en-IN&gl=IN&ceid=IN:en",
    "https://indiacsr.in/feed/",
    "https://thecsruniverse.com/feed",
    "https://csrmandate.org/feed/",
]

# Create data/ on first import so every script can write to it safely
DATA_DIR.mkdir(exist_ok=True)
