"""Step 5 · Retrieve & rank: concepts 13 (BM25), 14 (hybrid search), 15 (metadata filtering) and 16 (reranking).

    from raglab import retrieve
    r = retrieve.Retriever(chunks)                              # BM25 + a vector store over the same chunks
    r.search("charged twice for PowerCo", method="bm25")         # bm25 | vector | hybrid
    r.search(q, method="hybrid", where=store.CUSTOMER, rerank="offline")
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field

from . import embed as E
from . import text as T
from .chunk import Chunk
from .store import VectorStore, matches

METHODS = ["bm25", "vector", "hybrid"]


@dataclass
class Hit:
    chunk: Chunk
    score: float
    why: dict = field(default_factory=dict)     # ranks and scores from each method


# ----------------------------------------------------------------------------- BM25 (concept 13)
class BM25:
    """Okapi BM25: a chunk scores for each query word it contains, more for rare words (IDF), with diminishing
    returns for repeats (k1) and a penalty for long chunks (b)."""

    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.docs = [T.tokens(c.search_text) for c in chunks]
        self.tf = [Counter(d) for d in self.docs]
        self.avg = sum(map(len, self.docs)) / max(len(self.docs), 1)
        df = Counter(t for d in self.docs for t in set(d))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def term_scores(self, query: str, i: int) -> dict[str, float]:
        tf, L = self.tf[i], len(self.docs[i])
        out = {}
        for t in dict.fromkeys(T.tokens(query)):
            f = tf.get(t, 0)
            if f:
                out[t] = self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * L / self.avg))
        return out

    def ranking(self, query: str, where: dict | None = None) -> list[tuple[Chunk, float]]:
        scored = [(c, sum(self.term_scores(query, i).values())) for i, c in enumerate(self.chunks)
                  if matches(c, where)]
        scored = [x for x in scored if x[1] > 0]
        return sorted(scored, key=lambda x: -x[1])

    def explain(self, query: str, chunk_id: str) -> dict[str, float]:
        i = next(j for j, c in enumerate(self.chunks) if c.id == chunk_id)
        return {t: round(s, 2) for t, s in sorted(self.term_scores(query, i).items(), key=lambda x: -x[1])}

    def rarity(self, query: str) -> list[tuple[str, float]]:
        """Each query word's IDF: rare words ('powerco', 'pol-07') count far more than common ones ('payment')."""
        return [(t, round(self.idf.get(t, 0.0), 2)) for t in dict.fromkeys(T.tokens(query))]


# ----------------------------------------------------------------------------- hybrid (concept 14)
def rrf(rankings: list[list[tuple[Chunk, float]]], k: int = 60) -> list[tuple[Chunk, float]]:
    """Reciprocal rank fusion: score = sum of 1/(k + rank) over the rankings. Uses ranks, not scores, so BM25's
    and cosine's different scales don't matter."""
    score, by_id = Counter(), {}
    for ranking in rankings:
        for r, (c, _) in enumerate(ranking):
            score[c.id] += 1 / (k + r + 1)
            by_id[c.id] = c
    return [(by_id[i], s) for i, s in score.most_common()]


# ----------------------------------------------------------------------------- reranking (concept 16)
ASKS = [  # what kind of answer the question wants, and how a chunk shows it has one
    (r"how long|when|how soon|how fast|kab|days?\b", r"within \d|\d+ (working )?days|immediately|straight away|"
                                                    r"as soon as|\d+(am|pm)"),
    (r"told|notif|inform|let me know|sms|text|message|email", r"\bsms\b|email|letter|alert"),
    (r"how much|cost|fee|price|charge for|free\b", r"₹\d|\bfree\b|\d+(\.\d+)?%"),
    (r"rate|interest|%", r"\d+(\.\d+)?%"),
    (r"how do i|how can i|where|what do i do", r"in the app|under |call |open |turn "),
    (r"can i|is it possible|allowed", r"\bcan\b|cannot|can't|may|don't need"),
]


def close_read(question: str, c: Chunk) -> float:
    """The offline reranker: reads the question and the chunk together (as a cross-encoder does) instead of
    comparing two separately made vectors. Rewards: the same meaning groups, the same rare words, and the kind of
    answer the question asks for (a time, a channel, an amount)."""
    q, t = question.lower(), c.text.lower()
    qg, tg = set(T.groups(question)), set(T.groups(c.search_text))   # the prefix tells it what the chunk is about
    meaning = sum(E.IDF[g] for g in qg & tg) / (sum(E.IDF[g] for g in qg) or 1)
    qw = {w for w in T.tokens(question) if w not in T.GROUP_OF}
    words = len(qw & set(T.tokens(c.search_text))) / (len(qw) or 1)
    kind = sum(1.0 for ask, shows in ASKS if re.search(ask, q) and re.search(shows, t))
    asked = sum(1 for ask, _ in ASKS if re.search(ask, q)) or 1
    return round(0.5 * meaning + 0.2 * words + 0.3 * kind / asked, 4)


