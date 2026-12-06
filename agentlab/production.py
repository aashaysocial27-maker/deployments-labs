"""Step 9 · Production: harness engineering (Agents 35), LangGraph (13), the OpenAI Agents SDK (33), state and
checkpoints (14), human in the loop (15) and checkpoint pruning (43).

The graph runner here is ~80 lines of plain Python with the same ideas as LangGraph: nodes, edges, shared state,
a checkpoint after every node, and an interrupt that waits for a person. LANGGRAPH_CODE and AGENTS_SDK_CODE show
the same design in those frameworks (not run here).

    from agentlab import production as P
    P.harness_ablation()                  # the real loop with each harness part switched off, checked in code
    P.crash_and_resume()                  # the worker dies after the SMS; resume vs rerun, with and without keys
    P.approval_demo(amount=7_800)         # above ₹5,000 the graph pauses for Priya
"""
from __future__ import annotations

import copy
import math
import random

from . import agent, world

# ------------------------------------------------------------------ Agents 35 · harness engineering
def harness_ablation() -> list[dict]:
    """Same task, same (offline) model: switch harness parts off one at a time and check the result in code."""
    cases = [("full harness", {}, {}),
             ("no tool-call validation", {"validate": False}, {}),
             ("no reflection", {"reflect": False}, {}),
             ("no limits, broken policy search", {"limits": agent.Limits.none()}, {"broken": ("search_policy",)}),
             ("limits on, broken policy search", {}, {"broken": ("search_policy",)}),
             ("no prompt cache", {"limits": agent.Limits(max_usd=1.0), "cache": False}, {})]
    rows = []
    for label, kw, wkw in cases:
        r = agent.run(w=world.World(**wkw), **kw)
        g = agent.goal_check(r)
        rows.append({"harness": label, "stopped": r.stopped[:45], "task done (checked in code)": g["task done"],
                     "seconds": r.seconds, "cost (¢)": round(r.usd * 100, 2),
                     "what went wrong": next((k for k, v in g.items() if not v and k != "task done"), "-")})
    return rows


LADDER = [   # the deck's harness-improvement ladder (200 tasks, same model; illustrative)
    ("baseline", 0.71, 4.5), ("tool descriptions", 0.78, 4.4), ("errors that explain the fix", 0.83, 4.2),
    ("reflection", 0.86, 4.3), ("context trimming", 0.89, 3.9)]

CATEGORIES = ["duplicate payment", "card blocked", "fee question", "loan question", "fraud report"]


def standard_error(p: float, n: int) -> float:
    return math.sqrt(p * (1 - p) / n)


def tasks_needed(p: float, margin: float) -> int:
    """How many eval tasks for ± `margin` (one standard error)."""
    return math.ceil(p * (1 - p) / margin ** 2)


def eval_set(n: int = 200, seed: int = 7) -> list[dict]:
    """n eval tasks, each with a category and the ladder step from which it passes (so each step's success rate
    matches LADDER exactly; which tasks are hard is shuffled)."""
    rng = random.Random(seed)
    order = list(range(n))
    rng.shuffle(order)
    counts = [round(p * n) for _, p, _ in LADDER]
    level_of = {}
    for rank, i in enumerate(order):
        level_of[i] = next((k for k, c in enumerate(counts) if rank < c), len(counts))
    return [{"task": f"E-{i + 1:03d}", "category": CATEGORIES[i % len(CATEGORIES)], "passes from": level_of[i]}
            for i in range(n)]


def run_eval(level: int, tasks=None, noise: float = 0.0, seed: int = 1) -> dict:
    """Pass or fail per task at a harness level. `noise` flips a few results at random, as a real model's run-to-run
    variation does."""
    tasks = tasks or eval_set()
    rng = random.Random(seed * 100 + level)
    out = {}
    for t in tasks:
        ok = t["passes from"] <= level
        if noise and rng.random() < noise:
            ok = not ok
        out[t["task"]] = ok
    return out


