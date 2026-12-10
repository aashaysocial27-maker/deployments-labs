"""The 43 AI Agents concepts, the 9 steps (one lab each), the 8 chains, and the links back to the earlier tracks.

Numbers follow the AI Agents decks (Beginners, Intermediate, Advanced). "Agents 25" is concept 25 of this track;
"LLM 17", "RAG 17" and "SD 9" are concepts of the LLM Concepts, RAG Concepts and AI System Design tracks.

The rule for links: a lab names only the earlier concepts it actually uses, in one line each, with a link to the lab
that teaches them. It never re-teaches them.

    from agentlab import concepts
    concepts.back_box(14)           # markdown: the earlier concepts the agent loop uses, one line each, linked
"""
from __future__ import annotations

import html

from llmlab import concepts as llm
from raglab import concepts as rag
from sdlab import concepts as sd

TRACK = "Agents"

# id: (name, step, one line, as in the decks)
CONCEPTS: dict[int, tuple[str, int, str]] = {
    1: ("Intent classification", 1, "Work out what the user wants before deciding how to handle it."),
    2: ("Skip the LLM when you can", 1, "If plain code can answer reliably, don't call a model at all."),
    3: ("Tool calling", 2, "The model asks your code to run a function, and reads the result."),
    4: ("Tool design", 2, "Tools with clear names, narrow inputs and helpful errors."),
    5: ("Tool call validation", 2, "Check every tool call before it runs."),
    6: ("Fallback for bad model output", 2, "What to do when the model's answer is broken, empty or unsafe."),
    7: ("Tool execution workflows", 2, "Run several tool calls in the right order, safely."),
    8: ("Web search tool", 3, "Let the agent look things up on the public internet."),
    9: ("External API integration", 3, "Connect the agent to other companies' services through their APIs."),
    10: ("MCP vs API vs tool call", 3, "Three different things that are often confused."),
    11: ("MCP servers", 3, "A service that offers tools and data to AI apps in a standard way."),
    12: ("MCP clients", 3, "The part of an AI app that connects to MCP servers."),
    13: ("Agent skills", 3, "Packaged know-how an agent loads only when a task needs it."),
    14: ("The agent loop", 4, "Think, act, observe, and repeat until the task is done."),
    15: ("ReAct pattern", 4, "Reason out loud, then act, then look at the result."),
    16: ("Planning", 4, "Decide the steps before starting, then follow and adjust."),
    17: ("Parallel steps", 4, "Run independent steps at the same time."),
    18: ("Reflection", 4, "Check your own work before showing it."),
    19: ("Stop conditions", 4, "Know when to finish, and when to give up or ask for help."),
    20: ("Context engineering", 5, "Decide exactly what the model sees at each step."),
    21: ("Short-term memory", 5, "What the agent remembers within this conversation or task."),
    22: ("Context compaction", 5, "Shrink the conversation so far without losing what matters."),
    23: ("Long-term memory", 6, "What the agent remembers about a user across conversations."),
    24: ("Memory cold start", 6, "What the agent does when it knows nothing about the user yet."),
    25: ("Memory retrieval", 6, "Find the few memories that matter for this task."),
    26: ("Time-aware memory", 6, "Memories know when they were true, and when they stop being true."),
    27: ("Conversation history search", 6, "Search the full record of past conversations when memories aren't enough."),
    28: ("Explicit memory (\"remember this\")", 7, "When the user says \"remember this\", save it straight away."),
    29: ("Memory extraction", 7, "Pull useful, lasting facts out of a conversation automatically."),
    30: ("Validate memory before saving", 7, "Check every memory before it is stored."),
    31: ("Memory updates and conflicts", 7, "When a new memory disagrees with an old one."),
    32: ("Async memory writes", 7, "Save memories in the background so the user never waits."),
    33: ("Memory consolidation", 7, "Tidy memory over time: merge, summarise and forget."),
    34: ("Research / writer split", 8, "One agent gathers the facts, another writes the answer."),
    35: ("Orchestrator-worker pattern", 8, "A lead agent splits the work and hands parts to worker agents."),
    36: ("Multi-agent handoffs", 8, "One agent passes the conversation to a more suitable agent."),
    37: ("A2A protocol", 8, "A standard way for agents from different organisations to work together."),
    38: ("Harness engineering", 9, "Everything you build around the model to make it a reliable agent."),
    39: ("LangGraph", 9, "Build an agent as a graph of steps with shared state."),
    40: ("OpenAI Agents SDK", 9, "A lightweight way to build agents from agents, tools and handoffs."),
    41: ("State and checkpoints", 9, "Save the agent's progress after every step."),
    42: ("Human in the loop", 9, "Pause and ask a person before important or uncertain actions."),
    43: ("Checkpoint pruning", 9, "Keep the checkpoints you need, delete the rest."),
}

