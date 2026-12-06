"""The capstone: upgrade the LLM track's assistant to RAG, measure it, and write the one-page summary.

    from raglab import capstone
    s = capstone.evaluate(cfg)              # search, answers, citations, cost and capacity in one dict
    capstone.summary(s, baseline)           # markdown, one page, for a manager
"""
from __future__ import annotations

from dataclasses import replace

from llmlab import grounding, models, tokens

from . import answer as A
from . import measure
from . import pipeline as P

SYSTEM_TOKENS = tokens.estimate(A.SYSTEM)
# Rough seconds per step, for a latency budget. Assumptions to replace with your own measurements.
LATENCY = {"rewrite (a small model)": 0.5, "embed the query": 0.05, "search (HNSW + BM25)": 0.03,
           "rerank (20 chunks)": 0.4, "HyDE (a small model)": 0.8, "answer (streamed, to the first words)": 0.8,
           "answer (complete)": 2.0}


def latency(cfg: P.Config) -> dict:
    steps = {"embed the query": LATENCY["embed the query"], "search (HNSW + BM25)": LATENCY["search (HNSW + BM25)"],
             "answer (complete)": LATENCY["answer (complete)"]}
    if cfg.rewrite and cfg.rewrite != "offline":
        steps["rewrite (a small model)"] = LATENCY["rewrite (a small model)"]
    if cfg.hyde and cfg.hyde != "offline":
        steps["HyDE (a small model)"] = LATENCY["HyDE (a small model)"]
    if cfg.rerank and cfg.rerank != "offline":
        steps["rerank (20 chunks)"] = LATENCY["rerank (20 chunks)"]
    return steps


def evaluate(cfg: P.Config, per_day: int = 300_000, peak_per_second: float = 10.5, session: dict | None = None,
             answers: bool = True) -> dict:
    """Everything the summary needs, measured on the 40 test questions."""
    p = P.Pipeline(cfg, session)
    rep = p.evaluate()
    s = measure.summary(rep)
    right = cites_ok = claims = forbidden = 0
    providers_used, in_tok, out_tok = set(), 0, 0
    if answers:
        for it in measure.GOLDEN:
            o = p.ask(it["question"], it["history"])
            providers_used.add(o["provider"])
            right += it["answer"] is None or it["answer"].lower() in o["answer"].lower()
            claims += len(o["checks"])
            cites_ok += sum(c["ok"] for c in o["checks"])
            forbidden += any(c.doc in it["forbidden"] for c in o["context"])
            in_tok += o["input tokens"]
            out_tok += o["output tokens"]
    n = len(measure.GOLDEN)
    m = models.get(cfg.model)
    ctx = p.context_tokens()
    inp = SYSTEM_TOKENS + 30 + ctx if not answers else in_tok / n
    out = 120 if not answers else max(out_tok / n, 1)
    per_answer = (inp * m.price_in + out * m.price_out) / 1e6
    extra_calls = sum(1 for x in (cfg.rewrite, cfg.hyde, cfg.rerank) if x and x != "offline")
    extra = extra_calls * (250 * m.price_in + 40 * m.price_out) / 1e6
    lat = latency(cfg)
    secs = sum(lat.values())
    return {"config": cfg, "label": cfg.label(), "model": m.label, "k": rep["k"],
            "recall": s[f"recall@{rep['k']}"], "range": s["range"], "mrr": s["MRR"], "ndcg": s[f"nDCG@{rep['k']}"],
            "forbidden_found": s["questions with forbidden chunks"], "n": n,
            "answers_right": right / n if answers else None, "claims_supported": cites_ok / claims if claims else None,
            "forbidden_read": forbidden, "tokens_in": round(inp), "tokens_out": round(out),
            "cost_per_answer": per_answer + extra, "monthly": (per_answer + extra) * per_day * 30, "per_day": per_day,
            "latency": lat, "seconds": secs, "concurrent_at_peak": peak_per_second * secs,
            "peak": peak_per_second, "weakest": sorted(measure.by_kind(rep), key=lambda r: r[f"recall@{rep['k']}"])[:3],
            "providers": sorted(providers_used) or ["not run"]}


def summary(s: dict, base: dict | None = None, recommendation: str = "") -> str:
    def vs(key, fmt="{:.0%}"):
        return f" (LLM capstone: {fmt.format(base[key])})" if base and base.get(key) is not None else ""
    k = s["k"]
    lines = [
        "# HelpDesk: from the LLM capstone to RAG",
        "",
        f"**Recommendation:** {recommendation or 'write yours in the notebook'}",
        "",
        f"**Pipeline:** {s['label']} · answers by {s['model']}",
        "",
        "| | |",
        "|---|---|",
        f"| Right chunk in the top {k} (recall@{k}) | {s['recall']:.0%}, probably {s['range']}{vs('recall')} |",
        f"| Right chunk first (MRR) | {s['mrr']:.2f}" + (f" (LLM capstone: {base['mrr']:.2f})" if base else "") + " |",
        f"| Questions where old, draft or internal text reached the model | {s['forbidden_read']} of {s['n']}"
        + (f" (LLM capstone: {base['forbidden_read']})" if base else "") + " |",
    ]
    if s["answers_right"] is not None:
        lines += [f"| Answers with the key fact | {s['answers_right']:.0%}{vs('answers_right')} |",
                  f"| Claims supported by the chunk they cite | {s['claims_supported']:.0%} |"]
    lines += [
        f"| Tokens per answer | {s['tokens_in']:,} in, {s['tokens_out']:,} out |",
        f"| Cost | {models.usd(s['cost_per_answer'])} an answer · about {models.usd(s['monthly'])} a month at "
        f"{s['per_day']:,} a day |",
        f"| Latency (estimate) | about {s['seconds']:.1f} s · {s['concurrent_at_peak']:.0f} requests in flight at the "
        f"peak of {s['peak']} a second |",
        "",
        "**Weakest kinds of question:** " + ", ".join(f"{w['kind']} ({w[f'recall@{k}']:.0%} of {w['n']})"
                                                       for w in s["weakest"]),
        "",
        "**Risks and what we do about them**",
        "- Outdated or internal answers: metadata filters (active, customer-facing) applied before search.",
        "- Wrong answers with a citation: every claim is checked against the chunk it cites; unsupported claims are "
        "removed.",
        "- Search drifts when documents, chunking or models change: re-run the 40-question test (and grow it from "
        "real complaints) before every change.",
        "",
        f"<sub>Answered by: {', '.join(s['providers'])}. "
        + ("Some numbers come from the offline reader and toy embeddings, not real models: re-run with keys before "
           "deciding." if "offline" in s["providers"] else "Real model answers.")
        + " Latency figures are assumptions: measure your own.</sub>",
    ]
    return "\n".join(lines)


def tune(cfg: P.Config, **changes) -> P.Config:
    return replace(cfg, **changes)