def rerun_noise(level: int = 4, runs: int = 5, noise: float = 0.04) -> list[dict]:
    """The SAME harness run 5 times: the score moves by a few points with no change at all."""
    tasks = eval_set()
    return [{"run": k + 1, "task success": f"{sum(run_eval(level, tasks, noise, seed=k).values()) / len(tasks):.1%}"}
            for k in range(runs)]


def ladder_table(n: int = 200) -> list[dict]:
    tasks = eval_set(n)
    rows = []
    for lvl, (name, _, cents) in enumerate(LADDER):
        res = run_eval(lvl, tasks)
        p = sum(res.values()) / len(res)
        rows.append({"harness change": name, "task success": f"{p:.0%}",
                     "± (1 standard error)": f"{standard_error(p, n) * 100:.1f} points", "cost per task (¢)": cents})
    return rows


def paired(a: int, b: int, tasks=None, noise: float = 0.03) -> dict:
    """Compare two harness versions on the same tasks (one run each, with normal run-to-run noise): count wins
    and losses, not just the averages."""
    tasks = tasks or eval_set()
    ra, rb = run_eval(a, tasks, noise, seed=1), run_eval(b, tasks, noise, seed=2)
    wins = [t for t in ra if rb[t] and not ra[t]]
    losses = [t for t in ra if ra[t] and not rb[t]]
    per_cat = {}
    for t in tasks:
        c = per_cat.setdefault(t["category"], [0, 0])
        c[0] += ra[t["task"]]
        c[1] += rb[t["task"]]
    return {"versions": f"{LADDER[a][0]} → {LADDER[b][0]}", "tasks that newly pass": len(wins),
            "tasks that newly fail": len(losses), "net": len(wins) - len(losses),
            "by category (before → after)": {k: f"{v[0]} → {v[1]}" for k, v in per_cat.items()}}


# ------------------------------------------------------------------ Agents 13 · a graph runner (LangGraph's ideas)
NODES = ["understand", "plan", "act", "approve", "notify", "reflect", "reply"]


def _understand(s, w):
    s["intent"] = "dispute.duplicate"
    return "plan"


def _plan(s, w):
    s["plan"] = ["find_debits", "search_policy", "ask_powerco_agent", "create_dispute"]
    return "act"


def _act(s, w):
    step = s["plan"][s["step"]]
    args = {"find_debits": {"customer_id": world.CUSTOMER, "days": 7, "biller": "PowerCo"},
            "search_policy": {"query": "duplicate payment refund"},
            "ask_powerco_agent": {"reference": "BILL-NOV-88213"}}.get(step)
    if step == "create_dispute":
        dup = world.duplicate(s["debits"])
        if dup["amount"] > s["approval_limit"] and not s.get("approved"):
            return "approve"
        key = f"{world.CUSTOMER}:{dup['transaction_id']}" if s["keys"] else f"run-{s['attempt']}-{random.random()}"
        args = {"customer_id": world.CUSTOMER, "transaction_id": dup["transaction_id"],
                "reason": "duplicate payment, confirmed by PowerCo", "idempotency_key": key}
        if dup["amount"] > world.APPROVAL_LIMIT and s.get("approved"):
            out = {"ok": True, "result": {"dispute_id": f"DR-{4471 + len(w.disputes)}", "approved_by": "Priya"}}
            w.side_effects.append(("dispute", out["result"]["dispute_id"], dup["transaction_id"]))
        else:
            out = w.call(step, args)
    else:
        out = w.call(step, args)
    if step == "find_debits":
        s["debits"] = out["result"]["debits"]
        if s.get("amount_override"):
            s["debits"] = [d | {"amount": s["amount_override"]} if d.get("reference") else d for d in s["debits"]]
    if step == "create_dispute" and out["ok"]:
        s["dispute"] = out["result"]["dispute_id"]
    s["step"] += 1
    return "act" if s["step"] < len(s["plan"]) else "notify"


def _approve(s, w):
    return "INTERRUPT"                    # pause: save state, wait for a person; resume with approved=True/False


