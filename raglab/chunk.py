"""Step 2 · Chunk: concepts 3 (chunking strategies), 19 (parent-child) and 18 (contextual retrieval).

    from raglab import chunk
    chunks = chunk.make(docs, strategy="heading")               # fixed | sentence | heading
    chunks = chunk.make(docs, strategy="parent-child")          # search sentences, answer with §3–§4
    chunks = chunk.add_context(chunks, docs)                    # "[From POL-12 v7, Duplicate ..., §3 Timeline]"

A Chunk keeps where it came from (document, section, metadata), so search can filter it and the answer can cite it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, replace

from llmlab import tokens

from .parse import Doc

STRATEGIES = ["whole document", "fixed", "sentence", "heading", "parent-child"]


@dataclass
class Chunk:
    id: str                    # pol-12-v7-s3 (a citation ID: lowercase, digits and dashes)
    doc: str                   # pol-12-v7
    label: str                 # POL-12 v7 §3
    section: str               # §3 Timeline
    text: str
    meta: dict = field(default_factory=dict)
    prefix: str = ""           # contextual retrieval: a line saying where this chunk comes from
    parent: str | None = None  # parent-child: the bigger chunk the answer gets

    @property
    def search_text(self) -> str:
        """What gets embedded and keyword-indexed: the prefix (if any) and the text."""
        return f"{self.prefix}\n{self.text}" if self.prefix else self.text

    @property
    def tokens(self) -> int:
        return tokens.estimate(self.search_text)


def _sections(doc: Doc) -> list[tuple[str, str]]:
    """(heading, body) pairs from the parsed markdown. Text before the first heading has heading ''."""
    out, head, body = [], "", []
    for line in doc.text.split("\n"):
        if line.startswith("## "):
            if body:
                out.append((head, "\n".join(body).strip()))
            head, body = line[3:].strip(), []
        elif line.startswith("# "):
            continue
        elif line.strip():
            body.append(line)
    if body:
        out.append((head, "\n".join(body).strip()))
    return out


def _short(head: str) -> str:
    """'§3 Timeline' -> '§3'; FAQ headings stay as they are."""
    m = re.match(r"(§\d+)", head)
    return m.group(1) if m else head


def _sid(head: str, i: int) -> str:
    m = re.match(r"§(\d+)", head)
    return f"s{m.group(1)}" if m else f"s{i + 1}"


def sentences(text: str) -> list[str]:
    out = []
    for line in text.split("\n"):
        out += [line] if " | " in line else [s for s in re.split(r"(?<=[.?!])\s+", line.strip()) if s]
    return out


def _words_windows(text: str, size: int, overlap: int) -> list[str]:
    w = text.split()
    step = max(1, size - overlap)
    return [" ".join(w[i:i + size]) for i in range(0, max(len(w) - overlap, 1), step)]


def _meta(doc: Doc) -> dict:
    return {k: v for k, v in doc.meta.items() if k in ("id", "version", "status", "audience", "product",
                                                     "effective", "title")}


def whole(doc: Doc) -> Chunk:
    """No chunking: the whole document is one piece (what the LLM track's capstone did with whole articles)."""
    body = re.sub(r"^# .*\n?", "", doc.text, flags=re.M).strip()
    return Chunk(f"{doc.key}", doc.key, doc.label, "", body, _meta(doc))


def fixed(doc: Doc, size: int = 60, overlap: int = 10) -> list[Chunk]:
    """Every `size` words, whatever they say: simple, and it cuts sentences, sections and tables in half."""
    flat = re.sub(r"^#+ ", "", doc.text, flags=re.M)
    return [Chunk(f"{doc.key}-c{i + 1}", doc.key, f"{doc.label} part {i + 1}", "", t, _meta(doc))
            for i, t in enumerate(_words_windows(flat, size, overlap))]


def by_sentence(doc: Doc, size: int = 60) -> list[Chunk]:
    """Whole sentences, packed up to about `size` words: never cuts a sentence, ignores headings."""
    out, cur = [], []
    for s in sentences(re.sub(r"^#+ .*$", "", doc.text, flags=re.M)):
        if cur and len(" ".join(cur + [s]).split()) > size:
            out.append(" ".join(cur))
            cur = []
        cur.append(s)
    if cur:
        out.append(" ".join(cur))
    return [Chunk(f"{doc.key}-p{i + 1}", doc.key, f"{doc.label} part {i + 1}", "", t, _meta(doc))
            for i, t in enumerate(out)]


def by_heading(doc: Doc, max_words: int = 200) -> list[Chunk]:
    """One chunk per section, as the author structured it (long sections are split by sentence)."""
    out = []
    for i, (head, body) in enumerate(_sections(doc)):
        parts = [body] if len(body.split()) <= max_words else [
            c.text for c in by_sentence(Doc(doc.key, doc.label, doc.title, body, doc.meta), max_words)]
        for j, part in enumerate(parts):
            sid = _sid(head, i) + (f"-{j + 1}" if len(parts) > 1 else "")
            label = f"{doc.label} {_short(head)}" if head else doc.label
            out.append(Chunk(f"{doc.key}-{sid}", doc.key, label, head, part, _meta(doc)))
    return out


def parent_child(doc: Doc, sections_per_parent: int = 2) -> tuple[list[Chunk], dict[str, Chunk]]:
    """Children are single sentences (or table rows), for precise search. Parents are runs of
    `sections_per_parent` sections (§1–§2, §3–§4, ...), for the answer."""
    secs = _sections(doc)
    children, parents = [], {}
    for p in range(0, len(secs), sections_per_parent):
        group = secs[p:p + sections_per_parent]
        heads = [_short(h) for h, _ in group if h]
        pid = f"{doc.key}-{_sid(group[0][0], p)}" + (f"-{_sid(group[-1][0], p + len(group) - 1)[1:]}"
                                                     if len(group) > 1 else "")
        plabel = f"{doc.label} " + ("–".join([heads[0], heads[-1]]) if len(heads) > 1 else (heads[0] if heads else ""))
        ptext = "\n".join(f"## {h}\n{b}" if h else b for h, b in group)
        parents[pid] = Chunk(pid, doc.key, plabel.strip(), ", ".join(h for h, _ in group), ptext, _meta(doc))
        for k, (head, body) in enumerate(group):
            for j, s in enumerate(sentences(body)):
                sid = _sid(head, p + k)
                children.append(Chunk(f"{doc.key}-{sid}-{j + 1}", doc.key,
                                      f"{doc.label} {_short(head)}" if head else doc.label, head, s, _meta(doc),
                                      parent=pid))
    return children, parents


def make(docs: list[Doc], strategy: str = "heading", size: int = 60, overlap: int = 10) -> list[Chunk]:
    """Chunk every document. For parent-child, returns the children; their parents are in PARENTS."""
    out = []
    PARENTS.clear()
    for d in docs:
        if strategy == "whole document":
            out.append(whole(d))
        elif strategy == "fixed":
            out += fixed(d, size, overlap)
        elif strategy == "sentence":
            out += by_sentence(d, size)
        elif strategy == "heading":
            out += by_heading(d)
        elif strategy == "parent-child":
            kids, parents = parent_child(d)
            out += kids
            PARENTS.update(parents)
        else:
            raise ValueError(f"strategy must be one of {STRATEGIES}")
    return out


PARENTS: dict[str, Chunk] = {}      # filled by make(..., "parent-child"): parent id -> parent chunk


def expand(found: list[Chunk], parents: dict[str, Chunk] | None = None) -> list[Chunk]:
    """Parent-child: swap each found child for its parent, once, keeping the order found."""
    parents = PARENTS if parents is None else parents
    out, seen = [], set()
    for c in found:
        p = parents.get(c.parent) if c.parent else None
        pick = p or c
        if pick.id not in seen:
            seen.add(pick.id)
            out.append(pick)
    return out


# ----------------------------------------------------------------------------- concept 18
def context_line(c: Chunk) -> str:
    """The offline contextual prefix: where the chunk comes from, written by a rule, not a model."""
    where = f", {c.section}" if c.section else ""
    return f"[From {c.meta.get('id', '')} {c.meta.get('version', '')}, {c.meta.get('title', '')}{where}]"


CONTEXT_PROMPT = ("Here is a document:\n<document>\n{doc}\n</document>\nHere is a chunk from it:\n<chunk>\n{chunk}\n"
                  "</chunk>\nWrite one short sentence that situates this chunk within the document, to help a search "
                  "engine find it. Name the document and what the chunk is about. Answer with the sentence only.")


def add_context(chunks: list[Chunk], docs: list[Doc], model: str | None = None, session: dict | None = None,
                limit: int | None = None) -> list[Chunk]:
    """Concept 18: put a line of context in front of each chunk before it is indexed.

    With model=None, the prefix is a rule-made line (document, title, section). With a model, the model writes it
    from the whole document; the document goes first and is cached (LLM concept 10), so only the first chunk of
    each document pays full price for it. `limit` caps how many chunks call the model (the rest get the rule)."""
    by_doc = {d.key: d for d in docs}
    out = []
    for i, c in enumerate(chunks):
        if model and (limit is None or i < limit):
            from llmlab import providers
            req = providers.Request(system="You write short context lines for search.",
                                    user=CONTEXT_PROMPT.format(doc=by_doc[c.doc].text, chunk=c.text),
                                    max_tokens=120, cache=True)
            r = providers.run(model, req, session)
            line = r.text.strip().split("\n")[0] if r.provider not in ("offline",) else context_line(c)
        else:
            line = context_line(c)
        out.append(replace(c, prefix=line))
    return out


def context_cost(chunks: list[Chunk], docs: list[Doc], model: str = "haiku", cached: bool = True,
                 scale_to: int | None = None) -> dict:
    """What writing a prefix for every chunk costs, with and without caching the document (LLM 10, 12)."""
    from llmlab import models
    card = models.get(model)
    by_doc = {d.key: tokens.estimate(d.text) for d in docs}
    seen, inp, cached_in = set(), 0, 0
    for c in chunks:
        doc_t = by_doc[c.doc] + 60
        if cached and c.doc in seen:
            cached_in += doc_t
        else:
            inp += doc_t
        seen.add(c.doc)
        inp += tokens.estimate(c.text)
    out_t = 30 * len(chunks)
    cache_price = card.cache_read if card.cache_read is not None else card.price_in * 0.1
    cost = (inp * card.price_in + cached_in * cache_price + out_t * card.price_out) / 1e6
    factor = (scale_to / len(chunks)) if scale_to else 1
    return {"chunks": scale_to or len(chunks), "input tokens": int((inp + cached_in) * factor),
            "of which cached": int(cached_in * factor), "cost": cost * factor}
