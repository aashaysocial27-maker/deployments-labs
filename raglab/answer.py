"""Step 6 · Answer & cite: concepts 17 (citations), 18 (agentic RAG) and 19 (GraphRAG).

    from raglab import answer
    out = answer.generate(question, chunks, model="haiku")          # the model answers from the chunks, citing IDs
    answer.citations(out["text"], chunks)                           # each claim -> the exact sentence it came from
    answer.agent(question, retriever, model="haiku")                # the model decides what to search, and when to stop
    g = answer.Graph(chunks); g.ask("Which policies can lead to a refund?")
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict

from llmlab import grounding, providers

from . import text as T
from .chunk import Chunk
from .retrieve import Retriever, close_read

PHONE = "1800 555 0123"
SYSTEM = ("You are ExampleBank's HelpDesk assistant. Answer the customer's question using only the sources "
          "provided. After every claim, cite the source ID in square brackets, for example [pol-12-v7-s3]. If the "
          f"sources don't say, say you don't know and suggest calling {PHONE}. Be brief and kind.")


def docs_for(chunks: list[Chunk]) -> list[tuple[str, str]]:
    return [(c.id, c.text) for c in chunks]


def _bank(text: str) -> str:
    """The offline demo was written for PowerCo (the LLM track): give it ExampleBank's phone number."""
    return text.replace("0800 123 456", PHONE).replace("PowerCo's help articles", "ExampleBank's documents")


def labelled(text: str, chunks: list[Chunk]) -> str:
    """[pol-12-v7-s3] -> [POL-12 v7 §3], for people to read."""
    names = {c.id: c.label for c in chunks}
    return re.sub(r"\[([a-z0-9-]+)\]", lambda m: f"[{names.get(m.group(1), m.group(1))}]", text)


DONT_KNOW = f"I don't know: the documents I was given don't cover that. Please call {PHONE} and a colleague will help."


def read_offline(question: str, chunks: list[Chunk], query: str | None = None, sentences: int = 1) -> str:
    """The offline reader (not a model): pick the sentence in the chunks that best answers the question, by the
    same close read the offline reranker uses, and cite its chunk. Says it doesn't know when nothing fits."""
    from .chunk import sentences as split
    asks = [question] + ([query] if query and query != question else [])
    scored = []
    for c in chunks:
        for snt in split(c.text):
            probe = Chunk(c.id, c.doc, c.label, c.section, snt, c.meta)
            st = set(T.tokens(snt))
            qt = set(T.tokens(asks[-1]))                  # the rewritten query, if there is one
            exact = len(qt & st) / (len(qt) or 1)
            scored.append((max(close_read(a, probe) for a in asks) + 0.2 * exact, snt, c.id))
    scored.sort(key=lambda x: -x[0])
    if not scored or scored[0][0] < 0.3:
        return DONT_KNOW
    picked, used = [], set()
    for sc, snt, cid in scored:
        if len(picked) == sentences or sc < 0.8 * scored[0][0]:
            break
        if snt not in used:
            used.add(snt)
            picked.append(f"{snt.rstrip('.')}. [{cid}]" if " | " not in snt else f"{snt.replace(' | ', ': ')}. [{cid}]")
    return " ".join(picked)


def generate(question: str, chunks: list[Chunk], model: str = "haiku", history: list[str] | None = None,
             system: str = SYSTEM, session: dict | None = None, query: str | None = None) -> dict:
    """The model answers from the chunks it is given (and only those), citing their IDs. Offline, the offline
    reader answers instead (labelled in the notes)."""
    convo = ""
    if history:
        convo = "Conversation so far:\n" + "\n".join(f"{'Customer' if i % 2 == 0 else 'Assistant'}: {t}"
                                                    for i, t in enumerate(history)) + "\n\nCustomer: "
    r = providers.run(model, providers.Request(system=system, user=convo + question, documents=docs_for(chunks),
                                               max_tokens=600), session)
    text = _bank(r.text)
    if r.provider == "offline":
        from llmlab import models as M
        text = read_offline(question, chunks, query, sentences=1 if M.get(model).tier <= 1 else 2)
        r.notes = list(r.notes) + ["offline reader: picked the best-matching sentence, not a model"]
    checks = grounding.check_answer(text, docs_for(chunks))
    return {"text": text, "readable": labelled(text, chunks), "checks": checks,
            "guarded": labelled(_bank(grounding.guard(text, docs_for(chunks))), chunks), "result": r}


