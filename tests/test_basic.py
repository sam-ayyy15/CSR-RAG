"""
Basic tests for CSR News Copilot: chunking, duplicate detection, the sector
classifier, state cleaning, the RAG filter and answer cleaning, and the API health check.
Run with: pytest
"""
from fastapi.testclient import TestClient

import config
from app.api import app
from ingest.database import init_db, save_article
from ingest.states import normalize_state
from ml.train_classifier import ensure_model, predict_sector
from rag.answer import build_filter, clean_answer, guess_days
from rag.embed import chunk_text


def test_chunk_text_sizes_and_overlap():
    text = " ".join(f"word{i}" for i in range(1200))
    chunks = chunk_text(text, size=500, overlap=50)
    assert [len(c.split()) for c in chunks] == [500, 500, 300]
    # the last 50 words of one chunk are the first 50 of the next
    assert chunks[0].split()[-50:] == chunks[1].split()[:50]


def test_chunk_text_empty():
    assert chunk_text("") == []


def test_save_article_skips_duplicate(tmp_path):
    db_path = tmp_path / "test.db"  # temporary database, real data is untouched
    init_db(db_path)
    article = {"title": "Test", "link": "https://example.com/a", "text": "Hello"}
    assert save_article(article, db_path) is True
    assert save_article(article, db_path) is False


def test_predict_sector_returns_known_sector():
    ensure_model()
    sector = predict_sector("Company funds new classrooms and scholarships for school girls")
    assert sector in config.SECTORS


def test_build_filter_keeps_rules_documents():
    where = build_filter(days=7, sector="Health")
    assert "$and" in where
    assert build_filter() is None


def test_clean_answer_fixes_special_characters():
    # found in evals: the model wrote "Keshav\u202fSuri", which broke keyword matching
    assert clean_answer("Keshav\u202fSuri in Talcher\u2011Kaniha\u30101\u3011") == \
        "Keshav Suri in Talcher-Kaniha[1]"


def test_normalize_state():
    assert normalize_state("New Delhi") == "Delhi"
    assert normalize_state("North Tripura") == "Tripura"
    assert normalize_state("Atlantis") is None


def test_guess_days_from_time_words():
    assert guess_days("What CSR news is there this week?") == 7
    assert guess_days("Any CSR updates today?") == 1
    assert guess_days("What are the rules for unspent CSR money?") is None


def test_health_endpoint():
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
