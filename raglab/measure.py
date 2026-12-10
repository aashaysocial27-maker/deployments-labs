"""Step 7 · Measure: concepts 20 (recall@k) and 21 (MRR and nDCG).

    from raglab import measure
    GOLDEN = measure.GOLDEN                                     # 40 questions, each with the text that answers it
    rep = measure.run(search_fn, k=5)                          # search_fn(item) -> list of chunks, best first
    measure.summary(rep)                                       # recall@k, MRR, nDCG@k, forbidden chunks found
    measure.by_kind(rep)                                       # where it fails: tables? follow-ups? codes?

A chunk is relevant to a question when it comes from the right document and contains the key text (so the
labels survive any chunking). Each label has a grade: 2 = contains the answer, 1 = helps.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from llmlab.evals import wilson

from .text import norm

GOLDEN = [json.loads(line) for line in
          (Path(__file__).resolve().parent / "data" / "golden.jsonl").read_text(encoding="utf-8").splitlines()]
KINDS = sorted({g["kind"] for g in GOLDEN})


def grade(item: dict, chunk) -> int:
    """How relevant a chunk is to a golden item: 2, 1 or 0."""
    best = 0
    for doc, phrase, g in item["relevant"]:
        if chunk.doc == doc and norm(phrase) in norm(chunk.text):
            best = max(best, g)
    return best


def first_hit(item: dict, chunks) -> int | None:
    """Rank (from 1) of the first chunk with the answer (grade 2, or the best grade the item has)."""
    top = max(g for _, _, g in item["relevant"])
    return next((i + 1 for i, c in enumerate(chunks) if grade(item, c) >= top), None)


def recall_at(item: dict, chunks, k: int) -> bool:
    """Concept 20: is a chunk with the answer in the top k?"""
    r = first_hit(item, chunks)
    return r is not None and r <= k


def reciprocal_rank(item: dict, chunks) -> float:
    """Concept 21: 1 / rank of the first chunk with the answer (0 if it isn't found)."""
    r = first_hit(item, chunks)
    return 1 / r if r else 0.0


def ndcg_at(item: dict, chunks, k: int) -> float:
    """Concept 21: graded gain, discounted by position, divided by the best possible order."""
    gains = [grade(item, c) for c in chunks[:k]]
    dcg = sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(gains))
    ideal = sorted((g for _, _, g in item["relevant"]), reverse=True)[:k]
    idcg = sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(ideal))
    return dcg / idcg if idcg else 0.0


def forbidden_in(item: dict, chunks, k: int) -> list[str]:
    """Chunks in the top k that must never reach a customer for this question (old, draft or internal)."""
    return [c.label for c in chunks[:k] if c.doc in item.get("forbidden", [])]


def run(search, k: int = 5, items=None, depth: int = 20) -> dict:
    """search(item) -> chunks, best first. Scores every item; keeps the top `depth` for MRR."""
    rows = []
    for it in items or GOLDEN:
        found = list(search(it))[:depth]
        rows.append({"id": it["id"], "kind": it["kind"], "question": it["question"],
                     "first hit": first_hit(it, found), f"recall@{k}": recall_at(it, found, k),
                     "rr": reciprocal_rank(it, found), f"ndcg@{k}": ndcg_at(it, found, k),
                     "forbidden": forbidden_in(it, found, k), "top": [c.label for c in found[:3]]})
    return {"k": k, "rows": rows}


def summary(rep: dict) -> dict:
    k, rows = rep["k"], rep["rows"]
    n = len(rows)
    hits = sum(r[f"recall@{k}"] for r in rows)
    lo, hi = wilson(hits, n)
    return {f"recall@{k}": hits / n, "range": f"{lo:.0%}–{hi:.0%}", "recall@1": sum(r["first hit"] == 1 for r in rows) / n,
            "MRR": sum(r["rr"] for r in rows) / n, f"nDCG@{k}": sum(r[f"ndcg@{k}"] for r in rows) / n,
            "questions with forbidden chunks": sum(bool(r["forbidden"]) for r in rows), "n": n}


def by_kind(rep: dict) -> list[dict]:
    k = rep["k"]
    out = []
    for kind in KINDS:
        rs = [r for r in rep["rows"] if r["kind"] == kind]
        if rs:
            out.append({"kind": kind, "n": len(rs), f"recall@{k}": sum(r[f"recall@{k}"] for r in rs) / len(rs),
                        "MRR": sum(r["rr"] for r in rs) / len(rs),
                        "forbidden": sum(bool(r["forbidden"]) for r in rs)})
    return out


def misses(rep: dict) -> list[dict]:
    k = rep["k"]
    return [{"id": r["id"], "kind": r["kind"], "question": r["question"], "first hit": r["first hit"],
             "top 3": " · ".join(r["top"])} for r in rep["rows"] if not r[f"recall@{k}"]]


def mrr_example(ranks=(2, 1, 4, None, 3)) -> dict:
    """The deck's example: five questions, the right chunk at ranks 2, 1, 4, not found, 3."""
    rr = [1 / r if r else 0 for r in ranks]
    return {"ranks": ["not found" if r is None else r for r in ranks], "1/rank": [round(x, 2) for x in rr],
            "MRR": round(sum(rr) / len(rr), 2)}
