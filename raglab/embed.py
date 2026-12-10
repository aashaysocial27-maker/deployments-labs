"""Concepts 6 (embeddings) and 7 (cosine similarity).

    from raglab import embed
    v = embed.embed(["charged twice for my bill", "duplicate bill payment"])     # offline: the toy model
    embed.cosine(v[0], v[1])
    v = embed.embed(texts, "embeddings: OpenAI", session)                        # a real embedding model

The offline "toy meaning" model is NOT a trained embedding model. Each dimension is a meaning group from
raglab.text.GROUPS (so 'twice', 'double' and 'do baar' share one), plus hashed word and letter features. It shows
what embeddings do (similar meaning, nearby vectors) and one thing they're bad at: exact codes like POL-07 and
DR-4471, which it ignores, as real embedding models often blur them.
"""
from __future__ import annotations

import hashlib
import math
from collections import Counter

import numpy as np

from . import text as T

TOY = "toy meaning"
REAL = {"embeddings: OpenAI": "openai", "embeddings: Gemini": "gemini", "embeddings: small open model": "local"}
MODELS = [TOY, *REAL]
GROUP_NAMES = list(T.GROUPS)
HASH_DIM = 96


def _h(s: str, dim: int) -> int:
    return int(hashlib.md5(s.encode()).hexdigest()[:8], 16) % dim


def _idf() -> dict[str, float]:
    from .corpus_data import DOCS, clean_text
    df, n = Counter(), len(DOCS)
    for d in DOCS:
        df.update(set(T.groups(clean_text(d))))
    return {g: math.log(1 + n / (1 + df[g])) for g in GROUP_NAMES}


IDF = _idf()


def toy_vector(text: str) -> np.ndarray:
    v = np.zeros(len(GROUP_NAMES) + 2 * HASH_DIM)
    toks = [t for t in T.tokens(text) if t.isalpha()]          # codes and numbers are ignored
    for t in toks:
        g = T.GROUP_OF.get(t)
        if g:
            v[GROUP_NAMES.index(g)] += IDF[g]
        else:
            v[len(GROUP_NAMES) + _h(t, HASH_DIM)] += 0.6
        padded = f"#{t}#"
        for i in range(len(padded) - 2):                     # letter trigrams: 'refnd' still looks like 'refund'
            v[len(GROUP_NAMES) + HASH_DIM + _h(padded[i:i + 3], HASH_DIM)] += 0.12
    n = np.linalg.norm(v)
    return v / n if n else v


def embed(texts: list[str], model: str = TOY, session: dict | None = None) -> np.ndarray:
    """Vectors of length 1, one row per text. Real models are called once per new text (llmlab caches them)."""
    if model == TOY:
        return np.array([toy_vector(t) for t in texts])
    if model not in REAL:
        raise ValueError(f"model must be one of {MODELS}")
    from llmlab import search
    return np.vstack([search.embed(texts[i:i + 64], REAL[model], session) for i in range(0, len(texts), 64)])


def available(session: dict | None = None) -> list[str]:
    """The toy model always; real ones when their key is there (or the small open model is loaded)."""
    from llmlab import keys, search
    out = [TOY] + [m for m, p in REAL.items() if p != "local" and keys.get(p, session)]
    return out + (["embeddings: small open model"] if "m" in search._LOCAL else [])


def cosine(a, b) -> float:
    """Concept 7: the angle between two meanings. 1 = same direction, 0 = unrelated."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    return float(a @ b / (na * nb)) if na and nb else 0.0


def explain(text: str, top: int = 6) -> list[tuple[str, float]]:
    """The toy vector's biggest meaning dimensions, so you can see what it 'understood'."""
    v = toy_vector(text)[: len(GROUP_NAMES)]
    order = np.argsort(-v)[:top]
    return [(GROUP_NAMES[i], round(float(v[i]), 2)) for i in order if v[i] > 0]
