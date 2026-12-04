"""
Creates training data for the sector classifier.
The LLM suggests a sector for ~150 articles and we save them to ml/label_data.csv.
A human then reviews the CSV and fixes wrong labels before training.
"""
import time

import pandas as pd

import config
from ingest.database import get_connection
from llm import LLM_ERROR_MESSAGE, ask_llm

NUM_ARTICLES = 150
SECONDS_BETWEEN_CALLS = 2  # stay under the Groq free-tier rate limit

LABEL_PROMPT = """Classify this Indian CSR / NGO news article into exactly ONE sector.
Sectors: {sectors}
Reply with the sector name only, nothing else.

Title: {title}
Text: {text}"""


def first_words(text: str, n: int = 300) -> str:
    """Return the first n words of a text."""
    return " ".join((text or "").split()[:n])


def load_articles(limit: int) -> list[dict]:
    """Pick articles with the most text first: they are easier to label correctly."""
    sql = "SELECT title, text FROM articles ORDER BY LENGTH(text) DESC LIMIT ?"
    with get_connection() as conn:
        rows = conn.execute(sql, (limit,)).fetchall()
    return [dict(row) for row in rows]


def parse_sector(reply: str) -> str:
    """Map the LLM reply onto one of our sectors; anything unclear becomes 'Other'."""
    reply = reply.strip().lower()
    for sector in config.SECTORS:
        if sector.lower() in reply:
            return sector
    return "Other"


def suggest_sector(title: str, text: str) -> str:
    """Ask the LLM for one sector. Returns None if the LLM call failed."""
    prompt = LABEL_PROMPT.format(sectors=", ".join(config.SECTORS),
                                 title=title, text=text)
    reply = ask_llm(prompt)
    if reply == LLM_ERROR_MESSAGE:
        return None  # don't turn an API error into a fake "Other" label
    return parse_sector(reply)


def make_labels() -> None:
    """Label articles with the LLM and write ml/label_data.csv."""
    articles = load_articles(NUM_ARTICLES)
    rows = []
    for i, article in enumerate(articles, start=1):
        text = first_words(article["text"])
        sector = suggest_sector(article["title"], text)
        if sector is None:
            print(f"[{i}/{len(articles)}] SKIPPED (LLM error) {article['title'][:50]}")
            continue
        rows.append({"title": article["title"], "text": text, "sector": sector})
        print(f"[{i}/{len(articles)}] {sector:<18} {article['title'][:60]}")
        time.sleep(SECONDS_BETWEEN_CALLS)

    df = pd.DataFrame(rows)
    df.to_csv(config.LABEL_CSV, index=False)
    print(f"\nWrote {len(df)} labelled articles to {config.LABEL_CSV}")
    print(df["sector"].value_counts().to_string())
    print("\nNEXT STEP: open ml/label_data.csv and fix any wrong labels by hand.")


if __name__ == "__main__":
    make_labels()
