"""Step 5 · Context: context engineering (Agents 20), short-term memory (21) and context compaction (22).

    from agentlab import context
    context.build()                       # what the model sees on Asha's 4th turn, in order, against the budget
    context.compaction()                  # a long Business task: the window fills, then is compacted
"""
from __future__ import annotations

import re

from llmlab import tokens

from . import agent, connect, world

BUDGET = 8000


def _t(text: str) -> int:
    return tokens.estimate(text)


# ------------------------------------------------------------------ Agents 20 · context engineering
def parts_for_asha(turn: int = 4) -> list[dict]:
    """Everything that could go into the window on Asha's 4th turn, with its priority (lower = keep first) and
    whether it's stable across turns (stable parts go first, so the prefix cache hits)."""
    r = agent.run(limits=agent.Limits(max_turns=turn - 1))
    tool_results = "\n".join(f"{c['tool']}: {c['result'] if c['ok'] else c['error']}" for t in r.turns
                             for c in t["calls"])
    from . import memory
    mems = memory.retrieve(world.ASHA, k=3)
    all_mems = "\n".join(m["text"] for m in memory.MEMORIES)
    parts = [
        ("instructions", agent.SYSTEM, 0, True),
        ("tool definitions (6 tools)", "\n".join(str(t) for t in world.tool_specs(agent.LOOP_TOOLS)), 0, True),
        ("skill: file-a-dispute", connect.load_skill("file-a-dispute"), 1, True),
        ("Asha's 3 most relevant memories", "\n".join(m["text"] for m in mems), 2, True),
        ("all 23 of Asha's memories", all_mems, 9, True),
        ("the task: Asha's message", world.ASHA, 0, False),
        ("steps so far: thoughts and tool results", tool_results, 3, False),
        ("evidence: POL-12 §3 and §4 (full sections)", "\n".join(world.POLICIES.values()) * 2, 4, False),
        ("every policy (whole library)", "\n".join(world.POLICIES.values()) * 150, 9, False),
    ]
    return [{"part": p, "tokens": _t(text), "priority": prio, "stable": stable} for p, text, prio, stable in parts]


def build(budget: int = BUDGET, order: str = "stable first", include_everything: bool = False) -> dict:
    """A budgeted context builder: drop the lowest-priority parts until it fits; stable parts first, the evidence
    the model must use last (models use the start and end of a long prompt best)."""
    parts = parts_for_asha()
    if not include_everything:
        parts = [p for p in parts if p["priority"] < 9]
    kept = sorted(parts, key=lambda p: p["priority"])
    while sum(p["tokens"] for p in kept) > budget:
        kept.pop()                                    # drop the lowest priority (the last after sorting)
    if order == "stable first":
        kept.sort(key=lambda p: (not p["stable"], p["part"].startswith("evidence")))
    else:
        kept.sort(key=lambda p: (p["stable"], p["part"]))
    pos, rows = 0, []
    cached_until = None
    for p in kept:
        if cached_until is None and not p["stable"]:
            cached_until = pos
        rows.append({"position": pos, "part": p["part"], "tokens": p["tokens"], "stable": p["stable"]})
        pos += p["tokens"]
    cached_until = pos if cached_until is None else cached_until
    dropped = [p["part"] for p in parts if p not in kept]
    return {"rows": rows, "total": pos, "budget": budget, "fits": pos <= budget,
            "prefix that can be cached": cached_until, "dropped": dropped}


def compare_orders() -> list[dict]:
    out = []
    for label, kw in (("everything we have", {"include_everything": True, "budget": 10 ** 6}),
                      ("budgeted, stable first, evidence last", {}),
                      ("budgeted, changing parts first", {"order": "changing first"})):
        b = build(**kw)
        out.append({"context": label, "tokens": b["total"], "fits 8,000": b["total"] <= BUDGET,
                    "cacheable prefix": b["prefix that can be cached"],
                    "cost of this turn (¢)": round(((b["total"] - b["prefix that can be cached"]) * 3 +
                                                    b["prefix that can be cached"] * 0.3 + 133 * 15) / 1e4, 3)})
    return out


