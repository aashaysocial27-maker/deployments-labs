"""Render ExampleBank's documents as the files HelpDesk actually gets: PDFs as a text extractor sees them, web
pages with their navigation and cookie banner, and markdown from the staff wiki.

    python -m raglab.sources          # rewrites raglab/data/sources/ (CI checks it matches)

The mess is deterministic and typical: a header and footer on every PDF page, two columns read across, words
hyphenated at line ends, tables flattened into spaced-out text, and HTML wrapped in menus and banners.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

from .corpus_data import DOCS, DUPLICATE_OF, doc_key

DIR = Path(__file__).resolve().parent / "data" / "sources"
COL = 38           # characters per PDF column line
PAGE = 16          # text lines per PDF page


def _wrap(text: str, width: int) -> list[str]:
    """Wrap like a PDF typesetter: long words are hyphenated at the line end."""
    lines, cur = [], ""
    for w in text.split():
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= width:
            cur += " " + w
        else:
            room = width - len(cur) - 2
            if len(w) >= 9 and "-" not in w and room >= 4 and w.isalpha():
                lines.append(f"{cur} {w[:room]}-")
                cur = w[room:]
            else:
                lines.append(cur)
                cur = w
    if cur:
        lines.append(cur)
    return lines


def _table_lines(rows: list[list[str]], width: int) -> list[str]:
    """A table as a text extractor sees it: cells padded with spaces, no borders."""
    w0 = max(len(r[0]) for r in rows) + 4
    return [r[0].ljust(w0) + r[1] for r in rows]


def _flow(d: dict) -> tuple[list[str], list[str]]:
    """The text lines of a PDF (one column wide), and the full-width table lines that follow them."""
    flow, tables = [], []
    for head, body in d["sections"]:
        if isinstance(body, list):
            tables += ["", head] + _table_lines(body, COL * 2)
        else:
            flow += [head] + _wrap(body, COL) + [""]
    return flow, tables


def render_pdf(d: dict) -> str:
    header = f"ExampleBank · {d['id']} {d['version']} · {d['title']}"
    flow, tables = _flow(d)
    pages, n = [], 1
    title = [d["title"].upper(), f"Effective {d['effective']} · Version {d['version'][1:]}", ""]
    if d.get("columns", 1) == 2:
        per = PAGE * 2
        body = []
        for start in range(0, len(flow), per):
            chunk = flow[start:start + per]
            left, right = chunk[:PAGE], chunk[PAGE:]
            rows = [(left[i] if i < len(left) else "").ljust(COL + 4) + (right[i] if i < len(right) else "")
                    for i in range(max(len(left), len(right)))]
            body.append([r.rstrip() for r in rows])
    else:
        body = [flow[i:i + PAGE] for i in range(0, len(flow), PAGE)]
    body[-1] = body[-1] + tables
    for i, lines in enumerate(body):
        top = [header, ""] + (title if i == 0 else [])
        pages.append("\n".join(top + lines + ["", f"Page {n} · Confidential"]))
        n += 1
    return "\n\f\n".join(pages) + "\n"


def render_html(d: dict, url: str) -> str:
    out = ["<!doctype html><html><head><title>" + html.escape(d["title"]) + " | ExampleBank</title></head><body>",
           "<nav>Home | Accounts | Cards | Loans | Help &amp; support | Log in</nav>",
           "<div class=\"cookie-banner\">We use cookies to improve your experience. Accept all | Manage cookies</div>",
           f"<main><h1>{html.escape(d['title'])}</h1>"]
    for head, body in d["sections"]:
        out.append(f"<h2>{html.escape(head)}</h2>")
        if isinstance(body, list):
            rows = "".join("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in r) + "</tr>" for r in body)
            out.append(f"<table>{rows}</table>")
        else:
            out.append(f"<p>{html.escape(body)}</p>")
    out += ["<aside>Was this helpful? Yes | No</aside></main>",
            f"<footer>© 2026 ExampleBank Ltd · Privacy · Terms · Accessibility · {html.escape(url)}</footer>",
            "</body></html>"]
    return "\n".join(out) + "\n"


def render_md(d: dict) -> str:
    from .corpus_data import clean_text
    return f"<!-- wiki page · last edited {d['effective']} -->\n" + clean_text(d) + "\n"


def files() -> dict[str, str]:
    """file name -> content, and the manifest an ingestion job would keep."""
    out, manifest = {}, []
    for d in DOCS:
        key = doc_key(d)
        url = f"https://examplebank.example/help/{d['id'].lower()}"
        name = f"{key}.{ {'pdf': 'pdf.txt', 'html': 'html', 'md': 'md'}[d['format']] }"
        out[name] = {"pdf": lambda: render_pdf(d), "html": lambda: render_html(d, url), "md": lambda: render_md(d)}[
            d["format"]]()
        manifest.append(dict(file=name, id=d["id"], version=d["version"], title=d["title"], status=d["status"],
                             audience=d["audience"], product=d["product"], effective=d["effective"],
                             format=d["format"], source=url if d["format"] == "html" else
                             ("policy library" if d["format"] == "pdf" else "staff wiki")))
    for copy, orig in DUPLICATE_OF.items():
        d = next(x for x in DOCS if x["id"] == orig)
        url = f"https://examplebank.example/support/faq/{orig.lower()}-reporting"
        name = f"{copy.lower()}-{d['version']}.html"
        out[name] = render_html(d, url)
        manifest.append(dict(file=name, id=d["id"], version=d["version"], title=d["title"], status=d["status"],
                             audience=d["audience"], product=d["product"], effective=d["effective"],
                             format="html", source=url))
    out["manifest.json"] = json.dumps(manifest, indent=1, ensure_ascii=False) + "\n"
    return out


def write_all(folder: Path = DIR) -> list[str]:
    folder.mkdir(parents=True, exist_ok=True)
    fs = files()
    for name, text in fs.items():
        (folder / name).write_text(text, encoding="utf-8")
    return sorted(fs)


def up_to_date(folder: Path = DIR) -> bool:
    return all((folder / n).exists() and (folder / n).read_text(encoding="utf-8") == t for n, t in files().items())


if __name__ == "__main__":
    print("\n".join(write_all()))
