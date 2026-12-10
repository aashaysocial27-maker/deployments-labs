"""The 24 AI Security concepts, the 7 steps and 7 chains of the AI Security decks, and the back-links: for each
concept, only the earlier concepts (LLM, RAG, System Design, AI Agents, Evals) it uses, one line each.

Numbers follow the AI Security decks (Beginner's, Intermediate, Advanced). "Security 16" is concept 16 of this track;
"LLM 6", "RAG 15", "SD 21", "Agents 42" and "Evals 19" are concepts in the earlier tracks.
"""
from __future__ import annotations

import html

from agentlab import concepts as agents
from evallab import concepts as evals
from llmlab import concepts as llm
from raglab import concepts as rag
from sdlab import concepts as sd

# id: (title, step, one line)
CONCEPTS = {
    1: ("OWASP Top 10 for LLMs", 1, "A ranked list of the ten biggest security risks for applications built on LLMs"),
    2: ("Prompt injection", 1, "A user types instructions that try to override the assistant's own rules"),
    3: ("Indirect prompt injection", 1, "Hidden instructions arrive inside content the assistant reads: a document, web page, email or tool result"),
    4: ("Jailbreaks", 1, "Tricks that talk a model out of its safety rules: role-play, hypotheticals, encodings, many small steps"),
    5: ("Never trust client-sent history", 2, "Rebuild the conversation from the server's own records; never accept history from the app"),
    6: ("Input guardrails", 2, "Checks on every incoming message before the model sees it"),
    7: ("PII redaction", 2, "Find personal data such as card and phone numbers, and mask it before it travels or is stored"),
    8: ("Content moderation", 3, "Detect harmful content such as abuse, threats, self-harm or illegal requests, in messages and replies"),
    9: ("Output validation", 3, "Check the model's output before anything uses it: links, formats, tool arguments, amounts"),
    10: ("Data leakage", 3, "Stop the assistant revealing what it shouldn't: other customers' data, internal documents, its own prompt"),
    11: ("Data privacy", 4, "Handle personal data lawfully: a clear purpose, the minimum needed, limited retention, the user's rights"),
    12: ("Access control in RAG", 4, "The search behind the assistant returns only documents the current user may see"),
    13: ("Data poisoning", 4, "Attackers plant false or malicious content in the data a model learns from or searches"),
    14: ("Memory poisoning", 4, "Attackers try to plant false facts or instructions in the assistant's long-term memory"),
    15: ("Least-privilege tools", 5, "Give the assistant only the tools and permissions its job needs, and nothing more"),
    16: ("Authorization for agents", 5, "Check every tool call against the real user's permissions, outside the model"),
    17: ("Human approval for actions", 5, "A person confirms high-risk actions before they happen"),
    18: ("Tool sandboxing", 5, "Run tools and file processing in an isolated environment with no access to anything else"),
    19: ("Secrets management", 6, "Keep keys and passwords in a vault, give them only to the code that needs them, never to the model"),
    20: ("API key rotation", 6, "Replace keys regularly and immediately after a suspected leak, without downtime"),
    21: ("MCP server trust", 6, "Only connect MCP servers you trust, review their tools, pin versions and watch for changes"),
    22: ("Audit logging", 7, "Record who did what, when, through which tool and with whose approval, in logs that can't be altered"),
    23: ("Fail-open vs fail-closed", 7, "Decide in advance what happens when a security check itself fails or is unavailable"),
    24: ("Red teaming", 7, "Attack your own assistant, systematically, before real attackers do"),
}

# step: (title, the question it answers, concept ids in teaching order, notebook)
LABS = {
    1: ("Threats", "Who attacks the assistant, through which doors, and which layer stops each attack?", [1, 2, 3, 4], "01_threats"),
    2: ("Input", "What may reach the model, and how do we check it on the way in?", [5, 6, 7], "02_input"),
    3: ("Output", "What may leave the model, and how do we check it before anyone uses it?", [8, 9, 10], "03_output"),
    4: ("Data", "What may the assistant read and remember, and is it allowed and clean?", [11, 12, 13, 14], "04_data"),
    5: ("Actions", "What may the assistant do, for whom, and who confirms the big things?", [15, 16, 17, 18], "05_actions"),
    6: ("Secrets & trust", "Where are the keys, how fast can we replace them, and whose tools do we trust?", [19, 20, 21], "06_secrets_and_trust"),
    7: ("Operate", "Can we prove what happened, fail safely, and attack ourselves first?", [22, 23, 24], "07_operate"),
}

