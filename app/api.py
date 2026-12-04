"""
REST API for CSR News Copilot (FastAPI), for local use and Docker.
Three endpoints: /health (is it up?), /ask (RAG answer), /refresh (fetch new news).
Run with: uvicorn app.api:app --reload   then open http://127.0.0.1:8000/docs
"""
from fastapi import FastAPI
from pydantic import BaseModel

from ingest.database import init_db
from ingest.refresh import run_refresh
from rag.answer import get_answer

app = FastAPI(title="CSR News Copilot API")
init_db()


class AskRequest(BaseModel):
    question: str
    days: int | None = None     # e.g. 7 = only news from the last 7 days
    sector: str | None = None   # e.g. "Health"


@app.get("/health")
def health() -> dict:
    """Simple check that the server is running."""
    return {"status": "ok"}


@app.post("/ask")
def ask(request: AskRequest) -> dict:
    """Answer a question using the latest news, with numbered sources."""
    return get_answer(request.question, days=request.days, sector=request.sector)


@app.post("/refresh")
def refresh() -> dict:
    """Fetch new articles, tag them, predict sectors and add them to the index."""
    return run_refresh()