# lab: (title, the question it answers for Asha's task, concept ids in deck order, notebook name)
LABS: dict[int, tuple[str, str, list[int], str]] = {
    1: ("Understand", "What does Asha want, and does it even need the model?", [1, 2], "01_understand"),
    2: ("Use tools", "How does the model safely take actions like opening a dispute?", [3, 4, 5, 6, 7],
        "02_use_tools"),
    3: ("Connect", "How does it reach the web, outside APIs and shared tool servers?", [8, 9, 10, 11, 12, 13],
        "03_connect"),
    4: ("Loop & plan", "How does it work step by step, check its work and know when to stop?",
        [14, 15, 16, 17, 18, 19], "04_loop_and_plan"),
    5: ("Context", "What goes into the model's limited window at each step?", [20, 21, 22], "05_context"),
    6: ("Recall", "What does it already know about Asha, and how does it find it?", [23, 24, 25, 26, 27],
        "06_recall"),
    7: ("Remember", "What should it save from today, and how is memory kept correct?", [28, 29, 30, 31, 32, 33],
        "07_remember"),
    8: ("Team up", "When should several agents share the work, inside and outside the bank?", [34, 35, 36, 37],
        "08_team_up"),
    9: ("Production", "How is the whole thing built, tested, resumed and supervised?", [38, 39, 40, 41, 42, 43],
        "09_production"),
}

CHAINS = {
    "Focus": [1, 2, 20, 21, 22],
    "Action": [4, 3, 5, 6, 7],
    "Reach": [8, 9, 10, 11, 12, 13],
    "Reasoning": [14, 15, 16, 17, 18, 19],
    "Recall": [23, 24, 25, 26, 27],
    "Remember": [28, 29, 30, 31, 32, 33],
    "Teamwork": [34, 35, 36, 37],
    "Production": [38, 39, 40, 41, 42, 43],
}
CHAIN_LINES = {
    "Focus": "Use the model only when needed, and give it exactly what it needs.",
    "Action": "How an agent safely does things in the real world.",
    "Reach": "How an agent connects to information and systems outside itself.",
    "Reasoning": "How an agent thinks, acts and knows when it is done.",
    "Recall": "What the agent remembers about the user, and how it finds it.",
    "Remember": "How new memories are written, checked and kept tidy.",
    "Teamwork": "When one agent is not enough.",
    "Production": "Running agents reliably for real customers.",
}
LAB_COLOURS = {1: "#0f766e", 2: "#2563eb", 3: "#7c3aed", 4: "#c026d3", 5: "#dc2626", 6: "#d97706", 7: "#059669",
               8: "#0891b2", 9: "#4b5563"}

# Agents concept -> [(track, earlier concept id, how this concept uses it)]. Only the earlier concepts each one
# really uses. Concepts with no entry are new in this track (MCP clients, LangGraph, memory conflicts...).
BACK: dict[int, list[tuple[str, int, str]]] = {
    1: [("SD", 5, "intent classification is model routing moved one step earlier: decide the path before any "
                  "model runs"),
        ("RAG", 6, "the classifier reads the message as an embedding")],
    2: [("SD", 27, "the cheapest call is the one you don't make: code answers a third of messages for almost "
                    "nothing")],
    3: [("LLM", 20, "a tool call is a structured output that your code runs")],
    4: [("LLM", 7, "a tool's name and description are a prompt the model reads on every turn")],
    5: [("LLM", 20, "the first check is the same JSON schema the model was asked to follow")],
    6: [("LLM", 20, "the first rung of the ladder is asking again for output that matches the schema"),
        ("SD", 22, "the last rungs are a stronger model, then a fixed template: a fallback chain")],
    7: [("SD", 20, "every tool call has a timeout, so a slow service can't stall the task"),
        ("SD", 24, "side effects such as the SMS go through a queue with idempotency keys")],
    8: [("LLM", 22, "search results come back with IDs, so the answer can cite them"),
        ("RAG", 17, "a web result is cited like a policy chunk")],
    9: [("SD", 19, "a partner's API has rate limits, like a model provider's"),
         ("SD", 21, "a circuit breaker stops calls to a partner that keeps failing")],
    11: [("SD", 4, "an MCP server is a gateway for tools: one front door, many apps")],
    13: [("LLM", 6, "a skill is a block of instructions, like a system prompt, loaded only when needed")],
    14: [("LLM", 13, "every turn re-sends the conversation, so input tokens and cost grow each turn"),
        ("LLM", 17, "the repeated start of each turn is cached, which keeps the loop affordable")],
    15: [("LLM", 9, "the thought before each action is chain of thought, one sentence at a time")],
    16: [("LLM", 3, "a reasoning model writes the plan for long tasks")],
    17: [("SD", 19, "parallel calls reach a partner's rate limit sooner")],
    18: [("LLM", 21, "reflection catches hallucinated facts before the customer sees them"),
         ("LLM", 22, "the review checks each claim against its source ID")],
    19: [("SD", 7, "a token budget per task is one of the stop conditions"),
        ("SD", 20, "so is a time limit")],
    20: [("LLM", 12, "the window is the hard limit; context engineering decides what earns a place"),
         ("LLM", 18, "stable parts first, so the prefix cache hits on every turn"),
         ("SD", 8, "the same window management, now rebuilt before every step of the loop")],
    21: [("LLM", 12, "short-term memory is what is kept in the window for this task")],
    22: [("SD", 8, "compaction is the history summary, done mid-task when the window fills")],
    23: [("RAG", 10, "memories live in Postgres with pgvector, like the policy chunks"),
         ("RAG", 15, "every search is filtered to one user, like a metadata filter")],
    25: [("RAG", 7, "relevance is cosine similarity between the task and each memory"),
         ("RAG", 20, "retrieval is measured the same way: is the needed memory in the top k?")],
    26: [("RAG", 15, "\"still true today\" is a filter on valid_from and valid_until, like a policy's status")],
    27: [("RAG", 14, "history search is hybrid search with rank fusion over past conversations")],
    29: [("LLM", 20, "a small model extracts facts as structured output, with a quote as evidence")],
    30: [("LLM", 21, "an extracted fact can be invented, so it is checked against the conversation first")],
    32: [("SD", 24, "memory writes are background jobs on a queue, sized with Little's law")],
    33: [("SD", 25, "consolidation runs as a nightly batch job")],
    34: [("LLM", 1, "the writer can be a small model, because the researcher has done the hard part"),
         ("RAG", 17, "the fact sheet keeps the citations")],
    35: [("RAG", 18, "agentic RAG was one agent deciding what to search; here a lead agent splits the work")],
    36: [("SD", 5, "a handoff routes the conversation to the right agent, as routing picks the right model")],
    37: [("SD", 20, "every call to a partner's agent has a timeout and a fallback")],
    38: [("LLM", 1, "every change is tested on a fixed set of tasks before it ships, as models were chosen")],
    41: [("SD", 24, "a checkpointed run resumes like a retried job, without repeating side effects")],
}

