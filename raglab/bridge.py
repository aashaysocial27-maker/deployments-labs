"""Lab 0 · From LLM to RAG: why the LLM track's tools aren't enough for ExampleBank's 2,400 documents.

    from raglab import bridge
    bridge.four_ways(bridge.ASHA)          # LLM alone · whole library · LLM capstone · RAG: answers side by side
    bridge.cost_table("haiku")             # tokens, context window and cost a month for each way
"""
from __future__ import annotations

from llmlab import models, providers, tokens

from . import pipeline as P

ASHA = "I was charged twice for my electricity bill. How long will the refund take?"
ASHA_FOLLOW_UP = "and will I be told?"
POWERCO_STORY = ("Asha's electricity bill is from PowerCo, the energy company the LLM track's assistant worked for. "
                 "She paid it twice from her ExampleBank account, so this time she asks her bank.")
REAL_LIBRARY = 2400          # documents in ExampleBank's real library (the decks' numbers)
REAL_CHUNKS = 30_000         # ...cut into about 30,000 chunks of about 120 words (160 tokens)
CHUNK_TOKENS = 160
PER_DAY = 300_000            # questions a day


def library_tokens(parser: str = "careful") -> int:
    return sum(tokens.estimate(d.text) for d in P.documents(parser))


def scaled_library_tokens() -> int:
    """ExampleBank's real library in tokens: the decks' 30,000 chunks of about 160 tokens. (The course's 21
    documents are short excerpts; real policies are many pages long.)"""
    return REAL_CHUNKS * CHUNK_TOKENS


def ways(model: str = "haiku") -> dict:
    """The four ways to answer, as pipeline settings (None = no documents at all)."""
    return {"1 · LLM alone (no documents)": None,
            "2 · The whole library in the prompt": "all",
            "3 · LLM capstone: 3 whole documents by keyword": P.LLM_CAPSTONE,
            "4 · RAG: chunks, hybrid search, filters, rerank": P.TUNED}


def four_ways(question: str = ASHA, model: str = "haiku", session: dict | None = None) -> list[dict]:
    """The same question answered four ways, with what each read and what it cost."""
    from . import answer as A
    rows = []
    for name, how in ways(model).items():
        if how is None:
            r = providers.run(model, providers.Request(system=A.SYSTEM.split(" Answer")[0] + " Be brief.",
                                                       user=question, max_tokens=300), session)
            rows.append({"way": name, "answer": A._bank(r.text), "sources": "none: from the model's memory",
                         "input tokens": r.input_tokens, "cost": r.cost_usd, "by": r.provider})
        elif how == "all":
            docs = P.documents()
            n = library_tokens()
            ctx = [c for c in P.chunks_for(P.Config(chunking="whole document"))[0]]
            out = A.generate(question, ctx, model, session=session)
            r = out["result"]
            rows.append({"way": name, "answer": out["readable"],
                         "sources": f"all {len(docs)} documents (old, draft and internal ones too)",
                         "input tokens": r.input_tokens, "cost": r.cost_usd, "by": r.provider,
                         "note": f"ExampleBank's real library: ~{scaled_library_tokens():,} tokens, over the "
                                 f"{models.get(model).context_window:,}-token window"})
        else:
            p = P.Pipeline(how.__class__(**{**how.__dict__, "model": model}), session)
            o = p.ask(question)
            rows.append({"way": name, "answer": o["answer"], "sources": ", ".join(c.label for c in o["context"]),
                         "input tokens": o["input tokens"], "cost": o["cost"], "by": o["provider"]})
    return rows


def cost_table(model: str = "haiku", per_day: int = PER_DAY) -> list[dict]:
    """Tokens per question and cost a month at 300,000 questions a day, for each way (LLM 12 and 13), at the real
    library's sizes: a document is about 12.5 chunks (2,000 tokens), a chunk about 160 tokens."""
    card = models.get(model)
    system, question, answer = 80, 25, 120
    lib = scaled_library_tokens()
    whole3 = 3 * REAL_CHUNKS / REAL_LIBRARY * CHUNK_TOKENS
    rag = P.TUNED.k * CHUNK_TOKENS
    out = []
    for name, ctx in [("LLM alone", 0), ("Whole library in every prompt", lib),
                      ("LLM capstone: 3 whole documents", whole3), (f"RAG: {P.TUNED.k} chunks", rag)]:
        inp = system + question + ctx
        fits = inp + answer <= card.context_window
        cost = (inp * card.price_in + answer * card.price_out) / 1e6
        out.append({"way": name, "input tokens per question": int(inp), "fits the context window": "yes" if fits else
                    f"no ({card.context_window:,})", "cost per answer": models.usd(cost),
                    "cost a month": models.usd(cost * per_day * 30) if fits else "-"})
    return out
