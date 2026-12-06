"""The 27 AI System Design concepts, the 7 steps (one lab each), the 6 chains, and the links back to the earlier
tracks.

Numbers follow the AI System Design decks (Beginners, Intermediate, Advanced). "SD 18" is concept 18 of this track;
"LLM 10" and "RAG 13" are concepts of the LLM Concepts and RAG Concepts tracks.

The rule for links: a lab names only the earlier concepts it actually uses, in one line each, with a link to the lab
that teaches them. It never re-teaches them.

    from sdlab import concepts
    concepts.back_box(18)          # markdown: the earlier concepts SD 18 uses, one line each, linked
"""
from __future__ import annotations

import html

from llmlab import concepts as llm
from raglab import concepts as rag

TRACK = "SD"

# id: (name, step, one line, as in the decks)
CONCEPTS: dict[int, tuple[str, int, str]] = {
    1: ("Load balancing", 1, "Spread requests over many servers so none is overloaded."),
    2: ("Model routing", 2, "Send each request to the cheapest model that can handle it well."),
    3: ("Streaming responses", 5, "Show the answer word by word as it is written."),
    4: ("Time to first token", 5, "How long until the first words appear: the wait users actually feel."),
    5: ("Token budgets", 3, "Set a limit on how many tokens each request and tenant may use."),
    6: ("Context window management", 3, "Decide what goes into the model's limited working memory."),
    7: ("Provider rate limits", 6, "Providers cap how much you can send them per minute."),
    8: ("Timeouts", 6, "Decide how long to wait before giving up."),
    9: ("Circuit breakers", 6, "Stop calling a service that keeps failing, and test it again later."),
    10: ("Async job pipelines", 7, "Put work that can wait into a queue and do it in the background."),
    11: ("Multi-tenant design", 1, "Many customers or apps share one platform, safely and fairly."),
    12: ("RAG vs fine-tuning", 2, "Give the model your knowledge by looking it up, or by training it in."),
    13: ("Cost optimization", 7, "Lower the cost per answer without making answers worse."),
    14: ("CDNs", 1, "Serve the parts that never change from servers close to the user."),
    15: ("Model fallbacks", 6, "Have a plan B (and C) when a model is unavailable."),
    16: ("LLM gateways (LiteLLM)", 2, "One front door for every model, with the rules in one place."),
    17: ("Semantic caching", 3, "Answer repeated questions from memory, even when the words differ."),
    18: ("Prefix caching", 3, "Reuse the work already done on the same start of a prompt."),
    19: ("Load shedding", 6, "When overloaded, drop the least important work first."),
    20: ("Single-flight locks", 3, "When many identical requests arrive at once, make only one model call."),
    21: ("Throughput vs latency", 4, "Serve many users per second, or each user fast: you trade one for the other."),
    22: ("Inference serving with vLLM", 4, "An engine that runs open models on your own GPUs, efficiently."),
    23: ("Continuous batching", 4, "Let requests join and leave the GPU's batch at every step."),
    24: ("PagedAttention", 4, "Store each conversation's working memory in small pages, with no waste."),
    25: ("Speculative decoding", 4, "A small model guesses ahead; the big model checks several words at once."),
    26: ("GPU vs API cost", 7, "Rent a model per token, or run it yourself on GPUs paid by the hour."),
    27: ("Batch inference", 7, "Send many requests together to run later, at a lower price."),
}

# lab: (title, the question it answers, concept ids in deck order, notebook name)
LABS: dict[int, tuple[str, str, list[int], str]] = {
    1: ("Arrive", "How does the request reach a healthy server, fast, and for the right tenant?", [14, 1, 11],
        "01_arrive"),
    2: ("Gateway & route", "Which model should answer, and how does it know ExampleBank's policies?", [16, 2, 12],
        "02_gateway_and_route"),
    3: ("Budget & cache", "Does it fit the budget, and can we reuse work already done?", [5, 6, 18, 17, 20],
        "03_budget_and_cache"),
    4: ("Serve the model", "How does one GPU serve many conversations at once?", [21, 22, 23, 24, 25],
        "04_serve_the_model"),
    5: ("Stream back", "How soon does Asha see the first words?", [3, 4], "05_stream_back"),
    6: ("Survive failure", "What if a provider is full, slow or down?", [7, 8, 9, 15, 19], "06_survive_failure"),
    7: ("Scale & spend", "What can wait, where should models run, and what does it all cost?", [10, 27, 26, 13],
        "07_scale_and_spend"),
}