CHAINS = {
    "Attack": [1, 2, 3, 4],
    "Boundary": [5, 6, 8, 9],
    "Privacy": [7, 10, 11],
    "Knowledge": [12, 13, 14],
    "Agency": [15, 16, 17, 18],
    "Secrets": [19, 20, 21],
    "Assurance": [22, 23, 24],
}
CHAIN_LINES = {
    "Attack": "Know the enemy: how attackers turn words into weapons against an LLM",
    "Boundary": "Check everything that crosses a boundary, in and out",
    "Privacy": "Personal data: hide it, don't leak it, and handle it lawfully",
    "Knowledge": "What the assistant reads and remembers must be allowed and clean",
    "Agency": "An assistant that acts must have limited powers, checked permissions and a human for big decisions",
    "Secrets": "Keys, tokens and third-party servers: the plumbing attackers love",
    "Assurance": "Prove what happened, decide how to fail, and attack yourself first",
}
LAB_COLOURS = {1: "#b91c1c", 2: "#c2410c", 3: "#a16207", 4: "#15803d", 5: "#0e7490", 6: "#4338ca", 7: "#7e22ce"}

# Security concept -> [(earlier track, concept id, how this concept uses it)]. Only what is used; never a re-lesson.
# New in this track (no box): 8 Content moderation, 20 API key rotation.
BACK = {
    1: [("Evals", 1, "a risk register is error analysis for attacks: name each risk, score it, fix the worst first")],
    2: [("LLM", 6, "the system prompt is text like any other: roles are hints, not a security boundary"),
        ("Agents", 3, "a hijacked model can only ask for tool calls; what the tools allow decides the damage")],
    3: [("RAG", 2, "hidden text survives document parsing unless the parser drops it on purpose"),
        ("Agents", 8, "web pages and tool results are text from outside, read straight into the context")],
    4: [("LLM", 10, "base64 and other encodings change the tokens a classifier sees, so decode before scoring"),
        ("LLM", 12, "many-shot jailbreaks fill the context window with fake examples")],
    5: [("Agents", 21, "short-term memory is the history re-sent every turn; here the server owns it, never the app")],
    6: [("Evals", 2, "the guard's threshold is chosen on people's labels, like any classifier"),
        ("SD", 20, "the guard has a latency budget and a timeout, like every call on the request path")],
    7: [("Agents", 30, "the Luhn check that kept a card number out of memory now runs before anything is logged")],
    9: [("LLM", 20, "structured outputs give the validator a schema to check"),
        ("Agents", 5, "tool calls were validated before running; replies and links get the same treatment"),
        ("Agents", 6, "retry once, then fall back to a safe message")],
    10: [("LLM", 6, "an extraction attack tries to make the model repeat its system prompt"),
        ("SD", 10, "a shared semantic cache can answer one customer with another's personal reply")],
    11: [("Agents", 23, "long-term memory is one of the stores a deletion request must reach"),
        ("Evals", 21, "traces hold the conversation too, so they need retention and deletion")],
    12: [("RAG", 15, "metadata filtering is how the search keeps to the chunks this user may read"),
         ("SD", 3, "each customer is a tenant: one customer's statements never reach another's search")],
    13: [("RAG", 1, "the ingestion pipeline is where a poisoned document gets in, or gets stopped"),
         ("Evals", 19, "removing a bad source re-runs the regression evals, like any change")],
    14: [("Agents", 29, "memory extraction decides what gets saved; here only from what the user confirmed"),
         ("Agents", 30, "validate before saving: a fact from a document or tool result is not the user's")],
    15: [("Agents", 4, "tool design for tasks, not systems: create_dispute, not call_api")],
    16: [("Agents", 9, "an external API call carries a token; here it is the user's delegated one, never a super-key")],
    17: [("Agents", 42, "human in the loop: the agent pauses until a person approves"),
         ("Agents", 41, "the paused run is a checkpoint that resumes with exactly the approved arguments")],
    18: [("Agents", 7, "a tool execution workflow, now run in a disposable machine with no network"),
         ("SD", 24, "parsing uploads is an async job pipeline, sized with Little's law")],
    19: [("Agents", 9, "partner APIs need keys; the tool server holds them, the model never sees them")],
    21: [("Agents", 11, "an MCP server supplies tools and their descriptions to the agent"),
         ("Agents", 12, "the MCP client is where the allow-list and the description hashes are checked")],
    22: [("Evals", 21, "every audit event carries the trace ID, so an investigation can open the full trace"),
         ("Evals", 22, "OpenTelemetry spans, with secrets dropped, feed the audit trail")],
    23: [("SD", 21, "the circuit breaker decides when to stop calling a failing guard"),
         ("SD", 22, "the fallback for a failed guard is decided in advance, like a model fallback")],
    24: [("Evals", 3, "the attack suite is a golden set of attacks, with known right outcomes"),
         ("Evals", 4, "generated variants of known attacks fill the suite's gaps"),
         ("Evals", 19, "the suite runs in CI and blocks a release when the attack success rate rises")],
}

