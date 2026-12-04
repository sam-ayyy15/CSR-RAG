"""
SQLite storage for news articles (data/news.db).
One table, `articles`. The UNIQUE constraint on `link` is what lets us
skip duplicates cheaply when the same story appears in several feeds or runs.
"""
import sqlite3
from datetime import datetime, timedelta, timezone

import config

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS articles (
    id INTEGER PRIMARY KEY,
    title TEXT,
    link TEXT UNIQUE,
    published TEXT,
    source TEXT,
    text TEXT,
    sector TEXT,
    company TEXT,
    state TEXT,
    added_at TEXT
)
"""


def get_connection(db_path=None) -> sqlite3.Connection:
    """Open the database; rows behave like dicts (row["title"])."""
    conn = sqlite3.connect(db_path or config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path=None) -> None:
    """Create the articles table if it does not exist yet."""
    with get_connection(db_path) as conn:
        conn.execute(CREATE_TABLE_SQL)


def save_article(article: dict, db_path=None) -> bool:
    """Insert one article. Returns False if the link is already saved (duplicate)."""
    sql = """INSERT INTO articles (title, link, published, source, text, added_at)
             VALUES (?, ?, ?, ?, ?, ?)"""
    added_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    values = (article["title"], article["link"], article.get("published"),
              article.get("source"), article.get("text"), added_at)
    try:
        with get_connection(db_path) as conn:
            conn.execute(sql, values)
        return True
    except sqlite3.IntegrityError:
        # UNIQUE(link) failed, so we already have this article
        return False


def link_exists(link: str, db_path=None) -> bool:
    """True if we already saved this link (lets us skip downloading it again)."""
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT 1 FROM articles WHERE link = ?", (link,)).fetchone()
    return row is not None


def get_articles(days: int = None, sector: str = None, db_path=None) -> list[dict]:
    """Return articles, newest first, optionally only the last N days / one sector."""
    sql = "SELECT * FROM articles WHERE 1=1"
    params = []
    if days:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        sql += " AND published >= ?"
        params.append(cutoff.strftime("%Y-%m-%d %H:%M:%S"))
    if sector:
        sql += " AND sector = ?"
        params.append(sector)
    sql += " ORDER BY published DESC"
    with get_connection(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(row) for row in rows]


def get_articles_by_ids(ids: list[int], db_path=None) -> list[dict]:
    """Return the articles with these ids (used to index only new articles)."""
    if not ids:
        return []
    placeholders = ",".join("?" for _ in ids)
    sql = f"SELECT * FROM articles WHERE id IN ({placeholders})"
    with get_connection(db_path) as conn:
        rows = conn.execute(sql, ids).fetchall()
    return [dict(row) for row in rows]


def get_article_ids_by_links(links: list[str], db_path=None) -> list[int]:
    """Look up the database ids of the given links (used to index only new articles)."""
    if not links:
        return []
    placeholders = ",".join("?" for _ in links)
    sql = f"SELECT id FROM articles WHERE link IN ({placeholders})"
    with get_connection(db_path) as conn:
        rows = conn.execute(sql, links).fetchall()
    return [row["id"] for row in rows]


def update_article(article_id: int, fields: dict, db_path=None) -> None:
    """Update some columns of one article, e.g. {"sector": "Health"}."""
    allowed = {"sector", "company", "state"}  # only these are ever filled in later
    fields = {k: v for k, v in fields.items() if k in allowed}
    if not fields:
        return
    set_clause = ", ".join(f"{column} = ?" for column in fields)
    sql = f"UPDATE articles SET {set_clause} WHERE id = ?"
    with get_connection(db_path) as conn:
        conn.execute(sql, [*fields.values(), article_id])