CHAINS = {
    "Traffic": [14, 1, 16, 2, 12],
    "Budget": [11, 5, 17, 20],
    "Latency": [6, 18, 4, 3],
    "Serving": [21, 22, 23, 24, 25],
    "Resilience": [7, 8, 9, 15, 19],
    "Cost": [10, 27, 26, 13],
}
CHAIN_LINES = {
    "Traffic": "How a request finds its way to the right model.",
    "Budget": "Sharing limited tokens fairly, and never paying twice for the same answer.",
    "Latency": "What the user feels: how soon the first words appear.",
    "Serving": "How one GPU serves many users at once.",
    "Resilience": "What happens when a provider is slow, full or down.",
    "Cost": "Spending less without making users wait.",
}
LAB_COLOURS = {1: "#0f766e", 2: "#2563eb", 3: "#7c3aed", 4: "#c026d3", 5: "#dc2626", 6: "#d97706", 7: "#059669"}

# SD concept -> [(track, earlier concept id, how this concept uses it)]. Only the earlier concepts each one really
# uses. Concepts with no entry are new in this track (CDNs, load balancing, single-flight, load shedding...).
BACK: dict[int, list[tuple[str, int, str]]] = {
    11: [("RAG", 8, "the tenant is one more metadata filter: retail requests only search retail documents")],
    16: [("LLM", 22, "the course's own `providers.run` is a small gateway: one call, any provider, the key "
                     "picked for you")],
    2: [("LLM", 16, "routing is model selection done per request: the cheapest model that passes, every time"),
        ("LLM", 19, "only the hardest few percent need a reasoning model")],
    12: [("RAG", 1, "RAG keeps knowledge current: a changed policy is re-indexed, not re-trained"),
         ("LLM", 23, "fine-tuning (LoRA) teaches style and habits, not this month's fee table")],
    5: [("LLM", 13, "a budget is checked before the call, so tokens are estimated first"),
        ("LLM", 12, "every token in the budget has a price")],
    6: [("LLM", 4, "the window is the hard limit; management decides what earns a place in it"),
        ("RAG", 19, "send the section that answers, not the whole document")],
    18: [("LLM", 10, "the same prompt caching, now worth thousands of dollars a day at a million requests"),
         ("LLM", 11, "the cache only works if the stable part comes first")],
    17: [("RAG", 4, "a semantic cache looks questions up by meaning, with the same embeddings"),
         ("RAG", 5, "a hit is a cosine similarity above a threshold")],
    21: [("LLM", 2, "the model writes one token per step, so every step serves the whole batch")],
    22: [("LLM", 21, "you can only serve a model yourself if its weights are open"),
         ("LLM", 25, "quantized weights leave more GPU memory for conversations")],
    23: [("LLM", 17, "each conversation in the batch keeps its own KV cache between steps")],
    24: [("LLM", 17, "the KV cache is the memory PagedAttention stores in pages")],
    25: [("LLM", 26, "a small draft model, like a distilled student, guesses for the big one")],
    3: [("LLM", 2, "tokens come out one at a time anyway: streaming just shows them as they come")],
    4: [("LLM", 10, "a cached prefix is read faster, so the first token comes sooner"),
        ("RAG", 11, "every search step before the model (rerank, rewrite) adds to the wait")],
    7: [("LLM", 12, "limits are counted in tokens per minute, the same tokens you pay for")],
    15: [("LLM", 16, "plan B must also pass your test set: a fallback is a second model choice")],
    10: [("RAG", 18, "indexing jobs like writing 30,000 contextual prefixes already ran in the background")],
    27: [("LLM", 12, "batch prices are about half the normal token price")],
    26: [("LLM", 21, "running it yourself needs an open model"),
         ("LLM", 25, "a quantized model fits on fewer, cheaper GPUs")],
    13: [("LLM", 12, "cost per answer is tokens times price"),
         ("RAG", 3, "smaller, better chunks are fewer tokens on every answer")],
}

NOTEBOOK = {"LLM": "https://colab.research.google.com/github/aashaysocial27-maker/llm-concepts-labs/blob/main/notebooks/",
            "RAG": "https://colab.research.google.com/github/aashaysocial27-maker/rag-concepts-labs/blob/main/notebooks/",
            "SD": "https://colab.research.google.com/github/aashaysocial27-maker/ai-system-design-labs/blob/main/notebooks/"}


def name(cid: int) -> str:
    return f"{cid} · {CONCEPTS[cid][0]}"