# ----------------------------------------------------------------------------- concept 17
def citations(answer_text: str, chunks: list[Chunk]) -> list[dict]:
    """For each claim: the chunk it cites, the sentence in that chunk that supports it best, and whether the
    check passes (the numbers match and most words are there)."""
    by_id = {c.id: c for c in chunks}
    rows = []
    for cl in grounding.claims(answer_text):
        for cid in cl["cites"] or ["-"]:
            c = by_id.get(cid)
            if not c:
                rows.append({"claim": cl["claim"], "source": cid, "quote": "(not among the chunks given)",
                             "supported": False})
                continue
            sents = [s for s in re.split(r"(?<=[.?!])\s+|\n", c.text) if s.strip()]
            cw = set(T.tokens(cl["claim"]))
            best = max(sents, key=lambda s: len(cw & set(T.tokens(s))))
            rows.append({"claim": cl["claim"], "source": c.label, "quote": best,
                         "supported": grounding.is_supported(cl["claim"], c.text)})
    return rows


# ----------------------------------------------------------------------------- concept 18
DECIDE_SCHEMA = {"type": "object", "properties": {
    "action": {"type": "string", "enum": ["search", "answer"]},
    "query": {"type": "string"}, "reason": {"type": "string"}},
    "required": ["action", "query", "reason"], "additionalProperties": False}
DECIDE_SYSTEM = ("You help ExampleBank's HelpDesk assistant find information. Given the customer's question and "
                 "the notes found so far, decide the next step: 'search' with a query (one thing at a time; a "
                 "different query if the last one found nothing useful), or 'answer' when the notes cover every "
                 "part of the question. Reply as JSON.")
GOOD = 0.45          # the offline agent's 'this answers it' threshold on the close read


def _parts(question: str) -> list[str]:
    """Split a question with two asks ('is X ... or Y?', 'how much ... and how long ...')."""
    q = question.strip().rstrip("?")
    m = re.split(r",? (?:and|or) (?=(?:how|what|when|is|can|do|will|where)\b)|:\s*(?=is|can|do)", q, flags=re.I)
    parts = [p.strip() for p in m if p and len(p.split()) >= 3]
    return parts if len(parts) > 1 else [question]


def agent(question: str, retriever: Retriever, model: str | None = None, k: int = 3, max_steps: int = 4,
          where: dict | None = None, session: dict | None = None) -> dict:
    """Agentic RAG: a loop of decide -> search -> read, until the notes answer the question or steps run out.
    With model=None (or no key), an offline policy decides: one search per part of the question, and a second,
    reworded search when the first finds nothing that answers it."""
    from .rewrite import hyde_offline
    notes: dict[str, Chunk] = {}
    steps = []
    use_model = model
    todo = _parts(question)
    for step in range(max_steps):
        if use_model:
            found = "\n".join(f"- [{c.id}] {c.text[:200]}" for c in notes.values()) or "(nothing yet)"
            r = providers.run(use_model, providers.Request(system=DECIDE_SYSTEM, schema=DECIDE_SCHEMA, max_tokens=300,
                                                           user=f"Question: {question}\n\nNotes:\n{found}"), session)
            if r.provider == "offline" or not r.data:
                use_model = None
                steps.append({"step": step + 1, "decided by": "offline policy (no model answered)",
                              "action": "-", "query": "", "found": "", "why": "switching to the offline policy"})
            else:
                d = r.data
                if d.get("action") == "answer":
                    steps.append({"step": step + 1, "decided by": r.provider, "action": "answer", "query": "",
                                  "found": "", "why": d.get("reason", "")})
                    break
                hits = retriever.search(d.get("query") or question, k=k, where=where)
                for h in hits:
                    notes.setdefault(h.chunk.id, h.chunk)
                steps.append({"step": step + 1, "decided by": r.provider, "action": "search", "query": d.get("query"),
                              "found": ", ".join(h.chunk.label for h in hits), "why": d.get("reason", "")})
                continue
        if not todo:
            steps.append({"step": step + 1, "decided by": "offline policy", "action": "answer", "query": "",
                          "found": "", "why": "every part of the question has a chunk that answers it"})
            break
        part = todo[0]
        tried = sum(1 for s in steps if s.get("part") == part)
        query = part if tried == 0 else f"{part} {hyde_offline(part)}"
        hits = retriever.search(query, k=k, where=where, rerank="offline", rerank_query=part)
        best = max((close_read(part, h.chunk) for h in hits), default=0)
        for h in hits:
            notes.setdefault(h.chunk.id, h.chunk)
        ok = best >= GOOD or tried >= 1
        steps.append({"step": step + 1, "decided by": "offline policy", "action": "search", "query": query,
                      "part": part, "found": ", ".join(h.chunk.label for h in hits),
                      "why": (f"best close-read score {best:.2f}: " +
                              ("good enough" if best >= GOOD else "weak; moving on after a second try" if tried
                               else "weak, so search again with other words"))})
        if ok:
            todo.pop(0)
    return {"steps": steps, "chunks": list(notes.values())}


