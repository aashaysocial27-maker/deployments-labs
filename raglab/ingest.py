"""Concept 1 · Data collection & ingestion: gather every document the assistant may need, and keep it up to date.

    from raglab import ingest
    library = ingest.collect()            # every file, with its metadata, duplicates found
    ingest.report(library)                # what's in, what's out, and why
    ingest.changes(old, new)              # which files to re-parse and re-embed after an update
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .sources import DIR


@dataclass
class Source:
    file: str
    id: str
    version: str
    title: str
    status: str            # active | superseded | draft
    audience: str          # customer | internal
    product: str
    effective: str
    format: str            # pdf | html | md
    source: str
    raw: str = field(repr=False, default="")
    hash: str = ""
    duplicate_of: str | None = None

    @property
    def key(self) -> str:
        return f"{self.id}-{self.version}".lower()

    @property
    def label(self) -> str:
        return f"{self.id} {self.version}"


def _fingerprint(raw: str) -> str:
    """A hash of the words only, so the same text at two addresses (or with a different footer URL) matches."""
    text = re.sub(r"<footer>.*?</footer>|https?://\S+", " ", raw, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    return hashlib.sha256(" ".join(text.lower().split()).encode()).hexdigest()[:12]


def collect(folder: Path = DIR) -> list[Source]:
    """Read the manifest and every file it lists; mark exact duplicates (same words, another address)."""
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    seen: dict[str, str] = {}
    out = []
    for m in manifest:
        raw = (folder / m["file"]).read_text(encoding="utf-8")
        s = Source(**m, raw=raw, hash=_fingerprint(raw))
        if s.hash in seen:
            s.duplicate_of = seen[s.hash]
        else:
            seen[s.hash] = s.file
        out.append(s)
    return out


def latest(library: list[Source]) -> dict[str, str]:
    """For each policy id, the newest approved version (drafts don't count)."""
    best: dict[str, Source] = {}
    for s in library:
        if s.status == "draft":
            continue
        if s.id not in best or s.effective > best[s.id].effective:
            best[s.id] = s
    return {k: v.version for k, v in best.items()}


def report(library: list[Source]) -> list[dict]:
    """One row per file: will it be searchable by customers' assistant, and why not?"""
    newest = latest(library)
    rows = []
    for s in library:
        why = []
        if s.duplicate_of:
            why.append(f"duplicate of {s.duplicate_of}")
        if s.status == "draft":
            why.append("draft, not approved")
        elif newest.get(s.id) != s.version:
            why.append(f"superseded by {s.id} {newest[s.id]}")
        if s.audience != "customer":
            why.append("internal: staff only")
        rows.append({"file": s.file, "doc": s.label, "format": s.format, "status": s.status,
                     "audience": s.audience, "product": s.product, "effective": s.effective,
                     "customers see it": "yes" if not why else "no", "why not": "; ".join(why)})
    return rows


def changes(old: list[Source], new: list[Source]) -> dict[str, list[str]]:
    """What a nightly job must do: parse and embed only what's new or changed, delete what's gone."""
    a = {s.file: s.hash for s in old}
    b = {s.file: s.hash for s in new}
    return {"added": sorted(set(b) - set(a)), "removed": sorted(set(a) - set(b)),
            "changed": sorted(f for f in set(a) & set(b) if a[f] != b[f]),
            "unchanged": sorted(f for f in set(a) & set(b) if a[f] == b[f])}


def edited(library: list[Source], file: str, find: str, replace: str) -> list[Source]:
    """A copy of the library with one file edited, to try changes() on."""
    import copy
    out = copy.deepcopy(library)
    for s in out:
        if s.file == file:
            s.raw = s.raw.replace(find, replace)
            s.hash = _fingerprint(s.raw)
    return out