# ------------------------------------------------------------------ Agents 21 · short-term memory
def thread(turns: int = 6, clear_after: int | None = 3) -> list[dict]:
    """The task's working memory: every step is kept, but bulky tool results are replaced by a one-line note
    once they're `clear_after` turns old (the ids stay)."""
    r = agent.run()
    rows = []
    for now in range(1, turns + 1):
        size = 0
        for t in r.turns[:now]:
            for c in t["calls"]:
                full = _t(str(c["result"] if c["ok"] else c["error"]))
                old = clear_after is not None and now - t["turn"] >= clear_after
                size += 25 if old else full
            size += _t(t["thought"])
        rows.append({"turn": now, "thread tokens": size})
    return rows


SHORT_TERM = {"where": "Redis, keyed by conversation id", "kept for": "24 hours",
              "holds": "Asha's message, each thought, each tool call and its result, the plan",
              "not": "anything about Asha from earlier conversations: that's long-term memory (Lab 6)"}


# ------------------------------------------------------------------ Agents 22 · context compaction
def business_task(items: int = 60) -> list[str]:
    """Sharma Traders (a Business customer) asks: 'reconcile November: find every duplicate supplier payment
    and dispute it'. Each step's notes mention ids that must survive compaction."""
    steps = []
    for i in range(items):
        tid, did = f"T-{6100 + i}", f"DR-{5000 + i}"
        dup = i % 3 == 0
        steps.append(f"Step {i + 1}: checked supplier payment {tid} (₹{(i + 3) * 1170:,}) against invoice "
                     f"INV-{880 + i}. " + (f"Duplicate of {f'T-{6099 + i}'}: opened dispute {did}. " if dup else
                                           "Matches the invoice: no action. ") +
                     "Raw ledger rows: " + "; ".join(f"row {j}: {tid} amount {(i + 3) * 1170} status posted"
                                                     for j in range(8)))
    return steps


def _ids(text: str) -> set:
    return set(re.findall(r"\bDR-\d{4}\b", text))


def summarise(steps: list[str], keep_ids: bool = True) -> str:
    """A compaction summary. Offline it's a rule: count the checks and list the disputes; a careless summary
    (keep_ids=False) keeps only the counts."""
    disputes = sorted(set().union(*(_ids(s) for s in steps)))
    base = f"Summary of steps 1-{len(steps)}: {len(steps)} payments checked, {len(disputes)} duplicates disputed."
    return base + (f" Disputes opened: {', '.join(disputes)}." if keep_ids else "")


def compaction(items: int = 60, budget: int = BUDGET, at: float = 0.7, keep_last: int = 5,
               keep_ids: bool = True, base: int = 2800) -> list[dict]:
    """Run the long task step by step. When the window passes `at` × budget, replace older steps with a summary
    and keep the last `keep_last` steps in full. Then check every dispute id is still in the window."""
    steps = business_task(items)
    window: list[str] = []
    rows = []
    for i, s in enumerate(steps, 1):
        window.append(s)
        size = base + sum(_t(x) for x in window)
        note = ""
        if size > at * budget and at < 1:
            old, recent = window[:-keep_last], window[-keep_last:]
            if old:
                prior = [x for x in old if x.startswith("Summary")]
                window = [summarise([*prior, *[x for x in old if not x.startswith("Summary")]], keep_ids)] + recent
                size = base + sum(_t(x) for x in window)
                note = "compacted"
        all_ids = set().union(*(_ids(x) for x in steps[:i]))
        in_window = set().union(*(_ids(x) for x in window)) if window else set()
        rows.append({"step": i, "window tokens": size, "fits": size <= budget, "event": note,
                     "dispute ids still known": f"{len(in_window & all_ids)}/{len(all_ids)}"})
        if size > budget:
            rows[-1]["event"] = "over the window: the task fails"
            break
    return rows
