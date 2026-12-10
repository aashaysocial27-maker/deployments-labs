"""The 21 RAG concepts, the 7 steps (one lab each), the 5 chains, and the bridge back to the LLM track.

Numbers follow the RAG Concepts decks (Beginners, Intermediate, Advanced). "LLM 22" means concept 8 of the LLM
Concepts track (llmlab.concepts), which this course builds on.

    from raglab import concepts
    concepts.bridge_table()        # markdown: each RAG concept and the LLM concepts it builds on
"""
from __future__ import annotations

import html

from llmlab import concepts as llm

# id: (name, step, one line, as in the decks)
CONCEPTS: dict[int, tuple[str, int, str]] = {
    1: ("Data collection & ingestion", 1, "Gather every document the assistant may need, and keep it up to date."),
    2: ("Document parsing", 1, "Turn messy files into clean text, keeping the structure."),
    3: ("Chunking strategies", 2, "Cut documents into pieces small enough to search and to fit in a prompt."),
    4: ("Parent-child chunking", 2, "Search with small pieces, answer with the bigger section."),
    5: ("Contextual retrieval", 2, "Add a short explanation to each chunk before indexing it."),
    6: ("Embeddings", 3, "Turn text into lists of numbers that capture meaning."),
    7: ("Cosine similarity", 3, "Measure how close two meanings are."),
    8: ("HNSW indexes", 3, "Find the nearest vectors fast, without checking every one."),
    9: ("Vector databases", 3, "A database built to store and search vectors."),
    10: ("pgvector", 3, "Vector search inside PostgreSQL."),
    11: ("Query rewriting", 4, "Rewrite the user's question into a better search query."),
    12: ("HyDE", 4, "Search with a pretend answer instead of the question."),
    13: ("BM25", 5, "Classic keyword search that rewards rare, matching words."),
    14: ("Hybrid search", 5, "Combine keyword search and vector search."),
    15: ("Metadata filtering", 5, "Search only the chunks that are allowed and relevant."),
    16: ("Reranking", 5, "Read the short-list closely and put the best first."),
    17: ("Citations", 6, "Show exactly which text each part of the answer came from."),
    18: ("Agentic RAG", 6, "Let the LLM decide what to search, and search again if needed."),
    19: ("GraphRAG", 6, "Retrieve through a map of entities and their relationships."),
    20: ("Recall@k", 7, "How often the right chunk is in the top k results."),
    21: ("MRR & nDCG", 7, "Scores that reward putting the best chunk near the top."),
}

# lab: (title, the question it answers, concept ids in deck order, notebook name)
LABS: dict[int, tuple[str, str, list[int], str]] = {
    1: ("Collect & parse", "What can the assistant read, and is it clean?", [1, 2], "01_collect_and_parse"),
    2: ("Chunk", "What size are the pieces we search?", [3, 4, 5], "02_chunk"),
    3: ("Embed & index", "How do we find meaning, fast?", [6, 7, 8, 9, 10], "03_embed_and_index"),
    4: ("Rewrite the query", "What should we actually search for?", [11, 12], "04_rewrite_the_query"),
    5: ("Retrieve & rank", "Which chunks, in which order?", [13, 14, 15, 16], "05_retrieve_and_rank"),
    6: ("Answer & cite", "What does the model say, and can we prove it?", [17, 18, 19], "06_answer_and_cite"),
    7: ("Measure", "Did search find the right chunk, near the top?", [20, 21], "07_measure"),
}

CHAINS = {
    "Ingest": [1, 2, 3, 4, 5],
    "Vector": [6, 7, 8, 9, 10],
    "Ranking": [13, 14, 15, 16],
    "Question": [11, 12, 18, 19],
    "Trust": [17, 20, 21],
}
CHAIN_LINES = {
    "Ingest": "Garbage in, garbage out: what you collect, parse and cut decides what search can ever find.",
    "Vector": "Meaning as numbers, compared by angle, found fast, stored where your data already lives.",
    "Ranking": "Keywords and meaning together, only what's allowed, then a close read to put the best first.",
    "Question": "Search for what the customer means, not what they typed; search again when one look isn't enough.",
    "Trust": "Show where each claim came from, and measure that search finds it.",
}

LAB_COLOURS = {1: "#0f766e", 2: "#0891b2", 3: "#2563eb", 4: "#7c3aed", 5: "#c026d3", 6: "#dc2626", 7: "#d97706"}

