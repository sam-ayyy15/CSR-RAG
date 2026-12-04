"""
Collects Indian CSR news from RSS feeds (Google News + CSR publishers) into SQLite.
For each new article we try to download the full text with trafilatura,
and fall back to the cleaned RSS summary if that fails.
Also has tag_article(), which asks the LLM for the company and state.
"""
import html
import json
import re
import time

import feedparser
import trafilatura

import config
from ingest.database import init_db, link_exists, save_article
from ingest.states import normalize_state
from llm import ask_llm

MIN_TEXT_LENGTH = 200  # shorter "full text" usually means a cookie/redirect page
# None = not tagged yet (or the LLM call failed, so try again later);
# "Unknown" = the LLM read the article and it names no company/state.
UNKNOWN = "Unknown"

TAG_PROMPT = """From this Indian CSR news article, extract the main company funding
the CSR work and the Indian state where it happens.
Return JSON only, in this format: {{"company": "<company name>", "state": "<state name>"}}
Only use names written in the article. Use null for anything not mentioned.

Article: {text}"""


def strip_html(raw: str) -> str:
    """Remove HTML tags and entities from an RSS summary."""
    text = re.sub(r"<[^>]+>", " ", raw or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def format_date(entry) -> str:
    """Turn the feed's date into 'YYYY-MM-DD HH:MM:SS' so SQLite can sort/filter it."""
    parsed = entry.get("published_parsed")
    if not parsed:
        return None
    return time.strftime("%Y-%m-%d %H:%M:%S", parsed)


def clean_title(entry) -> str:
    """Google News adds ' - Source Name' to titles; remove it."""
    title = entry.get("title", "").strip()
    source = entry.get("source", {}).get("title", "")
    suffix = f" - {source}"
    if source and title.endswith(suffix):
        title = title[: -len(suffix)]
    return title


def get_full_text(url: str) -> str:
    """Download the page and extract the article body. Returns '' on failure."""
    try:
        downloaded = trafilatura.fetch_url(url)
        if not downloaded:
            return ""
        return trafilatura.extract(downloaded) or ""
    except Exception as error:
        print(f"  Could not extract text from {url[:60]}...: {error}")
        return ""


def entry_to_article(entry) -> dict:
    """Build the article dict we store, from one RSS entry."""
    title = clean_title(entry)
    text = get_full_text(entry.link)
    if len(text) < MIN_TEXT_LENGTH:
        text = strip_html(entry.get("summary", "")) or title
    return {
        "title": title,
        "link": entry.link,
        "published": format_date(entry),
        "source": entry.get("source", {}).get("title", ""),
        "text": text,
    }


def keep_if_in_text(value, text: str):
    """Grounding check: drop a tag the LLM invented (it must appear in the article)."""
    if isinstance(value, str) and value.strip() and value.lower() in text.lower():
        return value.strip()
    return None


def tag_article(text: str) -> dict:
    """Ask the LLM for the company and state. Returns None values if the call fails,
    and "Unknown" if the article does not mention them."""
    short_text = " ".join(text.split()[:150])
    reply = ask_llm(TAG_PROMPT.format(text=short_text))
    try:
        # Models sometimes wrap JSON in ```json fences; keep only the {...} part
        data = json.loads(reply[reply.index("{"): reply.rindex("}") + 1])
        company = keep_if_in_text(data.get("company"), short_text)
        state = normalize_state(keep_if_in_text(data.get("state"), short_text))
        return {"company": company or UNKNOWN, "state": state or UNKNOWN}
    except (ValueError, AttributeError) as error:
        print(f"  Could not parse tags from LLM reply: {error}")
        return {"company": None, "state": None}


def fetch_feed(url: str) -> list:
    """Read one RSS feed and return its entries ([] if the feed is down)."""
    try:
        feed = feedparser.parse(url)
        return feed.entries
    except Exception as error:
        print(f"Could not read feed {url}: {error}")
        return []


def run_ingest() -> dict:
    """Fetch all feeds, save new articles, and return counts plus the new links."""
    init_db()
    counts = {"new": 0, "duplicates": 0, "failed": 0, "new_links": []}
    for feed_url in config.RSS_FEEDS:
        entries = fetch_feed(feed_url)
        print(f"Feed has {len(entries)} entries: {feed_url[:70]}...")
        for entry in entries:
            # Check before downloading, so re-runs are fast
            if link_exists(entry.link):
                counts["duplicates"] += 1
                continue
            try:
                article = entry_to_article(entry)
                if save_article(article):
                    counts["new"] += 1
                    counts["new_links"].append(article["link"])
                else:
                    counts["duplicates"] += 1
            except Exception as error:
                print(f"  Failed to process '{entry.get('title', '?')[:50]}': {error}")
                counts["failed"] += 1
    print(f"Saved {counts['new']} new articles "
          f"({counts['duplicates']} duplicates skipped, {counts['failed']} failed)")
    return counts


if __name__ == "__main__":
    run_ingest()
