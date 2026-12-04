"""
The full "live refresh" pipeline, shared by the API and the Streamlit app:
fetch new articles -> tag company/state -> predict sector -> add to the vector index.
Only new articles go through the slow steps, so an hourly refresh stays quick.
"""
import sys
import time

import config
from ingest.database import get_article_ids_by_links, get_articles, get_articles_by_ids, update_article
from ingest.fetch_news import run_ingest, tag_article
from ml.train_classifier import predict_sector
from rag.embed import add_new_articles

SECONDS_BETWEEN_TAGS = 1  # be gentle with the Groq free-tier rate limit
MAX_TAGS_PER_REFRESH = 30  # caps LLM calls, so a first run on an empty DB stays quick
LAST_REFRESH_FILE = config.DATA_DIR / "last_refresh.txt"


def tag_and_classify(ids: list[int], max_tags: int = None) -> None:
    """Fill in sector (fast, local model) for all articles, and company/state
    (slow, one LLM call each) for at most `max_tags` of them."""
    for i, article in enumerate(get_articles_by_ids(ids), start=1):
        text = f"{article['title']}. {article['text'] or ''}"
        fields = {"sector": predict_sector(text)}
        if max_tags is None or i <= max_tags:
            fields.update(tag_article(text))
            time.sleep(SECONDS_BETWEEN_TAGS)
        update_article(article["id"], fields)
        print(f"  [{i}/{len(ids)}] {fields['sector']:<18} "
              f"{fields.get('company')} / {fields.get('state')}")


def save_refresh_time() -> None:
    """Remember when we last refreshed (a tiny file is simpler than a DB table)."""
    LAST_REFRESH_FILE.write_text(str(time.time()))


def minutes_since_refresh() -> float:
    """Minutes since the last refresh, or infinity if we never refreshed."""
    if not LAST_REFRESH_FILE.exists():
        return float("inf")
    return (time.time() - float(LAST_REFRESH_FILE.read_text())) / 60


def run_refresh() -> dict:
    """Fetch, tag, classify and index new articles. Returns the ingest counts."""
    counts = run_ingest()
    new_ids = get_article_ids_by_links(counts["new_links"])
    if new_ids:
        tag_and_classify(new_ids, max_tags=MAX_TAGS_PER_REFRESH)
        add_new_articles(new_ids)
    save_refresh_time()
    return {"new": counts["new"], "duplicates": counts["duplicates"],
            "failed": counts["failed"]}


def tag_all_untagged() -> None:
    """Backfill: tag articles that were never tagged (or whose LLM call failed).
    Articles tagged "Unknown" were already read by the LLM, so they are skipped."""
    ids = [a["id"] for a in get_articles() if a["company"] is None or a["state"] is None]
    print(f"Tagging {len(ids)} articles...")
    tag_and_classify(ids)


if __name__ == "__main__":
    if "--tag-all" in sys.argv:
        tag_all_untagged()
    else:
        print(run_refresh())