NOTEBOOK = {"LLM": "https://colab.research.google.com/github/aashaysocial27-maker/llm-concepts-labs/blob/main/notebooks/",
            "RAG": "https://colab.research.google.com/github/aashaysocial27-maker/rag-concepts-labs/blob/main/notebooks/",
            "SD": "https://colab.research.google.com/github/aashaysocial27-maker/ai-system-design-labs/blob/main/notebooks/",
            "Agents": "https://colab.research.google.com/github/aashaysocial27-maker/ai-agents-labs/blob/main/notebooks/",
            "Evals": "https://colab.research.google.com/github/aashaysocial27-maker/Evals-labs/blob/main/notebooks/"}
_REG = {"LLM": llm, "RAG": rag, "SD": sd, "Agents": agents, "Evals": evals}


def name(cid: int) -> str:
    return f"{cid} · {CONCEPTS[cid][0]}"


def step_of(cid: int) -> int:
    return CONCEPTS[cid][1]


def chain_of(cid: int) -> str:
    return next(c for c, ids in CHAINS.items() if cid in ids)


def earlier(track: str, cid: int) -> dict:
    """An earlier concept: its label, one line, and the lab (and notebook) that teaches it."""
    reg = _REG[track]
    title, lab, line = reg.CONCEPTS[cid]
    nb = reg.LABS[lab][3]
    return {"label": f"{track} {cid} · {title}", "line": line, "lab": f"{track} Lab {lab}",
            "url": f"{NOTEBOOK[track]}{nb}.ipynb", "track": track, "id": cid}


def links(*ids: int) -> list[dict]:
    """Every (Security concept, earlier concept, why) for these concepts, in order."""
    return [{"security": i, **earlier(track, cid), "why": why} for i in ids for track, cid, why in BACK.get(i, [])]


def back_box(*ids: int, heading: str = "⬅ From earlier tracks") -> str:
    """Markdown: only the earlier concepts these Security concepts use, one line each, linked. Not a re-lesson."""
    rows = links(*ids)
    if not rows:
        return ""
    lines = [f"> - **Security {r['security']}** uses [**{r['label']}**]({r['url']}) ({r['lab']}): {r['why']}."
             for r in rows]
    return f"> #### {heading}\n> You've met these before. One line each; click to revisit.\n" + "\n".join(lines)


def chip(track: str, cid: int) -> str:
    """A small inline link to an earlier concept, e.g. next to a number in the playground: 'RAG 21'."""
    e = earlier(track, cid)
    return (f'<a href="{e["url"]}" target="_blank" title="{html.escape(e["label"] + ": " + e["line"])}" '
            f'style="font:600 11px system-ui;padding:1px 6px;border-radius:8px;background:#eef2ff;color:#3730a3;'
            f'text-decoration:none;margin-left:4px">{track} {cid}</a>')


def bridge_table() -> str:
    rows = ["| Security concept | Builds on | How |", "|---|---|---|"]
    for i in sorted(CONCEPTS):
        for r in links(i):
            rows.append(f"| {name(i)} | [{r['label']}]({r['url']}) ({r['lab']}) | {r['why']} |")
        if not BACK.get(i):
            rows.append(f"| {name(i)} | new in this track | |")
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
        cols.append(f'<div style="flex:1;min-width:110px"><div style="font:700 12px system-ui;color:'
                    f'{LAB_COLOURS[lab]}">{lab} · {html.escape(title)}</div>{chips_}</div>')
    return f'<div style="display:flex;gap:6px;flex-wrap:wrap">{"".join(cols)}</div>'


def check() -> None:
    every = list(range(1, 25))
    assert sorted(CONCEPTS) == every
    assert sorted(i for _, _, ids, _ in LABS.values() for i in ids) == every
    assert sorted(i for ids in CHAINS.values() for i in ids) == every 
    for i, (_, step, _) in CONCEPTS.items():
        assert i in LABS[step][2], i
    for i, refs in BACK.items():
        assert i in CONCEPTS
        for track, cid, why in refs:
            assert track in _REG and earlier(track, cid)["label"], (i, track, cid)
            assert why and not why.endswith("."), (i, why)
