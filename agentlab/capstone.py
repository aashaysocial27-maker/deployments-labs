"""Capstone · design the Disputes agent end to end: a latency and cost budget for one task, a capacity plan for
300,000 tasks a day, and the decision register. Change a lever, see what it costs; save your design.

    from agentlab import capstone
    d = capstone.Design()                          # the deck's design
    capstone.budget(d)                             # Asha's task, stage by stage
    capstone.plan(d)                               # $ a day, component by component
    capstone.save(d)                               # agent_design.json
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from . import agent, bridge


@dataclass
class Design:
    prompt_cache: bool = True          # Agents 16
    parallel_lookups: bool = True      # Agents 28
    checkpoints: bool = True           # Agents 14
    reflection: bool = True            # Agents 24
    writer_split: bool = True          # Agents 25
    route_with_code: bool = True       # Agents 29: 35 % code / 25 % one call / 30 % agent / 10 % ask
    messages_per_day: int = 1_000_000
    crash_rate: float = 0.001          # worker crashes per run


TASK_BUDGET = {"seconds_p95": 12.0, "cents": 6.0}


def budget(d: Design | None = None) -> list[dict]:
    """Asha's task: time along the critical path and cost, stage by stage."""
    d = d or Design()
    loop_c = agent.loop_cost(cached_share=0.8 if d.prompt_cache else 0.0) * 100
    lookups = 1.5 if d.parallel_lookups else 2.5
    rows = [("Classify, route, recall 3 memories", 0.055, 0.0, "7, 29, 22"),
            ("6 model turns" + (", prefix cached" if d.prompt_cache else ", no cache"), 2.4, loop_c, "4, 5, 16, 23"),
            ("3 lookups " + ("in parallel" if d.parallel_lookups else "one after another"), lookups, 0.5,
             "28, 9, 3"),
            ("PowerCo check over A2A", 1.6, 0.05, "34"),
            ("create_dispute ×2 (one rejected)", 0.7, 0.0, "30, 2"),
            ("send_sms with one retry", 2.0, 0.1, "10, 2")]
    if d.reflection or d.writer_split:
        rows.append(("Reflection" + (" + writer" if d.writer_split else ""), 0.8,
                     (0.4 if d.reflection else 0) + (0.05 if d.writer_split else 0), "24, 25"))
    total_s = sum(r[1] for r in rows)
    total_c = sum(r[2] for r in rows)
    crash_extra = 0.0 if d.checkpoints else d.crash_rate * loop_c       # rerun from the start after a crash
    out = [{"stage": s, "seconds": round(t, 2), "cost (¢)": round(c, 2), "concepts": k} for s, t, c, k in rows]
    out.append({"stage": "Total for Asha", "seconds": round(total_s, 1), "cost (¢)": round(total_c + crash_extra, 2),
                "concepts": ""})
    out.append({"stage": "Afterwards: memory job (off her path)", "seconds": 1.5, "cost (¢)": 0.1,
                "concepts": "37, 20, 42, 21"})
    return out


def within_budget(d: Design | None = None) -> dict:
    b = budget(d)
    total = next(r for r in b if r["stage"] == "Total for Asha")
    return {"seconds": total["seconds"], "≤ 12 s": total["seconds"] <= TASK_BUDGET["seconds_p95"],
            "cost (¢)": total["cost (¢)"], "≤ 6¢": total["cost (¢)"] <= TASK_BUDGET["cents"]}


def plan(d: Design | None = None) -> list[dict]:
    """The capacity and cost plan, $ a day, scaled to messages_per_day."""
    d = d or Design()
    k = d.messages_per_day / 1_000_000
    share_agent = 0.30 if d.route_with_code else 1.0
    tasks = 300_000 * k * (share_agent / 0.30)
    loop_c = agent.loop_cost(cached_share=0.8 if d.prompt_cache else 0.0) * 100
    rows = [("Intent classifier (7)", "1 M a day, 35/s peak", 10 * k),
            ("Single model calls (29)", "250,000 a day, 0.5¢", 1_250 * k if d.route_with_code else 0),
            ("Clarifying questions (29)", "100,000 a day, 0.1¢", 100 * k if d.route_with_code else 0),
            ("Agent loop (4, 16)", f"{tasks:,.0f} tasks, {loop_c:.1f}¢ each", tasks * loop_c / 100),
            ("Web search (9)", "40 % of tasks, 0.5¢", tasks * 0.4 * 0.005),
            ("SMS (10)", "≈ 30,000 dispute texts", 30 * k),
            ("Reflection (24)", "one review a task, 0.4¢", tasks * 0.004 if d.reflection else 0),
            ("Writer (25)", "one call a task, 0.05¢", tasks * 0.0005 if d.writer_split else 0),
            ("Memory pipeline (20, 42, 37, 36)", "12/s × 1.5 s, 24 workers", 355 * k),
            ("Runtime: MCP, Postgres, Redis (11, 19, 14)", "73 tool calls/s, 25 writes/s",
             250 * k * (1.0 if d.checkpoints else 0.8))]
    out = [{"component": c, "load": l, "$ a day": round(v)} for c, l, v in rows]
    total = sum(r["$ a day"] for r in out)
    out.append({"component": "Total", "load": f"≈ ${total * 30 / 1000:,.0f}k a month", "$ a day": total})
    return out


