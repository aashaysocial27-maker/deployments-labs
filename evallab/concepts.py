"""The 33 Evals concepts, the 9 steps (one lab each), the 9 chains, and the links back to the earlier tracks.

Numbers follow the Evals decks (Beginners, Intermediate, Advanced). "Evals 11" is concept 11 of this track; "LLM 21",
"RAG 21", "SD 20" and "Agents 5" are concepts of the LLM Concepts, RAG Concepts, AI System Design and AI Agents
tracks.

The rule for links: a lab names only the earlier concepts it actually uses, in one line each, with a link to the lab
that teaches them. It never re-teaches them.

    from evallab import concepts
    concepts.back_box(11)           # markdown: the earlier concepts faithfulness uses, one line each, linked
"""
from __future__ import annotations

import html

from agentlab import concepts as agents
from llmlab import concepts as llm
from raglab import concepts as rag
from sdlab import concepts as sd

TRACK = "Evals"

# id: (name, step, one line, as in the decks)
CONCEPTS: dict[int, tuple[str, int, str]] = {
    1: ("Error analysis", 1, "Read real conversations, name the ways the assistant fails, and count them."),
    2: ("Human labeling", 1, "People mark conversations as good or bad, with a reason, so every score has a "
                              "trusted reference."),
    3: ("Golden datasets", 1, "A fixed, trusted set of test conversations with known good answers."),
    4: ("Synthetic test data", 1, "Generate extra test cases with an LLM to cover rare situations and new phrasings."),
    5: ("Rubric scoring", 2, "A checklist of what a good answer must contain, with points for each item."),
    6: ("LLM as a judge", 2, "Use a language model to score answers against a rubric, at the speed of a computer."),
    7: ("Pairwise comparison", 2, "Show the judge two answers and ask which is better, instead of grading one "
                                   "alone."),
    8: ("Judge calibration", 2, "Check how often the judge agrees with people, and adjust it until it does."),
    9: ("Answer relevance", 3, "Does the answer actually address what the customer asked?"),
    10: ("Context precision", 3, "Did the search step bring back the right documents, ranked near the top?"),
    11: ("Faithfulness", 3, "Is every claim in the answer supported by the documents and data it was given?"),
    12: ("Hallucination detection", 3, "Find answers that state things that are not true or not in the sources."),
    13: ("Tool call accuracy", 4, "Did the assistant call the right tool, with the right inputs?"),
    14: ("Trajectory evals", 4, "Check the whole path of steps the assistant took, not only the final answer."),
    15: ("Multi-turn evals", 4, "Test a whole conversation, turn by turn, not just one question and one answer."),
    16: ("Multi-session evals", 4, "Check that the assistant remembers correctly across separate conversations, "
                                  "days apart."),
    17: ("Repeat runs for flaky results", 5, "Run each test several times, because LLM answers vary from run to run."),
    18: ("Failure handling", 5, "Test how the assistant behaves when tools fail, and make sure eval errors aren't "
                               "counted as passes."),
    19: ("Regression evals in CI", 5, "Run the eval automatically on every change, and block changes that make "
                                     "things worse."),
    20: ("Prompt drift checks", 5, "Catch prompt changes that happen outside the normal review, and their effects."),
    21: ("Tracing", 6, "Record every step of a request (model calls, tools, timings) as one connected story."),
    22: ("OpenTelemetry for LLMs", 6, "An open standard for recording traces, so any tool can read them."),
    23: ("Langfuse", 6, "An open-source platform to view traces, score them and manage prompts and datasets."),
    24: ("Opik", 6, "Another open-source platform for tracing and evaluation, with built-in judge metrics."),
    25: ("Cost per request", 7, "How much one answer costs: tokens, tools and everything else, per request."),
    26: ("P95 latency", 7, "The time within which 95 % of requests finish: what most customers actually experience."),
    27: ("A/B testing prompts", 8, "Give two prompt versions to two groups of real users and compare the results."),
    28: ("A/B testing models", 8, "Compare two models on live traffic: quality, cost and speed together."),
    29: ("Interleaving", 8, "Mix results from two versions in one list and let users' choices pick the winner."),
    30: ("Multi-armed bandits", 8, "Shift traffic towards the best version automatically while you are still "
                                   "testing."),
    31: ("User feedback loops", 9, "Collect what users tell you (thumbs, comments, actions) and feed it back into "
                                   "evals."),
    32: ("Data drift", 9, "Notice when what users ask about changes, so your tests still match reality."),
    33: ("Model drift", 9, "Notice when the model's behaviour changes even though your prompt and data did not."),
}