def _notify(s, w):
    key = f"{world.CUSTOMER}:sms:{s['dispute']}" if s["keys"] else f"sms-{s['attempt']}-{random.random()}"
    text = f"ExampleBank: dispute {s['dispute']} opened for your duplicate PowerCo payment. Refund within 5 " \
           f"working days."
    out = w.call("send_sms", {"customer_id": world.CUSTOMER, "text": text, "idempotency_key": key})
    if not out["ok"]:
        out = w.call("send_sms", {"customer_id": world.CUSTOMER, "text": text, "idempotency_key": key})
    if s.get("crash_after") == "notify" and not s.get("crashed"):
        s["crashed"] = True
        raise RuntimeError("worker died after the SMS went out")
    return "reflect"


def _reflect(s, w):
    s["checked"] = True
    return "reply"


def _reply(s, w):
    s["reply"] = f"Hi Asha, dispute {s['dispute']} is open. It will be refunded within 5 working days [POL-12 §3]."
    return "END"


GRAPH = {"understand": _understand, "plan": _plan, "act": _act, "approve": _approve, "notify": _notify,
         "reflect": _reflect, "reply": _reply}


class Checkpoints:
    """A checkpoint table: (run_id, n) → state after each node, ≈ 40 KB each in production."""

    def __init__(self):
        self.rows: list[dict] = []

    def save(self, run_id, node, state, w):
        self.rows.append({"run_id": run_id, "n": len([r for r in self.rows if r["run_id"] == run_id]) + 1,
                          "after": node, "state": copy.deepcopy(state), "world": w.snapshot()})

    def latest(self, run_id):
        rows = [r for r in self.rows if r["run_id"] == run_id]
        return rows[-1] if rows else None


def run_graph(w: world.World | None = None, store: Checkpoints | None = None, run_id: str = "run-asha",
              resume: bool = False, keys: bool = True, crash_after: str | None = None,
              approval_limit: int = world.APPROVAL_LIMIT, amount_override: int | None = None,
              approved: bool | None = None) -> dict:
    """Walk the graph from `understand` (or from the last checkpoint with resume=True); checkpoint after every node."""
    w = w or world.World(sms_fail_first=False)
    store = store or Checkpoints()
    cp = store.latest(run_id) if resume else None
    if cp:
        state, node = copy.deepcopy(cp["state"]), cp["state"]["next"]
        state["attempt"] += 1
    else:
        state = {"step": 0, "keys": keys, "attempt": 1, "crash_after": crash_after, "approval_limit": approval_limit,
                 "amount_override": amount_override, "next": "understand"}
        node = "understand"
    if approved is not None:
        state["approved"] = approved
        if not approved:
            state["reply"] = "A disputes officer reviewed this and will call you today."
            store.save(run_id, "approve", state | {"next": "END"}, w)
            return {"state": state, "visits": ["approve (declined)"], "status": "done (declined by a person)",
                    "store": store, "world": w}
        node = "act"
    visits = []
    while node != "END":
        try:
            nxt = GRAPH[node](state, w)
        except RuntimeError as e:
            visits.append(f"{node} ✗ {e}")
            return {"state": state, "visits": visits, "status": "crashed", "store": store, "world": w}
        visits.append(node)
        if nxt == "INTERRUPT":
            state["next"] = "approve"
            store.save(run_id, node, state, w)
            return {"state": state, "visits": visits, "status": "paused for a person", "store": store, "world": w}
        state["next"] = nxt
        store.save(run_id, node, state, w)
        node = nxt
    return {"state": state, "visits": visits, "status": "done", "store": store, "world": w}


def crash_and_resume() -> list[dict]:
    """The worker dies right after sending the SMS (before its checkpoint). Three ways to carry on."""
    rows = []
    for label, resume, keys in (("resume from the last checkpoint, with keys", True, True),
                                ("rerun from the start, with keys", False, True),
                                ("rerun from the start, no keys", False, False)):
        w, store = world.World(sms_fail_first=False), Checkpoints()
        first = run_graph(w, store, keys=keys, crash_after="notify")
        again = run_graph(w, store, keys=keys, resume=resume)
        disputes = [s for s in w.side_effects if s[0] == "dispute"]
        texts = [s for s in w.side_effects if s[0] == "sms"]
        rows.append({"after the crash": label, "nodes run again": len(again["visits"]),
                     "disputes opened": len(disputes), "texts sent to Asha": len(texts),
                     "correct?": len(disputes) == 1 and len(texts) == 1})
    return rows


