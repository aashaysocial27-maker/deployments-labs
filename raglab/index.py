"""Concept 15 · HNSW indexes: find the nearest vectors fast, without checking every one.

    from raglab import index
    flat = index.Flat(vectors)                  # checks every vector: exact, slow at scale
    hnsw = index.HNSW(vectors, M=8, ef=32)      # a small, readable HNSW: layers of 'nearby' links
    ids, checked = hnsw.search(q, k=5)          # `checked` = how many vectors it compared with q

This HNSW is written for reading, not speed (pure Python + numpy). Real ones (pgvector, FAISS, hnswlib) work the
same way: start at the top layer, walk greedily towards the query, drop a layer, widen the search (ef) at the
bottom.
"""
from __future__ import annotations

import heapq
import math
import random

import numpy as np


class Flat:
    """Brute force: compare the query with every vector. Exact. Cost grows with the number of vectors."""

    def __init__(self, vectors: np.ndarray):
        self.v = np.asarray(vectors, dtype=float)

    def _select(self, base: int, cands: list[int], m: int) -> list[int]:
        """Keep up to m links, closest first, skipping one that is nearer an already-kept link than the base:
        this keeps a few long links between clusters, so the graph stays connected."""
        cands = sorted(set(cands) - {base}, key=lambda c: -float(self.v[c] @ self.v[base]))
        kept = []
        for c in cands:
            sb = self.v[c] @ self.v[base]
            if all(self.v[c] @ self.v[k] < sb for k in kept):
                kept.append(c)
            if len(kept) == m:
                break
        for c in cands:                                   # fill up with the closest if few were diverse
            if len(kept) == m:
                break
            if c not in kept:
                kept.append(c)
        return kept

    def search(self, q, k: int = 5) -> tuple[list[int], int]:
        s = self.v @ np.asarray(q, dtype=float)
        return [int(i) for i in np.argsort(-s)[:k]], len(self.v)


