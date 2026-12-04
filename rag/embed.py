"""
Builds the vector index (Chroma, persisted in data/chroma/) for RAG.
News articles and CSR rules PDFs are split into overlapping word chunks,
embedded with all-MiniLM-L6-v2 on CPU, and upserted so re-runs never duplicate.
"""
import calendar
import time

import chromadb
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

import config
from ingest.database import get_articles, get_articles_by_ids

COLLECTION_NAME = "csr_news"
BATCH_SIZE = 100

_model = None       # the embedding model is slow to load, so load it only once
_collection = None


def get_model() -> SentenceTransformer:
    """Load the embedding model the first time it is needed."""
    global _model
    if _model is None:
        print(f"Loading embedding model {config.EMBED_MODEL}...")
        _model = SentenceTransformer(config.EMBED_MODEL, device="cpu")
    return _model


def get_collection():
    """Open (or create) the Chroma collection. Cosine distance suits MiniLM embeddings."""
    global _collection
    if _collection is None:
        client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
        _collection = client.get_or_create_collection(
            COLLECTION_NAME, metadata={"hnsw:space": "cosine"})
    return _collection


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Turn a list of texts into embedding vectors."""
    return get_model().encode(texts, show_progress_bar=False).tolist()


def chunk_text(text: str, size: int = 500, overlap: int = 50) -> list[str]:
    """Split text into chunks of `size` words; each chunk repeats the last
    `overlap` words of the previous one so no sentence is lost at a border."""
    words = (text or "").split()
    chunks = []
    step = size - overlap
    for start in range(0, len(words), step):
        chunks.append(" ".join(words[start:start + size]))
        if start + size >= len(words):
            break
    return chunks


def date_to_timestamp(published: str) -> int:
    """'2026-12-03 10:14:03' -> unix seconds, because Chroma can only compare numbers."""
    if not published:
        return 0
    return calendar.timegm(time.strptime(published, "%Y-%m-%d %H:%M:%S"))


def article_to_chunks(article: dict) -> tuple[list, list, list]:
    """Return (ids, documents, metadatas) for one news article."""
    ids, docs, metas = [], [], []
    for n, chunk in enumerate(chunk_text(article["text"])):
        ids.append(f"news-{article['id']}-{n}")
        docs.append(f"{article['title']}. {chunk}")  # title helps short chunks match
        metas.append({
            "title": article["title"],
            "link": article["link"],
            "published": article["published"] or "",
            "published_ts": date_to_timestamp(article["published"]),
            "sector": article["sector"] or "Other",
            "type": "news",
        })
    return ids, docs, metas


def pdf_to_chunks(pdf_path) -> tuple[list, list, list]:
    """Return (ids, documents, metadatas) for one PDF, chunked page by page."""
    ids, docs, metas = [], [], []
    reader = PdfReader(pdf_path)
    for page_num, page in enumerate(reader.pages, start=1):
        for n, chunk in enumerate(chunk_text(page.extract_text() or "")):
            ids.append(f"doc-{pdf_path.name}-{page_num}-{n}")
            docs.append(chunk)
            metas.append({"title": pdf_path.name, "page": page_num,
                          "link": "", "type": "rules"})
    return ids, docs, metas


def upsert_chunks(ids: list, docs: list, metas: list) -> None:
    """Embed and upsert in batches; upsert overwrites existing ids instead of duplicating."""
    collection = get_collection()
    for start in range(0, len(ids), BATCH_SIZE):
        end = start + BATCH_SIZE
        collection.upsert(ids=ids[start:end], documents=docs[start:end],
                          embeddings=embed_texts(docs[start:end]),
                          metadatas=metas[start:end])


def index_articles(articles: list[dict]) -> int:
    """Chunk, embed and store a list of articles. Returns the number of chunks."""
    ids, docs, metas = [], [], []
    for article in articles:
        a_ids, a_docs, a_metas = article_to_chunks(article)
        ids += a_ids
        docs += a_docs
        metas += a_metas
    upsert_chunks(ids, docs, metas)
    return len(ids)


def index_pdfs() -> int:
    """Chunk, embed and store every PDF in rag/docs/. Returns the number of chunks."""
    pdfs = sorted(config.DOCS_DIR.glob("*.pdf"))
    if not pdfs:
        print("No PDFs in rag/docs/. Add the Schedule VII, CSR Rules and MCA CSR FAQ "
              "PDFs there for rules questions. Continuing with news only.")
        return 0
    total = 0
    for pdf_path in pdfs:
        try:
            ids, docs, metas = pdf_to_chunks(pdf_path)
            upsert_chunks(ids, docs, metas)
            total += len(ids)
            print(f"  Indexed {pdf_path.name}: {len(ids)} chunks")
        except Exception as error:
            print(f"  Could not read {pdf_path.name}: {error}")
    return total


def build_index() -> None:
    """Index all articles and all rules PDFs."""
    news_chunks = index_articles(get_articles())
    print(f"Indexed {news_chunks} news chunks")
    doc_chunks = index_pdfs()
    print(f"Indexed {doc_chunks} rules chunks. Collection size: {get_collection().count()}")


def add_new_articles(ids: list[int]) -> int:
    """Index only the given (newly fetched) articles. Used by the hourly refresh."""
    count = index_articles(get_articles_by_ids(ids))
    print(f"Indexed {count} chunks from {len(ids)} new articles")
    return count


if __name__ == "__main__":
    build_index()
