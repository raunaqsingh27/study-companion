"""Needs the database running. Uses a fake embedder, so no API key."""
import os
import uuid

import pytest

from study import store as store_module
from study.pdf import chunk_pages

WORDS = ["deadlock", "normalisation", "polymorphism"]


class FakeEmbedder:
    def _vec(self, text):
        return [float(w in text) for w in WORDS] + [0.01] * 765

    def document(self, title, text):
        return self._vec(text)

    def query(self, question):
        return self._vec(question)


def test_chunks_keep_page_numbers():
    chunks = chunk_pages([(1, "word " * 600), (2, ""), (3, "short")])
    assert {page for page, _ in chunks} == {1, 3}
    assert all(len(text) <= 1200 for _, text in chunks)


def test_search_finds_page_and_stays_in_subject(monkeypatch):
    dsn = os.getenv("DATABASE_URL", "postgresql://study:study@localhost:5432/study")
    s = store_module.Store(dsn, FakeEmbedder())
    a, b = (f"test-{uuid.uuid4()}" for _ in range(2))
    s.create_subject(a)
    s.create_subject(b)
    ids = s.subjects()
    monkeypatch.setattr(store_module, "read_pages",
                        lambda data: [(1, "normalisation"), (2, "deadlock")])
    try:
        assert s.add_document(ids[a], "os.pdf", b"x") == 2
        assert s.add_document(ids[a], "os.pdf", b"x") == 0
        assert s.search(ids[a], "what is deadlock?")[0][1] == 2
        assert s.search(ids[b], "what is deadlock?") == []
        monkeypatch.setattr(store_module, "read_pages", lambda data: [(1, "")])
        with pytest.raises(ValueError):
            s.add_document(ids[a], "scan.pdf", b"y")
    finally:
        s.db.execute("DELETE FROM subjects WHERE name IN (%s, %s)", (a, b))
        s.close()