class HNSW:
    """Hierarchical Navigable Small World graph, cosine similarity on unit vectors."""

    def __init__(self, vectors: np.ndarray, M: int = 8, ef_construction: int = 40, ef: int = 32, seed: int = 0):
        self.v = np.asarray(vectors, dtype=float)
        self.M, self.ef_c, self.ef = M, ef_construction, ef
        self.rng = random.Random(seed)
        self.mult = 1 / math.log(M)
        self.links: list[dict[int, list[int]]] = []     # per layer: node -> neighbours
        self.entry, self.top = None, -1
        self.count = 0
        for i in range(len(self.v)):
            self._insert(i)

    def _sim(self, q, ids):
        self.count += len(ids)
        return self.v[ids] @ q

    def _layer_search(self, q, entry: list[int], ef: int, layer: int) -> list[tuple[float, int]]:
        seen = set(entry)
        sims = self._sim(q, entry)
        cand = [(-s, e) for s, e in zip(sims, entry)]          # max-heap by similarity
        best = [(s, e) for s, e in zip(sims, entry)]           # min-heap of the ef best
        heapq.heapify(cand)
        heapq.heapify(best)
        while cand:
            negs, c = heapq.heappop(cand)
            if -negs < best[0][0] and len(best) >= ef:
                break
            nbrs = [n for n in self.links[layer].get(c, []) if n not in seen]
            if not nbrs:
                continue
            seen.update(nbrs)
            for s, n in zip(self._sim(q, nbrs), nbrs):
                if len(best) < ef or s > best[0][0]:
                    heapq.heappush(cand, (-s, n))
                    heapq.heappush(best, (s, n))
                    if len(best) > ef:
                        heapq.heappop(best)
        return sorted(best, reverse=True)

    def _insert(self, i: int):
        level = int(-math.log(1 - self.rng.random()) * self.mult)
        while len(self.links) <= level:
            self.links.append({})
        for layer in range(level + 1):
            self.links[layer].setdefault(i, [])
        if self.entry is None:
            self.entry, self.top = i, level
            return
        q, ep = self.v[i], [self.entry]
        for layer in range(self.top, level, -1):                   # greedy walk down to the new node's level
            ep = [self._layer_search(q, ep, 1, layer)[0][1]]
        for layer in range(min(level, self.top), -1, -1):
            found = self._layer_search(q, ep, self.ef_c, layer)
            m = self.M * (2 if layer == 0 else 1)
            for n in self._select(i, [n for _, n in found], m):
                self.links[layer][i].append(n)
                self.links[layer][n].append(i)
                if len(self.links[layer][n]) > m:
                    self.links[layer][n] = self._select(n, self.links[layer][n], m)
            ep = [n for _, n in found]
        if level > self.top:
            self.entry, self.top = i, level

    def _select(self, base: int, cands: list[int], m: int) -> list[int]:
        """Keep up to m links, closest first, skipping one that is nearer an already-kept link than the base:
        this keeps a few long links between clusters, so the graph stays connected."""
        cands = sorted(set(cands) - {base}, key=lambda c: -float(self.v[c] @ self.v[base]))
        kept = []
        for c in cands:
            sb = self.v[c] @ self.v[base]
            if all(self.v[c] @ self.v[k] < sb for k in kept):
                kept.append(c)
            if len(kept) == m:
                break
        for c in cands:                                   # fill up with the closest if few were diverse
            if len(kept) == m:
                break
            if c not in kept:
                kept.append(c)
        return kept

    def search(self, q, k: int = 5, ef: int | None = None) -> tuple[list[int], int]:
        """The k nearest found, and how many vectors were compared with the query to find them."""
        q = np.asarray(q, dtype=float)
        self.count = 0
        ep = [self.entry]
        for layer in range(self.top, 0, -1):
            ep = [self._layer_search(q, ep, 1, layer)[0][1]]
        found = self._layer_search(q, ep, max(ef or self.ef, k), 0)
        return [n for _, n in found[:k]], self.count

    def layers(self) -> list[int]:
        """How many vectors sit on each layer, bottom first: a few 'motorway' nodes on top, everyone at the bottom."""
        return [len(layer) for layer in self.links]


def random_unit(n: int, dim: int = 64, seed: int = 0, clusters: int = 40) -> np.ndarray:
    """n clustered random vectors of length 1: a stand-in for a big library's embeddings."""
    r = np.random.default_rng(seed)
    centres = r.normal(size=(clusters, dim))
    v = centres[r.integers(0, clusters, n)] + 1.5 * r.normal(size=(n, dim))
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def compare(n: int = 3000, dim: int = 64, k: int = 10, efs=(10, 20, 40, 80), queries: int = 30, M: int = 8,
            seed: int = 0) -> list[dict]:
    """Brute force vs HNSW at several ef settings: vectors compared per query, and recall@k against exact."""
    v = random_unit(n, dim, seed)
    r = np.random.default_rng(seed + 1)                       # questions land near documents, as real ones do
    qs = v[r.integers(0, n, queries)] + 0.5 * r.normal(size=(queries, dim)) / math.sqrt(dim)
    qs = qs / np.linalg.norm(qs, axis=1, keepdims=True)
    flat, h = Flat(v), HNSW(v, M=M, seed=seed)
    exact = [set(flat.search(q, k)[0]) for q in qs]
    rows = [{"search": "brute force (exact)", "vectors compared per query": n, "share of the library": 1.0,
             f"recall@{k} vs exact": 1.0}]
    for ef in efs:
        checked, hit = 0, 0
        for q, ex in zip(qs, exact):
            ids, c = h.search(q, k, ef)
            checked += c
            hit += len(ex & set(ids))
        rows.append({"search": f"HNSW, ef={ef}", "vectors compared per query": round(checked / queries),
                     "share of the library": round(checked / queries / n, 3),
                     f"recall@{k} vs exact": round(hit / (k * queries), 3)})
    return rows