RERANK_SCHEMA = {"type": "object", "properties": {"scores": {"type": "array", "items": {
    "type": "object", "properties": {"id": {"type": "string"}, "relevance": {"type": "integer"}},
    "required": ["id", "relevance"], "additionalProperties": False}}},
    "required": ["scores"], "additionalProperties": False}
RERANK_SYSTEM = ("You rank search results for a bank's customer-support assistant. For each passage, rate from 0 "
                 "to 10 how well it answers the customer's question (10 = it contains the answer). Judge only by "
                 "the passage text.")


def rerank_llm(question: str, hits: list[Hit], model: str, session: dict | None = None) -> tuple[list[Hit], str]:
    """A model reads the short-list and scores each passage (structured output, LLM concept 20). Falls back to the
    offline close read when no model answers."""
    from llmlab import providers
    docs = [(h.chunk.id, h.chunk.text) for h in hits]
    r = providers.run(model, providers.Request(system=RERANK_SYSTEM, user=f"Question: {question}", documents=docs,
                                               schema=RERANK_SCHEMA, max_tokens=800), session)
    got = {}
    if r.provider not in ("offline",) and r.data:
        got = {s.get("id"): float(s.get("relevance", 0)) for s in r.data.get("scores", [])}
    if not got:
        return rerank_offline(question, hits), "offline close read (no model answered)"
    out = [Hit(h.chunk, got.get(h.chunk.id, 0.0), {**h.why, "rerank": got.get(h.chunk.id, 0.0)}) for h in hits]
    return sorted(out, key=lambda h: -h.score), f"{r.provider} · {r.model}"


def rerank_offline(question: str, hits: list[Hit]) -> list[Hit]:
    out = [Hit(h.chunk, close_read(question, h.chunk), {**h.why, "rerank": close_read(question, h.chunk)})
           for h in hits]
    return sorted(out, key=lambda h: -h.score)


# ----------------------------------------------------------------------------- all together
class Retriever:
    """BM25 and a vector store over the same chunks, plus fusion, filters and reranking."""

    def __init__(self, chunks: list[Chunk], model: str = E.TOY, session: dict | None = None, index: str = "flat"):
        self.chunks = chunks
        self.bm25 = BM25(chunks)
        self.store = VectorStore(chunks, model, session, index)
        self.session = session

    def ranking(self, query: str, method: str = "hybrid", where: dict | None = None,
                vector_query: str | None = None) -> list[tuple[Chunk, float]]:
        """vector_query: search the vectors with a different text (HyDE's pretend answer)."""
        vq = vector_query or query
        if method == "bm25":
            return self.bm25.ranking(query, where)
        if method == "vector":
            return self.store.ranking(vq, where)
        if method == "hybrid":
            return rrf([self.bm25.ranking(query, where), self.store.ranking(vq, where)])
        raise ValueError(f"method must be one of {METHODS}")

    def search(self, query: str, method: str = "hybrid", k: int = 5, where: dict | None = None,
               rerank: str | None = None, shortlist: int = 20, rerank_query: str | None = None,
               vector_query: str | None = None) -> list[Hit]:
        """Top k chunks. With rerank ('offline' or a model key), the top `shortlist` are read closely and
        re-ordered first. rerank_query lets the reranker read the customer's question while search used a
        rewritten one."""
        ranked = self.ranking(query, method, where, vector_query)
        ranks = {m: {c.id: i + 1 for i, (c, _) in enumerate(self.ranking(query, m, where, vector_query))}
                 for m in ("bm25", "vector")} if method == "hybrid" else {}
        hits = [Hit(c, s, {"rank": i + 1, **{f"{m} rank": ranks[m].get(c.id) for m in ranks}})
                for i, (c, s) in enumerate(ranked[: max(k, shortlist if rerank else k)])]
        if rerank:
            rq = rerank_query or query
            hits = rerank_offline(rq, hits) if rerank == "offline" else rerank_llm(rq, hits, rerank,
                                                                                   self.session)[0]
        return hits[:k]


def table(hits: list[Hit], width: int = 110) -> list[dict]:
    return [{"#": i + 1, "chunk": h.chunk.label, "status": h.chunk.meta.get("status"),
             "audience": h.chunk.meta.get("audience"), "score": round(h.score, 3),
             **{k: v for k, v in h.why.items() if k != "rank"},
             "text": (h.chunk.prefix + " " if h.chunk.prefix else "") + h.chunk.text[:width]}
            for i, h in enumerate(hits)]