def checkpoint_cost(checkpoints: int = 6, kb: int = 40, write_ms: float = 10, load_ms: float = 20,
                    rerun_s: float = 9.0, sms_s: float = 2.0) -> dict:
    return {"per run (KB)": checkpoints * kb, "write time per run (ms)": checkpoints * write_ms,
            "resume after a crash at the SMS (s)": round(load_ms / 1000 + sms_s, 2),
            "rerun from the start (s)": rerun_s}


# ------------------------------------------------------------------ Agents 15 · human in the loop
def approval_demo(amount: int = 7_800, decision: bool = True) -> dict:
    """A ₹7,800 duplicate: the graph pauses before create_dispute, saves its state, and waits. Priya approves (or
    not) hours later, from any worker: the run resumes from the checkpoint."""
    w, store = world.World(sms_fail_first=False), Checkpoints()
    first = run_graph(w, store, amount_override=amount)
    out = {"amount": f"₹{amount:,}", "first run": " → ".join(first["visits"]), "status": first["status"]}
    if first["status"] == "paused for a person":
        second = run_graph(w, store, resume=True, approved=decision)
        out |= {"Priya": "approves" if decision else "declines", "after the decision": " → ".join(second["visits"]),
                "final status": second["status"], "reply": second["state"].get("reply")}
    else:
        out |= {"final status": first["status"], "reply": first["state"].get("reply")}
    return out


def reviewers(disputes: int = 30_000, paused_share: float = 0.015, review_min: float = 4, open_hours: float = 12,
              peak_factor: float = 1.6, per_reviewer_hour: float = 15, target_util: float = 0.67) -> dict:
    paused = disputes * paused_share
    avg = paused / open_hours
    peak = avg * peak_factor
    need = peak / per_reviewer_hour
    return {"paused a day": round(paused), "reviewer-hours a day": round(paused * review_min / 60, 1),
            "average per hour": round(avg, 1), "peak per hour": round(peak), "reviewers busy at peak": round(need, 1),
            "staff at peak": math.ceil(need / target_util)}


def threshold(error_rate_by_band=None, review_cost: float = 30) -> list[dict]:
    """Where should the approval threshold be? Expected loss of NOT reviewing vs ₹30 a review."""
    bands = error_rate_by_band or [(1_200, 0.002), (3_000, 0.004), (5_000, 0.006), (10_000, 0.008),
                                   (45_000, 0.012)]
    return [{"amount": f"₹{a:,}", "agent error rate": f"{e:.1%}", "expected loss unreviewed (₹)": round(a * e, 1),
             "review costs (₹)": review_cost, "review?": a * e > review_cost} for a, e in bands]


# ------------------------------------------------------------------ Agents 43 · checkpoint pruning
def storage(runs_per_day: int = 120_000, checkpoints: int = 6, kb: int = 40, days: int = 30,
            keep_all_days: int = 7) -> list[dict]:
    per_day_gb = runs_per_day * checkpoints * kb / 1e6
    final_gb = runs_per_day * kb / 1e6
    return [{"policy": "keep everything", "GB a day": round(per_day_gb, 1),
             f"GB after {days} days": round(per_day_gb * days)},
            {"policy": f"all for {keep_all_days} days, then final state only", "GB a day": round(per_day_gb, 1),
             f"GB after {days} days": round(per_day_gb * keep_all_days + final_gb * (days - keep_all_days))},
            {"policy": "final state only, from day 1", "GB a day": round(final_gb, 1),
             f"GB after {days} days": round(final_gb * days)}]


def prune(store: Checkpoints, keep: str = "final") -> dict:
    """Keep only each run's last checkpoint (completed runs) — paused runs keep theirs: they still need it."""
    before = len(store.rows)
    last = {}
    for r in store.rows:
        last[r["run_id"]] = r
    keep_rows = [r for r in store.rows if r is last[r["run_id"]]] if keep == "final" else store.rows
    store.rows = keep_rows
    return {"checkpoints before": before, "after": len(store.rows)}