def compare(d: Design) -> dict:
    """Your design vs the deck's."""
    base, mine = plan(Design()), plan(d)
    wb, wm = within_budget(Design()), within_budget(d)
    return {"$ a day (deck)": base[-1]["$ a day"], "$ a day (yours)": mine[-1]["$ a day"],
            "task seconds (deck)": wb["seconds"], "task seconds (yours)": wm["seconds"],
            "task ¢ (deck)": wb["cost (¢)"], "task ¢ (yours)": wm["cost (¢)"],
            "in budget (≤ 12 s, ≤ 6¢)": wm["≤ 12 s"] and wm["≤ 6¢"],
            "runs in flight at peak": round(bridge.in_flight(10.4 * d.messages_per_day / 1e6
                                                             * ((0.30 if d.route_with_code else 1.0) / 0.30),
                                                             wm["seconds"]))}


DECISIONS = [   # one ADR per concept, journey order (the Advanced deck's decision register)
    (7, "Calibrated classifier; act ≥ 0.85, ask 0.6–0.85"), (29, "Route table from offline evals; unknown → agent"),
    (1, "Harness executes tools: async, timeouts, is_error"), (3, "Tools reviewed like APIs; results ≤ 500 tokens"),
    (30, "Validation library: schema, authz, rules, keys"), (8, "Structured outputs + 4-rung ladder, template last"),
    (2, "Workflow helper: ≤ 2 tries, jitter, outbox"), (9, "Search tool extracts and labels; money facts from core"),
    (10, "One wrapper per partner API, shared rate limit"), (31, "MCP for systems used by 2+ agent apps"),
    (11, "Team-owned MCP servers, ≤ 5 agent-shaped tools"), (12, "Per-agent allow-lists, default deny"),
    (32, "Procedures in versioned skills, index in prompt"), (4, "Manual loop with usage, checkpoints and limits"),
    (5, "One-sentence thought per tool call, logged"), (23, "Plan-and-execute for ≥ 4-step intents"),
    (28, "Parallel calls per turn under semaphores"), (24, "Code checks + one small-model review, 1 revision"),
    (6, "Limits ≈ 1.3× p99; goal check in code"), (16, "Budgeted context builder, stable first, evidence last"),
    (18, "Thread in Redis 24 h; clear results after 3 turns"), (17, "Compact at 70 %, keep 5 steps, verify ids"),
    (19, "Memories in Postgres + pgvector, per-user filter"), (41, "Layered defaults + one end-of-task question"),
    (22, "Exact search → validity → blended score → top 3"), (39, "valid_from / valid_until, resolved at write"),
    (40, "Hybrid history search (RRF), on demand"), (38, "Synchronous save / forget with tombstones"),
    (20, "Small-model extraction with evidence quotes"), (42, "Fixed validation pipeline, sensitive check first"),
    (21, "Attribute-keyed rules; supersede, never overwrite"), (37, "Queue, per-user lock, 24 workers, dead letters"),
    (36, "Nightly expire, fade and merge per attribute"), (25, "Researcher → typed fact sheet → small writer"),
    (26, "Orchestrator only for ≥ 10 items; ≤ 4 workers"), (27, "Structured handoff notes; max 3, then a person"),
    (34, "A2A for partners; 10 s timeout, pending fallback"), (35, "800-task paired eval with cost guard per change"),
    (13, "LangGraph + Postgres checkpointer for durable runs"), (33, "Agents SDK for the conversational layer"),
    (14, "Checkpoint every step; key every side effect"), (15, "Rule-based interrupts with evidence packets"),
    (43, "Day partitions; prune by state, then age"),
]


def decisions(step: int | None = None) -> list[dict]:
    from . import concepts
    return [{"concept": f"Agents {concepts.name(c)}", "step": concepts.step_of(c), "decision": t}
            for c, t in DECISIONS if step is None or concepts.step_of(c) == step]


def save(d: Design, path: str | Path = "agent_design.json", notes: str = "") -> Path:
    p = Path(path)
    p.write_text(json.dumps({"design": asdict(d), "budget": budget(d), "plan": plan(d), "compare": compare(d),
                             "notes": notes}, indent=2, ensure_ascii=False))
    return p
