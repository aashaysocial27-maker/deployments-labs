"""HelpDesk's RAG pipeline: every step from the decks, each a setting you can change and measure.

    from raglab import pipeline
    cfg = pipeline.Config(chunking="heading", context=True, method="hybrid", rerank="offline")
    p = pipeline.Pipeline(cfg)
    p.ask("I was charged twice for my electricity bill. How long will the refund take?")   # the full trace
    p.evaluate()                                                                          # recall@k, MRR, nDCG
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace

from llmlab import models, tokens

from . import answer as A
from . import chunk as C
from . import embed as E
from . import ingest, measure, parse
from . import rewrite as R
from .retrieve import Retriever
from .store import CUSTOMER


@dataclass(frozen=True)
class Config:
    parser: str = "careful"               # naive | careful                      (concept 2)
    chunking: str = "heading"             # whole document | fixed | sentence | heading | parent-child  (3, 19)
    size: int = 60                        # words, for fixed and sentence chunks
    context: bool = False                 # contextual prefix on each chunk      (18)
    embedding: str = E.TOY                # toy meaning | embeddings: OpenAI | ...   (4)
    index: str = "flat"                   # flat | hnsw                           (15)
    method: str = "hybrid"                # bm25 | vector | hybrid                (9, 10)
    filters: bool = True                  # only active, customer-facing chunks   (8)
    rewrite: str | None = None            # None | "offline" | a model key       (16)
    hyde: str | None = None               # None | "offline" | a model key       (17)
    rerank: str | None = None             # None | "offline" | a model key       (11)
    k: int = 5                            # chunks the model reads
    model: str = "haiku"                  # answers                               (13)

    def label(self) -> str:
        bits = [self.parser, self.chunking + (" + context" if self.context else ""), self.method]
        bits += ["filters"] if self.filters else []
        bits += [f"rewrite ({self.rewrite})"] if self.rewrite else []
        bits += [f"HyDE ({self.hyde})"] if self.hyde else []
        bits += [f"rerank ({self.rerank})"] if self.rerank else []
        return " · ".join(bits) + f" · k={self.k}"


# The LLM track's capstone, moved to ExampleBank: whole documents, keyword search, no filters, top 3.
LLM_CAPSTONE = Config(chunking="whole document", method="bm25", filters=False, k=3)
BASELINE = Config()
TUNED = Config(context=True, rewrite="offline", rerank="offline")

_DOCS: dict = {}
_CHUNKS: dict = {}
_RETRIEVERS: dict = {}


def documents(parser: str = "careful") -> list[parse.Doc]:
    if parser not in _DOCS:
        _DOCS[parser] = parse.parse_all(ingest.collect(), parser)
    return _DOCS[parser]


def chunks_for(cfg: Config, session: dict | None = None) -> tuple[list[C.Chunk], dict]:
    key = (cfg.parser, cfg.chunking, cfg.size, cfg.context)
    if key not in _CHUNKS:
        docs = documents(cfg.parser)
        ch = C.make(docs, cfg.chunking, size=cfg.size)
        parents = dict(C.PARENTS)
        if cfg.context:
            ch = C.add_context(ch, docs)
            parents = {k: replace(v, prefix=C.context_line(v)) for k, v in parents.items()}
        _CHUNKS[key] = (ch, parents)
    return _CHUNKS[key]


def retriever_for(cfg: Config, session: dict | None = None) -> Retriever:
    key = (cfg.parser, cfg.chunking, cfg.size, cfg.context, cfg.embedding, cfg.index)
    if key not in _RETRIEVERS:
        _RETRIEVERS[key] = Retriever(chunks_for(cfg)[0], cfg.embedding, session, cfg.index)
    _RETRIEVERS[key].session = session
    _RETRIEVERS[key].store.session = session
    return _RETRIEVERS[key]


class Pipeline:
    def __init__(self, cfg: Config = BASELINE, session: dict | None = None):
        self.cfg, self.session = cfg, session
        self.chunks, self.parents = chunks_for(cfg, session)
        self.retriever = retriever_for(cfg, session)

    def query(self, question: str, history: list[str] | None = None) -> dict:
        """Step 4: what we actually search for."""
        q, who = (R.rewrite(question, history, None if self.cfg.rewrite == "offline" else self.cfg.rewrite,
                            self.session) if self.cfg.rewrite else (question, "not rewritten"))
        h, hwho = (R.hyde(q, None if self.cfg.hyde == "offline" else self.cfg.hyde, self.session)
                   if self.cfg.hyde else (None, ""))
        return {"question": question, "query": q, "rewritten by": who, "hyde": h, "hyde by": hwho}

    def search(self, question: str, history: list[str] | None = None, k: int | None = None) -> tuple[list, dict]:
        """Steps 4-5: the chunks found, best first, and how the query was formed."""
        qi = self.query(question, history)
        hits = self.retriever.search(qi["query"], self.cfg.method, k or self.cfg.k,
                                     where=CUSTOMER if self.cfg.filters else None, rerank=self.cfg.rerank,
                                     rerank_query=qi["query"], vector_query=qi["hyde"])
        return hits, qi

    def context(self, hits) -> list[C.Chunk]:
        """What the model reads: the chunks found, or their parents (parent-child, concept 19)."""
        found = [h.chunk for h in hits]
        return C.expand(found, self.parents) if self.cfg.chunking == "parent-child" else found

    def ask(self, question: str, history: list[str] | None = None) -> dict:
        """All seven steps for one message: the query, the chunks, the answer, the citation checks, the cost."""
        hits, qi = self.search(question, history)
        ctx = self.context(hits)
        out = A.generate(question, ctx, self.cfg.model, history, session=self.session, query=qi["query"])
        r = out["result"]
        return {**qi, "hits": hits, "context": ctx, "answer": out["readable"], "guarded": out["guarded"],
                "checks": out["checks"], "provider": r.provider, "input tokens": r.input_tokens,
                "output tokens": r.output_tokens, "cost": r.cost_usd, "raw": out["text"]}

    def search_item(self, item: dict, depth: int = 20) -> list[C.Chunk]:
        hits, _ = self.search(item["question"], item.get("history"), k=depth)
        return [h.chunk for h in hits]

    def evaluate(self, items=None, k: int | None = None) -> dict:
        return measure.run(self.search_item, k or self.cfg.k, items)

    def context_tokens(self, items=None) -> float:
        """Average tokens of retrieved text the model reads per question (LLM 12: what you pay for)."""
        items = items or measure.GOLDEN
        tot = 0
        for it in items:
            hits, _ = self.search(it["question"], it.get("history"))
            tot += sum(tokens.estimate(c.search_text) for c in self.context(hits))
        return tot / len(items)


def compare(configs: dict[str, Config], k: int = 5, session: dict | None = None, items=None) -> list[dict]:
    """One row per configuration: recall@k with its range, MRR, nDCG, forbidden chunks, tokens read."""
    rows = []
    for name, cfg in configs.items():
        p = Pipeline(replace(cfg, k=k), session)
        s = measure.summary(p.evaluate(items, k))
        rows.append({"setting": name, f"recall@{k}": round(s[f"recall@{k}"], 3), "range": s["range"],
                     "MRR": round(s["MRR"], 3), f"nDCG@{k}": round(s[f"nDCG@{k}"], 3),
                     "questions with forbidden chunks": s["questions with forbidden chunks"],
                     "tokens read per question": round(p.context_tokens(items))})
    return rows


def monthly_cost(cfg: Config, per_day: int = 300_000, input_tokens: int = 900, output_tokens: int = 120) -> float:
    m = models.get(cfg.model)
    return (input_tokens * m.price_in + output_tokens * m.price_out) / 1e6 * per_day * 30


def describe(cfg: Config) -> dict:
    return asdict(cfg)


def has_key(model: str, session: dict | None = None) -> bool:
    """Is there a key for this model's company (so it answers for real, not offline)?"""
    from llmlab import keys
    p = models.get(model).provider
    return keys.has({"claude": "anthropic"}.get(p, p), session)