def nightly_delete(rows: int = 600_000, batch: int = 2_000, batch_s: float = 0.5) -> dict:
    n = rows // batch
    return {"batches": n, "minutes": round(n * batch_s / 60, 1),
            "better": "partition the table by day and drop old partitions: instant, no table bloat"}


# ------------------------------------------------------------------ Agents 13 / 33 · the frameworks
GRAPH_VISITS = ["understand", "plan", "act", "act", "act", "act", "notify", "reflect", "reply"]

LANGGRAPH_CODE = '''# The same graph in LangGraph (pip install langgraph). Not run here.
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.types import interrupt, Command

class State(TypedDict, total=False):
    intent: str; plan: list[str]; step: int; dispute: str; approved: bool; reply: str

def approve(state: State):
    decision = interrupt({"amount": state["amount"], "why": "above ₹5,000"})   # pauses; state is saved
    return {"approved": decision == "yes"}

g = StateGraph(State)
for name, fn in [("understand", understand), ("plan", plan), ("act", act), ("approve", approve),
                 ("notify", notify), ("reflect", reflect), ("reply", reply)]:
    g.add_node(name, fn)
g.add_edge(START, "understand"); g.add_edge("understand", "plan"); g.add_edge("plan", "act")
g.add_conditional_edges("act", next_after_act, ["act", "approve", "notify"])
g.add_edge("approve", "act"); g.add_edge("notify", "reflect"); g.add_edge("reflect", "reply"); g.add_edge("reply", END)

app = g.compile(checkpointer=PostgresSaver.from_conn_string(DB_URL))       # a checkpoint after every node
cfg = {"configurable": {"thread_id": "run-asha"}}
app.invoke({"step": 0}, cfg)                     # runs until done, or until interrupt()
app.invoke(Command(resume="yes"), cfg)           # hours later, from any worker: carry on'''

AGENTS_SDK_CODE = '''# A prototype with the OpenAI Agents SDK (pip install openai-agents). Not run here.
from agents import Agent, Runner, function_tool, handoff, output_guardrail, GuardrailFunctionOutput

@function_tool
def find_debits(customer_id: str, days: int, biller: str | None = None) -> dict: ...
@function_tool
def create_dispute(customer_id: str, transaction_id: str, reason: str, idempotency_key: str) -> dict: ...
@function_tool
def send_sms(customer_id: str, text: str, idempotency_key: str) -> dict: ...

@output_guardrail
async def no_card_numbers(ctx, agent, output):            # regex + Luhn, ≈ 1 ms
    return GuardrailFunctionOutput(output_info=None, tripwire_triggered=has_card_number(output))

disputes = Agent(name="Disputes", instructions=DISPUTES_PROMPT,
                 tools=[find_debits, create_dispute, send_sms], output_guardrails=[no_card_numbers])
front = Agent(name="Front desk", instructions=FRONT_PROMPT, handoffs=[handoff(disputes)])

result = await Runner.run(front, "PowerCo took my electricity bill twice ...", max_turns=12)
# The SDK runs the loop and traces every model call, tool call and handoff (≈ 14 spans a run).
# Surviving restarts and long pauses for people needs your own state store (Agents 14) or a durable runtime.'''

FRAMEWORKS = [
    {"": "plain loop (Lab 4)", "you write": "the loop, state, retries, pauses", "good for": "learning; small agents",
     "survives a restart": "only if you add checkpoints"},
    {"": "OpenAI Agents SDK", "you write": "agents, tools, handoffs, guardrails", "good for":
     "fast prototypes; handoffs; tracing", "survives a restart": "no: add a state store or durable runtime"},
    {"": "LangGraph", "you write": "nodes, edges, state schema", "good for":
     "explicit branching; checkpoints; pauses for people", "survives a restart": "yes, with a checkpointer"},
]


def spans(runs_per_day: int = 300_000, per_run: int = 14, sample: float = 0.10) -> dict:
    return {"spans a day": runs_per_day * per_run, "exported at 10 %": round(runs_per_day * per_run * sample)}