# ----------------------------------------------------------------------------- concept 19
ENTITIES = {
    "Refund": r"refund|revers|money back|temporary credit|get it back",
    "Duplicate payment": r"duplicate|taken twice|paid twice|paid the same bill twice",
    "Chargeback": r"chargeback|dispute",
    "Card": r"\bcards?\b",
    "Bill payment": r"bill payment|biller|bills",
    "PowerCo": r"powerco",
    "SMS alert": r"\bsms\b|alert",
    "Merchant": r"merchant",
    "Direct debit": r"direct debit|standing order",
    "Scam": r"scam|fraud",
    "Complaint": r"complain|ombudsman",
    "Fee": r"\bfees?\b|₹\d|\bfree\b",
    "International transfer": r"international|swift|abroad",
}


def entities_in(text: str) -> list[str]:
    low = text.lower()
    return [e for e, rx in ENTITIES.items() if re.search(rx, low)]


EXTRACT_SCHEMA = {"type": "object", "properties": {"entities": {"type": "array", "items": {"type": "string"}}},
                  "required": ["entities"], "additionalProperties": False}


def extract_llm(c: Chunk, model: str, session: dict | None = None) -> list[str]:
    """Entities by a model (structured output, LLM 20), from the same list, so graphs are comparable."""
    r = providers.run(model, providers.Request(
        system="List which of these topics the passage mentions: " + ", ".join(ENTITIES) + ". Reply as JSON.",
        user=c.text, schema=EXTRACT_SCHEMA, max_tokens=200), session)
    if r.provider == "offline" or not r.data:
        return entities_in(c.text)
    return [e for e in r.data.get("entities", []) if e in ENTITIES]


class Graph:
    """A map of entities and the chunks that mention them. Two entities are linked when a chunk mentions both."""

    def __init__(self, chunks: list[Chunk], extract=entities_in):
        self.chunks = chunks
        self.mentions: dict[str, list[Chunk]] = defaultdict(list)
        self.links: Counter = Counter()
        for c in chunks:
            es = extract(c.text) if extract is entities_in else extract(c)
            for e in es:
                self.mentions[e].append(c)
            for a in es:
                for b in es:
                    if a < b:
                        self.links[(a, b)] += 1

    def neighbours(self, entity: str, top: int = 6) -> list[tuple[str, int]]:
        out = [(b if a == entity else a, n) for (a, b), n in self.links.items() if entity in (a, b)]
        return sorted(out, key=lambda x: -x[1])[:top]

    def ask(self, question: str, where: dict | None = None) -> dict:
        """Entities in the question -> every (allowed) chunk that mentions them -> grouped by document."""
        from .store import matches
        es = entities_in(question)
        docs: dict[str, list[str]] = defaultdict(list)
        for e in es:
            for c in self.mentions.get(e, []):
                if not matches(c, where):
                    continue
                if c.label not in docs[c.meta.get("id", c.doc)]:
                    docs[c.meta.get("id", c.doc)].append(c.label)
        return {"entities": es, "documents": dict(docs),
                "chunks": [c for e in es for c in self.mentions.get(e, []) if matches(c, where)]}

    def edges(self, min_count: int = 1) -> list[dict]:
        return [{"from": a, "to": b, "chunks mentioning both": n} for (a, b), n in self.links.most_common()
                if n >= min_count]

    def mermaid(self, entity: str | None = None, top: int = 12) -> str:
        """The graph as a Mermaid diagram (GitHub and Colab markdown can draw it)."""
        pairs = self.links.most_common()
        if entity:
            pairs = [(p, n) for p, n in pairs if entity in p]
        lines = ["graph LR"]
        ids = {e: f"E{i}" for i, e in enumerate(ENTITIES)}
        for (a, b), n in pairs[:top]:
            lines.append(f'  {ids[a]}["{a}"] ---|{n}| {ids[b]}["{b}"]')
        return "\n".join(lines)
