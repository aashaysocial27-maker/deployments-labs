"""Concept 2 · Document parsing: turn messy files into clean text, keeping the structure.

    from raglab import ingest, parse
    docs = parse.parse_all(ingest.collect(), parser="careful")     # or "naive"
    parse.quality(docs)                                            # how much of the true text survived

Two parsers, so you can see what parsing is worth:
- naive: take every character the file gives you (what a quick PDF-to-text or tag-stripper does);
- careful: drop page headers and footers, read two columns in order, re-join hyphenated words, keep headings
  as markdown, turn tables into rows, keep only the main part of a web page.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

from .corpus_data import DOCS, clean_text, doc_key
from .ingest import Source

PARSERS = ["naive", "careful"]


@dataclass
class Doc:
    key: str               # pol-12-v7
    label: str             # POL-12 v7
    title: str
    text: str              # markdown: "# title", "## heading", paragraphs, tables as "a | b" rows
    meta: dict = field(default_factory=dict)


# ----------------------------------------------------------------------------- PDF
JUNK = re.compile(r"^(ExampleBank · .+|Page \d+ · Confidential|Effective \d{4}-\d\d-\d\d · Version \d+)$")
HEADING = re.compile(r"^§\d+ \S")


def _right_start(ln: str) -> int | None:
    """Where text after a wide gap (or wide indent) starts on this line."""
    m = re.search(r"(^|\S) {3,}(\S)", ln)
    return m.start(2) if m else None


def _short_cells(ln: str) -> bool:
    """A table row as extracted: a label, a wide gap, then a short value ('Free', '₹250', '3.5%')."""
    st = _right_start(ln)
    return st is not None and not ln.startswith(" ") and len(ln[st:].strip()) <= 12 and not HEADING.match(ln[st:])


def _careful_page(lines: list[str]) -> list[str]:
    """Read a page the way a person does: left column, then right column, then any full-width table."""
    in_table, intable = False, []
    for i, ln in enumerate(lines):
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if HEADING.match(ln) and _right_start(ln) is None and _short_cells(nxt):
            in_table = True
        elif in_table and not _short_cells(ln):
            in_table = False
        intable.append(in_table)
    starts = [s for ln, t in zip(lines, intable) if not t for s in [_right_start(ln)] if s is not None]
    col = max(set(starts), key=starts.count) if len(starts) >= 3 else None
    left, right, table = [], [], []
    for ln, t in zip(lines, intable):
        st = _right_start(ln)
        if t:
            table.append(ln.strip() if HEADING.match(ln) else " | ".join(c.strip() for c in re.split(r" {3,}", ln.strip())))
        elif col is not None and st is not None:
            left.append(ln[:st].strip())
            right.append(ln[st:].strip())
        else:
            left.append(ln.strip())
    return left + [""] + right + [""] + table


def _careful_pdf(raw: str, title: str) -> str:
    out = [f"# {title}"]
    for page in raw.split("\f"):
        lines = [ln.rstrip() for ln in page.strip("\n").split("\n")]
        lines = [ln for ln in lines if not JUNK.match(ln.strip()) and ln.strip() != title.upper()]
        out += _careful_page(lines)
    # paragraphs: join lines, re-join hyphenated words, headings on their own line
    text, para = [], []
    def flush():
        if para:
            text.append(re.sub(r"(\w)- (\w)", r"\1\2", " ".join(para)))
            para.clear()
    for ln in out:
        if ln.startswith("# ") or HEADING.match(ln):
            flush()
            text.append(("## " + ln) if HEADING.match(ln) else ln)
        elif " | " in ln:
            flush()
            text.append(ln)
        elif not ln.strip():
            flush()
        else:
            para.append(ln.strip())
    flush()
    return _tidy("\n".join(text))


def _naive_pdf(raw: str) -> str:
    return raw.replace("\f", "\n")


# ----------------------------------------------------------------------------- HTML
class _Main(HTMLParser):
    def __init__(self):
        super().__init__()
        self.out, self.stack, self.row, self.cell = [], [], None, None
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("nav", "footer", "aside", "script", "style", "title") or dict(attrs).get("class") == "cookie-banner":
            self.skip += 1
            self.stack.append(("skip", tag))
            return
        self.stack.append(("keep", tag))
        if tag == "tr":
            self.row = []
        elif tag == "td":
            self.cell = ""

    def handle_endtag(self, tag):
        while self.stack:
            kind, t = self.stack.pop()
            if kind == "skip":
                self.skip -= 1
            if t == tag:
                break
        if tag == "td" and self.row is not None:
            self.row.append((self.cell or "").strip())
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.out.append(" | ".join(self.row))
            self.row = None

    def handle_data(self, data):
        if self.skip or not data.strip():
            return
        tag = self.stack[-1][1] if self.stack else ""
        if self.cell is not None:
            self.cell += data
        elif tag == "h1":
            self.out.append("# " + data.strip())
        elif tag == "h2":
            self.out.append("## " + data.strip())
        elif tag == "p":
            self.out.append(data.strip())


def _careful_html(raw: str) -> str:
    p = _Main()
    p.feed(raw)
    return _tidy("\n".join(p.out))


def _naive_html(raw: str) -> str:
    import html
    return html.unescape(re.sub(r"<[^>]+>", " ", raw))


def _careful_md(raw: str) -> str:
    return _tidy(re.sub(r"<!--.*?-->", "", raw, flags=re.S))


def _tidy(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


# ----------------------------------------------------------------------------- both
def parse(s: Source, parser: str = "careful") -> Doc:
    if parser == "naive":
        text = _naive_pdf(s.raw) if s.format == "pdf" else _naive_html(s.raw) if s.format == "html" else s.raw
    elif parser == "careful":
        text = (_careful_pdf(s.raw, s.title) if s.format == "pdf" else _careful_html(s.raw) if s.format == "html"
                else _careful_md(s.raw))
    else:
        raise ValueError(f"parser must be one of {PARSERS}")
    meta = {"id": s.id, "version": s.version, "status": s.status, "audience": s.audience, "product": s.product,
            "effective": s.effective, "title": s.title, "file": s.file, "duplicate_of": s.duplicate_of}
    return Doc(s.key, s.label, s.title, text, meta)


def parse_all(library: list[Source], parser: str = "careful", drop_duplicates: bool = True) -> list[Doc]:
    return [parse(s, parser) for s in library if not (drop_duplicates and s.duplicate_of)]


# ----------------------------------------------------------------------------- how good is it?
def truth_lines(key: str) -> list[str]:
    """The sentences and table rows the author wrote: a perfect parse keeps every one intact."""
    d = next(x for x in DOCS if doc_key(x) == key)
    out = []
    for line in clean_text(d).split("\n"):
        if line.startswith("#") or not line.strip():
            continue
        out += [line] if " | " in line else [s for s in re.split(r"(?<=[.?!])\s+", line) if s]
    return out


def _norm(t: str) -> str:
    return " ".join(t.lower().split())


JUNK_WORDS = re.compile(r"Confidential|cookies|Accept all|Log in|Privacy · Terms|Was this helpful|^Page \d", re.M)


def quality(doc: Doc) -> dict:
    """Share of the author's sentences and table rows found intact, and how many junk lines got through."""
    truth = truth_lines(doc.key)
    body = _norm(doc.text)
    kept = [t for t in truth if _norm(t) in body]
    return {"doc": doc.label, "intact": len(kept) / len(truth), "kept": len(kept), "of": len(truth),
            "junk lines": len(JUNK_WORDS.findall(doc.text)),
            "broken": [t for t in truth if _norm(t) not in body]}


def quality_table(docs: list[Doc]) -> list[dict]:
    return [{k: v for k, v in quality(d).items() if k != "broken"} for d in docs]