def step_of(cid: int) -> int:
    return CONCEPTS[cid][1]


def chain_of(cid: int) -> str:
    return next(c for c, ids in CHAINS.items() if cid in ids)


def earlier(track: str, cid: int) -> dict:
    """An earlier concept: its label, one line, and the lab (and notebook) that teaches it."""
    reg = {"LLM": llm, "RAG": rag}[track]
    title, lab, line = reg.CONCEPTS[cid]
    nb = reg.LABS[lab][3]
    return {"label": f"{track} {cid} · {title}", "line": line, "lab": f"{track} Lab {lab}",
            "url": f"{NOTEBOOK[track]}{nb}.ipynb", "track": track, "id": cid}


def links(*ids: int) -> list[dict]:
    """Every (SD concept, earlier concept, why) for these concepts, in order."""
    out = []
    for i in ids:
        for track, cid, why in BACK.get(i, []):
            out.append({"sd": i, **earlier(track, cid), "why": why})
    return out


def back_box(*ids: int, heading: str = "⬅ From earlier tracks") -> str:
    """Markdown: only the earlier concepts these SD concepts use, one line each, linked. Not a re-lesson."""
    rows = links(*ids)
    if not rows:
        return ""
    lines = [f"> - **SD {r['sd']}** uses [**{r['label']}**]({r['url']}) ({r['lab']}): {r['why']}." for r in rows]
    return (f"> #### {heading}\n> You've met these before. One line each; click to revisit.\n" + "\n".join(lines))


def chip(track: str, cid: int) -> str:
    """A small inline mark, e.g. next to a number in the playground: 'LLM 10'."""
    e = earlier(track, cid)
    return (f'<a href="{e["url"]}" target="_blank" title="{html.escape(e["label"] + ": " + e["line"])}" '
            f'style="font:600 11px system-ui;padding:1px 6px;border-radius:8px;background:#eef2ff;color:#3730a3;'
            f'text-decoration:none;margin-left:4px">{track} {cid}</a>')


def bridge_table() -> str:
    rows = ["| System Design concept | Builds on | How |", "|---|---|---|"]
    for i in sorted(CONCEPTS):
        for r in links(i):
            rows.append(f"| SD {name(i)} | [{r['label']}]({r['url']}) ({r['lab']}) | {r['why']} |")
        if not BACK.get(i):
            rows.append(f"| SD {name(i)} | new in this track | |")
    return "\n".join(rows)


def coverage_table() -> str:
    rows = ["| # | Concept | Lab | Chain | In one line |", "|---|---|---|---|---|"]
    for i, (n, step, line) in sorted(CONCEPTS.items(), key=lambda kv: (kv[1][1], LABS[kv[1][1]][2].index(kv[0]))):
        rows.append(f"| {i} | {n} | {step} · {LABS[step][0]} | {chain_of(i)} | {line} |")
    return "\n".join(rows)


def map_html(highlight=()) -> str:
    cols = []
    for lab, (title, _, ids, _) in LABS.items():
        chips_ = "".join(
            f'<div style="margin:3px 0;padding:4px 6px;border-radius:6px;font:12px system-ui;'
            f'background:{LAB_COLOURS[lab] if i in highlight else "#f3f4f6"};'
            f'color:{"white" if i in highlight else "#111827"}"><b>{i}</b> {html.escape(CONCEPTS[i][0])}'
            + "".join(f'<div style="font-size:10px;opacity:.75">← {t} {c}</div>' for t, c, _ in BACK.get(i, []))
            + "</div>" for i in ids)
        cols.append(f'<div style="flex:1;min-width:120px"><div style="font:700 12px system-ui;color:'
                    f'{LAB_COLOURS[lab]}">{lab} · {html.escape(title)}</div>{chips_}</div>')
    return f'<div style="display:flex;gap:8px;flex-wrap:wrap">{"".join(cols)}</div>'


def check() -> None:
    assert sorted(CONCEPTS) == list(range(1, 28))
    assert sorted(i for ids in CHAINS.values() for i in ids) == list(range(1, 28))
    assert sorted(i for _, _, ids, _ in LABS.values() for i in ids) == list(range(1, 28))
    for i, (_, step, _) in CONCEPTS.items():
        assert i in LABS[step][2], i
    for i, refs in BACK.items():
        assert i in CONCEPTS
        for track, cid, why in refs:
            assert track in ("LLM", "RAG") and earlier(track, cid)["label"], (i, track, cid)
            assert why and not why.endswith("."), (i, why)
