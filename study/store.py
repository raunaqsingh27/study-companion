"""Subjects, documents and chunks in Postgres + pgvector."""
import hashlib

import numpy as np
import psycopg
from psycopg.types.json import Jsonb
from pgvector.psycopg import register_vector

from .pdf import chunk_pages, read_pages

SCHEMA = """
CREATE TABLE IF NOT EXISTS subjects (
    id SERIAL PRIMARY KEY, name TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS documents (
    id SERIAL PRIMARY KEY,
    subject_id INT NOT NULL REFERENCES subjects ON DELETE CASCADE,
    filename TEXT NOT NULL, sha256 TEXT NOT NULL,
    UNIQUE (subject_id, sha256));
CREATE TABLE IF NOT EXISTS chunks (
    id SERIAL PRIMARY KEY,
    document_id INT NOT NULL REFERENCES documents ON DELETE CASCADE,
    page INT NOT NULL, content TEXT NOT NULL, embedding vector(768) NOT NULL);
CREATE TABLE IF NOT EXISTS messages (
    id SERIAL PRIMARY KEY,
    subject_id INT NOT NULL REFERENCES subjects ON DELETE CASCADE,
    role TEXT NOT NULL, content TEXT NOT NULL,
    sources JSONB NOT NULL DEFAULT '[]');
"""


class Store:
    def __init__(self, dsn: str, embedder):
        self.embedder = embedder
        self.db = psycopg.connect(dsn, autocommit=True)
        self.db.execute("CREATE EXTENSION IF NOT EXISTS vector")
        register_vector(self.db)
        self.db.execute(SCHEMA)

    def close(self):
        self.db.close()

    def create_subject(self, name: str):
        self.db.execute(
            "INSERT INTO subjects (name) VALUES (%s) ON CONFLICT DO NOTHING",
            (name.strip(),))

    def subjects(self) -> dict[str, int]:
        rows = self.db.execute("SELECT name, id FROM subjects ORDER BY name")
        return dict(rows.fetchall())

    def add_document(self, subject_id: int, filename: str, data: bytes) -> int:
        """Returns the number of chunks added; 0 means already uploaded."""
        digest = hashlib.sha256(data).hexdigest()
        if self.db.execute(
                "SELECT 1 FROM documents WHERE subject_id=%s AND sha256=%s",
                (subject_id, digest)).fetchone():
            return 0
        chunks = chunk_pages(read_pages(data))
        if not chunks:
            raise ValueError("No text found. Is this a scanned PDF?")
        # Embed first, then save everything at once: no half-saved documents.
        vectors = [np.array(self.embedder.document(filename, text))
                   for _, text in chunks]
        with self.db.transaction():
            doc_id = self.db.execute(
                "INSERT INTO documents (subject_id, filename, sha256) "
                "VALUES (%s, %s, %s) RETURNING id",
                (subject_id, filename, digest)).fetchone()[0]
            for (page, text), vector in zip(chunks, vectors, strict=True):
                self.db.execute(
                    "INSERT INTO chunks (document_id, page, content, embedding) "
                    "VALUES (%s, %s, %s, %s)", (doc_id, page, text, vector))
        return len(chunks)

    def search(self, subject_id: int, question: str, k: int = 5) -> list[tuple]:
        """(filename, page, text, similarity), from this subject only."""
        vector = np.array(self.embedder.query(question))
        return self.db.execute(
            "SELECT d.filename, c.page, c.content, 1 - (c.embedding <=> %s) "
            "FROM chunks c JOIN documents d ON d.id = c.document_id "
            "WHERE d.subject_id = %s ORDER BY c.embedding <=> %s LIMIT %s",
            (vector, subject_id, vector, k)).fetchall()

    # Chat memory: one saved thread per subject.
    def history(self, subject_id: int) -> list[tuple]:
        """(role, content, sources), oldest first."""
        return self.db.execute(
            "SELECT role, content, sources FROM messages "
            "WHERE subject_id=%s ORDER BY id", (subject_id,)).fetchall()

    def save_turn(self, subject_id: int, question: str, answer: str, sources: list):
        with self.db.transaction():
            for role, content, src in (("user", question, []),
                                       ("assistant", answer, sources)):
                self.db.execute(
                    "INSERT INTO messages (subject_id, role, content, sources) "
                    "VALUES (%s, %s, %s, %s)",
                    (subject_id, role, content, Jsonb(src)))

    def clear_history(self, subject_id: int):
        self.db.execute("DELETE FROM messages WHERE subject_id=%s", (subject_id,))