# lab: (title, the question it answers for Asha's conversation, concept ids in deck order, notebook name)
LABS: dict[int, tuple[str, str, list[int], str]] = {
    1: ("Test set", "What should we test, and what does a good answer look like?", [1, 2, 3, 4], "01_test_set"),
    2: ("Score", "How do we score thousands of answers, and can we trust the scorer?", [5, 6, 7, 8], "02_score"),
    3: ("Grounding", "Does the answer address the question, and is every claim backed by a source?",
        [9, 10, 11, 12], "03_grounding"),
    4: ("Agents", "Did it take the right actions, in the right order, across turns and days?", [13, 14, 15, 16],
        "04_agents"),
    5: ("Run reliably", "Are the results real, or noise, broken tools and unreviewed changes?", [17, 18, 19, 20],
        "05_run_reliably"),
    6: ("Trace", "What exactly happened inside one request, and where do we look at it?", [21, 22, 23, 24],
        "06_trace"),
    7: ("Cost & speed", "What does one answer cost, and how long do most customers wait?", [25, 26],
        "07_cost_and_speed"),
    8: ("Experiment", "Is the new version better for real customers?", [27, 28, 29, 30], "08_experiment"),
    9: ("Monitor", "Is it still good next month, as customers and models change?", [31, 32, 33], "09_monitor"),
}

CHAINS = {
    "Test set": [1, 2, 3, 4],
    "Judge": [5, 6, 7, 8],
    "Grounding": [9, 10, 11, 12],
    "Agent": [13, 14, 15, 16],
    "Gate": [17, 18, 19, 20],
    "Observe": [21, 22, 23, 24],
    "Budget": [25, 26, 28],
    "Experiment": [27, 29, 30],
    "Production": [31, 32, 33],
}
CHAIN_LINES = {
    "Test set": "From real failures to a test set you can trust.",
    "Judge": "From a checklist to a judge that agrees with people.",
    "Grounding": "From \"on topic\" to \"every claim has a source\".",
    "Agent": "From one tool call to a whole relationship over days.",
    "Gate": "From a noisy score to a gate that blocks bad releases.",
    "Observe": "From one request's story to a platform the whole team uses.",
    "Budget": "Quality is not enough: it must be affordable and fast.",
    "Experiment": "From offline scores to proof with real customers.",
    "Production": "Keeping the eval true as the world changes.",
}
LAB_COLOURS = {1: "#0f766e", 2: "#2563eb", 3: "#7c3aed", 4: "#c026d3", 5: "#dc2626", 6: "#d97706", 7: "#059669",
               8: "#0891b2", 9: "#4b5563"}

# Evals concept -> [(track, earlier concept id, how this concept uses it)]. Only the earlier concepts each one
# really uses. Concepts with no entry are new in this track (error analysis, human labels, pairwise comparison,
# OpenTelemetry, Langfuse, Opik, A/B prompts, bandits).
BACK: dict[int, list[tuple[str, int, str]]] = {
    3: [("LLM", 1, "you chose a model on a fixed test set; a golden set is that set, kept trusted and versioned"),
        ("Agents", 38, "the agent's eval ladder ran on fixed tasks; this is where those tasks come from")],
    4: [("LLM", 8, "the generator is prompted with a few real cases as examples")],
    5: [("LLM", 7, "a rubric is a prompt: each criterion is written so a model and a person read it the same way")],
    6: [("LLM", 20, "the judge returns a structured verdict (reason first, then the score)"),
        ("LLM", 21, "the judge is a model too, so it can be wrong: that's why it is calibrated")],
    8: [("Agents", 1, "the intent classifier's confidence was calibrated the same way: compare with people's "
                       "labels")],
    9: [("RAG", 6, "relevance embeds the question and a question regenerated from the answer"),
         ("RAG", 7, "and compares them with cosine similarity")],
    10: [("RAG", 20, "recall@k asks whether the needed chunk is in the top k; precision asks how high"),
         ("RAG", 21, "NDCG and MRR are the same ranking measures, now run on every judged reply"),
         ("RAG", 16, "the reranker is the step whose ranking this scores")],
    11: [("LLM", 22, "every claim is checked against the source IDs the answer was given"),
        ("RAG", 17, "a citation is only useful if the cited chunk supports the claim")],
    12: [("LLM", 21, "a hallucination is what you met in the LLM track; here it is counted on live traffic")],
    13: [("Agents", 3, "a tool call is the model asking your code to run a function: this checks the request"),
         ("Agents", 5, "validation blocked bad calls at run time; tool call accuracy counts them across a test set")],
    14: [("Agents", 14, "the trajectory is the agent loop's steps, read back in order"),
         ("Agents", 19, "a stop condition that fires late shows up as extra steps"),
         ("Agents", 42, "skipping the human approval is a forbidden step that scores 0")],
    15: [("Agents", 21, "short-term memory must carry the amount and the date from turn 1 to turn 4")],
    16: [("Agents", 23, "long-term memory is what a second conversation, days later, should recall"),
        ("Agents", 30, "a memory saved without validation is what leaks into the next session")],
    17: [("LLM", 19, "temperature and sampling are why the same case can pass, then fail")],
    18: [("SD", 20, "a timed-out tool is a test case, not a crash of the eval"),
        ("SD", 22, "the fallback reply is what the eval checks when the tool fails"),
        ("Agents", 7, "retries with idempotency keys mean a retried tool call must not open a second dispute")],
    19: [("Agents", 38, "the harness was tested on every change; CI makes that automatic and blocking")],
    20: [("LLM", 6, "the system prompt is the thing that drifts; its hash is in every trace")],
    21: [("Agents", 15, "each thought and action the agent logged becomes a span")],
    25: [("LLM", 13, "cost per request starts from tokens × price"),
         ("LLM", 17, "a cached prefix is billed at a tenth, which changes the cost per reply"),
         ("SD", 27, "the levers that cut cost are the ones from System Design; this measures them per request")],
    26: [("SD", 18, "time to first token is the first part of the wait"),
         ("SD", 12, "the busier the servers, the longer the tail: the throughput vs latency trade-off")],
    28: [("LLM", 1, "model selection offline becomes a live test on real traffic"),
         ("SD", 5, "the router sends each arm's share of traffic to its model")],
    29: [("RAG", 16, "two rankers' result lists are interleaved, like two rerankers' outputs")],
    31: [("RAG", 17, "a thumbs-down on an answer points to the cited chunk that misled it")],
    32: [("RAG", 6, "drift in what people ask can be measured on embeddings, not only on intent labels"),
         ("Agents", 1, "the intent classifier's labels give the distribution to compare")],
    33: [("LLM", 1, "pin a dated model version, as in model selection, so a silent change can be caught")],
}