NOTEBOOK = {"LLM": "https://colab.research.google.com/github/aashaysocial27-maker/llm-concepts-labs/blob/main/notebooks/",
            "RAG": "https://colab.research.google.com/github/aashaysocial27-maker/rag-concepts-labs/blob/main/notebooks/",
            "SD": "https://colab.research.google.com/github/aashaysocial27-maker/ai-system-design-labs/blob/main/notebooks/",
            "Agents": "https://colab.research.google.com/github/aashaysocial27-maker/ai-agents-labs/blob/main/notebooks/"}


def name(cid: int) -> str:
    return f"{cid} · {CONCEPTS[cid][0]}"


def step_of(cid: int) -> int:
    return CONCEPTS[cid][1]


def chain_of(cid: int) -> str:
    return next(c for c, ids in CHAINS.items() if cid in ids)


def earlier(track: str, cid: int) -> dict:
    """An earlier concept: its label, one line, and the lab (and notebook) that teaches it."""
    reg = {"LLM": llm, "RAG": rag, "SD": sd}[track]
    title, lab, line = reg.CONCEPTS[cid]
    nb = reg.LABS[lab][3]
    return {"label": f"{track} {cid} · {title}", "line": line, "lab": f"{track} Lab {lab}",
            "url": f"{NOTEBOOK[track]}{nb}.ipynb", "track": track, "id": cid}


def links(*ids: int) -> list[dict]:
    """Every (Agents concept, earlier concept, why) for these concepts, in order."""
    return [{"agents": i, **earlier(track, cid), "why": why} for i in ids for track, cid, why in BACK.get(i, [])]


def back_box(*ids: int, heading: str = "⬅ From earlier tracks") -> str:
    """Markdown: only the earlier concepts these Agents concepts use, one line each, linked. Not a re-lesson."""
    rows = links(*ids)
    if not rows:
        return ""
    lines = [f"> - **Agents {r['agents']}** uses [**{r['label']}**]({r['url']}) ({r['lab']}): {r['why']}."
             for r in rows]
    return f"> #### {heading}\n> You've met these before. One line each; click to revisit.\n" + "\n".join(lines)


def chip(track: str, cid: int) -> str:
    """A small inline link to an earlier concept, e.g. next to a number in the playground: 'LLM 17'."""
    e = earlier(track, cid)
    return (f'<a href="{e["url"]}" target="_blank" title="{html.escape(e["label"] + ": " + e["line"])}" '
            f'style="font:600 11px system-ui;padding:1px 6px;border-radius:8px;background:#eef2ff;color:#3730a3;'
            f'text-decoration:none;margin-left:4px">{track} {cid}</a>')


def bridge_table() -> str:
    rows = ["| Agents concept | Builds on | How |", "|---|---|---|"]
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
    every = list(range(1, 44))
    assert sorted(CONCEPTS) == every
    assert sorted(i for ids in CHAINS.values() for i in ids) == every
    assert sorted(i for _, _, ids, _ in LABS.values() for i in ids) == every
    for i, (_, step, _) in CONCEPTS.items():
        assert i in LABS[step][2], i
    for i, refs in BACK.items():
        assert i in CONCEPTS
        for track, cid, why in refs:
            assert track in ("LLM", "RAG", "SD") and earlier(track, cid)["label"], (i, track, cid)
            assert why and not why.endswith("."), (i, why)
