"""Concepts 9 (vector databases), 10 (pgvector) and 15 (metadata filtering).

    from raglab import store
    db = store.VectorStore(chunks, model="toy meaning")          # embeds every chunk once
    db.search("how long will the refund take", k=5, where=store.CUSTOMER)
    print(store.PGVECTOR_SQL)                                    # the same thing in PostgreSQL
    conn = store.to_sqlite(db); store.sql_search(conn, db, "...") # ...run here on SQLite, with a cosine function

A vector database stores each chunk's vector next to its text and metadata, finds the nearest vectors to a
question's vector, and filters by metadata. This one keeps everything in memory (numpy), with the same choices a
real one makes: exact or HNSW index, and filter before or after the vector search.
"""
from __future__ import annotations

import json
import sqlite3

import numpy as np

from . import embed as E
from .chunk import Chunk
from .index import HNSW, Flat

# Only what a customer may be told: approved, current, customer-facing (concept 15).
CUSTOMER = {"status": "active", "audience": "customer"}


def matches(c: Chunk, where: dict | None) -> bool:
    if not where:
        return True
    for field, want in where.items():
        have = c.meta.get(field)
        if isinstance(want, (list, tuple, set)):
            if have not in want:
                return False
        elif have != want:
            return False
    return True


class VectorStore:
    def __init__(self, chunks: list[Chunk], model: str = E.TOY, session: dict | None = None, index: str = "flat"):
        self.chunks, self.model, self.session = list(chunks), model, session
        self.vectors = E.embed([c.search_text for c in self.chunks], model, session)
        self.index_kind = index
        self.index = HNSW(self.vectors, M=6, ef_construction=30, ef=16) if index == "hnsw" else Flat(self.vectors)

    def __len__(self):
        return len(self.chunks)

    def embed_query(self, text: str) -> np.ndarray:
        return E.embed([text], self.model, self.session)[0]

    def search(self, query: str | np.ndarray, k: int = 5, where: dict | None = None,
               filter_mode: str = "pre") -> list[tuple[Chunk, float]]:
        """Nearest chunks to the query. filter_mode 'pre': only allowed chunks are searched. 'post': search
        everything, then drop what isn't allowed (you can end up with fewer than k)."""
        q = self.embed_query(query) if isinstance(query, str) else np.asarray(query)
        sims = self.vectors @ q
        if where and filter_mode == "pre":
            ids = [i for i, c in enumerate(self.chunks) if matches(c, where)]
            ids.sort(key=lambda i: -sims[i])
            ids = ids[:k]
        else:
            ids, _ = self.index.search(q, k) if self.index_kind == "hnsw" else (list(np.argsort(-sims)[:k]), 0)
            if where:
                ids = [i for i in ids if matches(self.chunks[i], where)]
        return [(self.chunks[i], float(sims[i])) for i in ids]

    def ranking(self, query: str, where: dict | None = None) -> list[tuple[Chunk, float]]:
        """Every allowed chunk, best first (for fusion and for measuring)."""
        return self.search(query, k=len(self.chunks), where=where, filter_mode="pre")


# ----------------------------------------------------------------------------- pgvector (concept 10)
PGVECTOR_SQL = """-- PostgreSQL with the pgvector extension: vectors live next to the rows they describe.
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE chunks (
  id        text PRIMARY KEY,         -- pol-12-v7-s3
  doc       text, section text, body text,
  status    text, audience text, product text, effective date,
  embedding vector(1536)              -- the embedding model's size
);
CREATE INDEX ON chunks USING hnsw (embedding vector_cosine_ops);   -- concept 8
CREATE INDEX ON chunks (status, audience, product);                -- concept 15

-- The question's vector is $1. <=> is cosine distance (1 - cosine similarity).
SELECT id, body, 1 - (embedding <=> $1) AS similarity
FROM   chunks
WHERE  status = 'active' AND audience = 'customer'                 -- metadata filter, in the same query
ORDER  BY embedding <=> $1
LIMIT  5;"""

SQLITE_SQL = """SELECT id, body, 1 - cosine_distance(embedding, :q) AS similarity
FROM   chunks
WHERE  status = 'active' AND audience = 'customer'
ORDER  BY cosine_distance(embedding, :q)
LIMIT  :k"""


def _cosine_distance(a: str, b: str) -> float:
    va, vb = np.array(json.loads(a)), np.array(json.loads(b))
    return 1 - float(va @ vb / ((np.linalg.norm(va) * np.linalg.norm(vb)) or 1))


def to_sqlite(db: VectorStore) -> sqlite3.Connection:
    """The store as a SQL table, in SQLite (built into Python), with a cosine_distance function standing in for
    pgvector's <=> operator. No index: SQLite compares every row, like brute force."""
    conn = sqlite3.connect(":memory:")
    conn.create_function("cosine_distance", 2, _cosine_distance, deterministic=True)
    conn.execute("CREATE TABLE chunks (id TEXT PRIMARY KEY, doc TEXT, section TEXT, body TEXT, status TEXT, "
                 "audience TEXT, product TEXT, effective TEXT, embedding TEXT)")
    conn.executemany("INSERT INTO chunks VALUES (?,?,?,?,?,?,?,?,?)", [
        (c.id, c.doc, c.section, c.text, c.meta.get("status"), c.meta.get("audience"), c.meta.get("product"),
         c.meta.get("effective"), json.dumps([round(float(x), 5) for x in v]))
        for c, v in zip(db.chunks, db.vectors)])
    return conn


def sql_search(conn: sqlite3.Connection, db: VectorStore, question: str, k: int = 5, sql: str = SQLITE_SQL):
    q = json.dumps([round(float(x), 5) for x in db.embed_query(question)])
    return conn.execute(sql, {"q": q, "k": k}).fetchall()


def postgres_search(url: str, db: VectorStore, question: str, k: int = 5):
    """Optional: the same search on a real PostgreSQL with pgvector (pip install psycopg; a DATABASE_URL)."""
    import psycopg
    dim = db.vectors.shape[1]
    with psycopg.connect(url) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        conn.execute("DROP TABLE IF EXISTS raglab_chunks")
        conn.execute(f"CREATE TABLE raglab_chunks (id text PRIMARY KEY, body text, status text, audience text, "
                     f"embedding vector({dim}))")
        with conn.cursor() as cur:
            cur.executemany("INSERT INTO raglab_chunks VALUES (%s,%s,%s,%s,%s::vector)", [
                (c.id, c.text, c.meta.get("status"), c.meta.get("audience"), str([float(x) for x in v]))
                for c, v in zip(db.chunks, db.vectors)])
        q = str([float(x) for x in db.embed_query(question)])
        return conn.execute("SELECT id, body, 1 - (embedding <=> %s::vector) FROM raglab_chunks WHERE status = "
                            "'active' AND audience = 'customer' ORDER BY embedding <=> %s::vector LIMIT %s",
                            (q, q, k)).fetchall()