NOTEBOOK = {"LLM": "https://colab.research.google.com/github/aashaysocial27-maker/llm-concepts-labs/blob/main/notebooks/",
            "RAG": "https://colab.research.google.com/github/aashaysocial27-maker/rag-concepts-labs/blob/main/notebooks/",
            "SD": "https://colab.research.google.com/github/aashaysocial27-maker/ai-system-design-labs/blob/main/notebooks/",
            "Agents": "https://colab.research.google.com/github/aashaysocial27-maker/ai-agents-labs/blob/main/notebooks/",
            "Evals": "https://colab.research.google.com/github/aashaysocial27-maker/Evals-labs/blob/main/notebooks/"}
_REG = {"LLM": llm, "RAG": rag, "SD": sd, "Agents": agents}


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
    """Every (Evals concept, earlier concept, why) for these concepts, in order."""
    return [{"evals": i, **earlier(track, cid), "why": why} for i in ids for track, cid, why in BACK.get(i, [])]


def back_box(*ids: int, heading: str = "⬅ From earlier tracks") -> str:
    """Markdown: only the earlier concepts these Evals concepts use, one line each, linked. Not a re-lesson."""
    rows = links(*ids)
    if not rows:
        return ""
    lines = [f"> - **Evals {r['evals']}** uses [**{r['label']}**]({r['url']}) ({r['lab']}): {r['why']}."
             for r in rows]
    return f"> #### {heading}\n> You've met these before. One line each; click to revisit.\n" + "\n".join(lines)


def chip(track: str, cid: int) -> str:
    """A small inline link to an earlier concept, e.g. next to a number in the playground: 'RAG 21'."""
    e = earlier(track, cid)
    return (f'<a href="{e["url"]}" target="_blank" title="{html.escape(e["label"] + ": " + e["line"])}" '
            f'style="font:600 11px system-ui;padding:1px 6px;border-radius:8px;background:#eef2ff;color:#3730a3;'
            f'text-decoration:none;margin-left:4px">{track} {cid}</a>')


def bridge_table() -> str:
    rows = ["| Evals concept | Builds on | How |", "|---|---|---|"]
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
    every = list(range(1, 34))
    assert sorted(CONCEPTS) == every
    assert sorted(i for _, _, ids, _ in LABS.values() for i in ids) == every
    assert sorted(i for ids in CHAINS.values() for i in ids) == every     # Budget takes A/B models (28) from step 8
    for i, (_, step, _) in CONCEPTS.items():
        assert i in LABS[step][2], i
    for i, refs in BACK.items():
        assert i in CONCEPTS
        for track, cid, why in refs:
            assert track in _REG and earlier(track, cid)["label"], (i, track, cid)
            assert why and not why.endswith("."), (i, why)