# RAG concept -> [(LLM concept id, how it connects)]. The decks name LLM 12, 13, 21 and 22; the rest are the
# places in the LLM labs where learners already met the idea.
LLM_BRIDGE: dict[int, list[tuple[int, str]]] = {
    1: [(21, "a model can't be grounded on a document nobody collected: missing or stale documents bring back "
             "hallucinations")],
    2: [(10, "parsing junk (page footers, cookie banners) is tokens you pay for and the model has to read past")],
    3: [(12, "chunks exist because the whole library can't fit in the context window"),
        (13, "every chunk you send is input tokens on the bill")],
    6: [(10, "an embedding model reads tokens too, and has its own input limit"),
        (22, "LLM Lab 6, Part E met embeddings as 'search by meaning' to find the article to ground on")],
    7: [(15, "the same dot product that attention uses to decide which tokens matter")],
    9: [(1, "choose a vector database the way you chose a model: hard requirements first, then test")],
    10: [(5, "like running an open model yourself: your data stays in your own database")],
    15: [(6, "the system prompt says what the assistant may do; filters decide what it may read"),
        (22, "grounding on trusted sources only: LLM Lab 6's injection defence, done in the search")],
    13: [(11, "BM25 counts words, the way token estimation counts characters: simple, fast, surprisingly good")],
    14: [(22, "LLM Lab 6, Part E combined keyword and meaning search with the same fusion (RRF)")],
    16: [(1, "a reranker is a small model judging relevance, like LLM Lab 1's AI grader judging answers")],
    18: [(3, "a reasoning model deciding when to search again is thinking spent on retrieval"),
         (20, "the model's decision (search or answer, and what) comes back as structured output")],
    17: [(22, "grounding with IDs (LLM 22): RAG supplies the IDs, and the guard checks each claim"),
         (21, "a citation to the wrong chunk is still a hallucination, with a footnote")],
    20: [(1, "the test set and 'how sure can you be?' from LLM Lab 1, applied to search instead of answers")],
    8: [(23, "like quantization: a little less exact for a lot faster; test that the right chunk is still found")],
    11: [(7, "prompt engineering for the search engine: a clear, complete question finds better chunks"),
         (12, "the conversation history (context window) holds what 'and will I be told?' refers to")],
    12: [(21, "a hallucinated answer, used on purpose: it sounds like the document, so it finds the document")],
    5: [(17, "prompt caching makes writing a prefix for 30,000 chunks affordable (the document is the cached part)"),
          (13, "the prefix adds tokens to every chunk you index and send")],
    4: [(12, "small chunks to search precisely, the bigger section to answer: spending the context window well")],
    19: [(20, "entities and relationships are extracted with structured outputs")],
    21: [(1, "a score you can compare between versions, like accuracy on the LLM test set, with its range")],
}

BUILT_LABS = {1, 2, 3, 4, 5, 6, 7}


def name(cid: int) -> str:
    return f"{cid} · {CONCEPTS[cid][0]}"


def llm_name(cid: int) -> str:
    return f"LLM {cid} · {llm.CONCEPTS[cid][0]}"


LLM_NOTEBOOKS = "https://colab.research.google.com/github/aashaysocial27-maker/llm-concepts-labs/blob/main/notebooks/"


def llm_link(cid: int) -> str:
    """'LLM 17 · Prompt caching', linked to the LLM lab that teaches it (a reference, not a re-lesson)."""
    lab = llm.lab_of(cid)
    return f"[{llm_name(cid)}]({LLM_NOTEBOOKS}{llm.LABS[lab][3]}.ipynb) (LLM Lab {lab})"


def step_of(cid: int) -> int:
    return CONCEPTS[cid][1]


def chain_of(cid: int) -> str:
    return next(c for c, ids in CHAINS.items() if cid in ids)


def from_llm_box(*ids: int) -> str:
    """The 'From the LLM track' box: markdown, for the top of a notebook part or a guide section."""
    lines = []
    for i in ids:
        for lid, why in LLM_BRIDGE.get(i, []):
            lines.append(f"> - **{name(i)}** ← {llm_link(lid)}: {why}.")
    return ("> #### 🔗 From the LLM track\n> Only the earlier concepts this part uses. Click one to revisit it.\n"
            + "\n".join(lines)) if lines else ""


def bridge_table() -> str:
    rows = ["| RAG concept | Builds on (LLM track) | How |", "|---|---|---|"]
    for i in sorted(CONCEPTS):
        for lid, why in LLM_BRIDGE.get(i, []):
            rows.append(f"| {name(i)} | {llm_link(lid)} | {why} |")
    return "\n".join(rows)


def coverage_table() -> str:
    rows = ["| # | Concept | Lab | Chain | In one line |", "|---|---|---|---|---|"]
    for i, (n, step, line) in sorted(CONCEPTS.items()):
        rows.append(f"| {i} | {n} | {step} · {LABS[step][0]} | {chain_of(i)} | {line} |")
    return "\n".join(rows)


def chip(cid: int, active: bool = True) -> str:
    c = LAB_COLOURS[step_of(cid)]
    style = (f"background:{c};color:white" if active else f"border:1px solid {c};color:{c}")
    return (f"<span title='{html.escape(CONCEPTS[cid][2])}' style='{style};border-radius:12px;padding:2px 9px;"
            f"margin:2px;display:inline-block;font-size:12px'>{html.escape(name(cid))}</span>")


def map_html(highlight=()) -> str:
    """The 21 concepts by step, with the LLM concepts each builds on: the bridge map."""
    out = ["<div style='font-family:sans-serif;font-size:13px'>"]
    for lab, (title, q, ids, _) in LABS.items():
        out.append(f"<div style='margin:6px 0'><b style='color:{LAB_COLOURS[lab]}'>Step {lab} · {title}</b> "
                   f"<i style='color:#666'>{html.escape(q)}</i><br>")
        for i in ids:
            links = ", ".join(llm_name(lid) for lid, _ in LLM_BRIDGE.get(i, []))
            out.append(chip(i, not highlight or i in highlight)
                       + (f"<span style='color:#888;font-size:11px'> ← {html.escape(links)}</span>" if links else ""))
        out.append("</div>")
    out.append("</div>")
    return "".join(out)


def check() -> None:
    assert sorted(CONCEPTS) == list(range(1, 22))
    assert sorted(i for ids in CHAINS.values() for i in ids) == list(range(1, 22))
    assert sorted(i for _, _, ids, _ in LABS.values() for i in ids) == list(range(1, 22))
    for i, (_, step, _) in CONCEPTS.items():
        assert i in LABS[step][2], i
    for links in LLM_BRIDGE.values():
        for lid, _ in links:
            assert lid in llm.CONCEPTS, lid
