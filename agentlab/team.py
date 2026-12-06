"""Step 8 · Team up: research / writer split (Agents 25), orchestrator-worker (26), handoffs (27) and A2A (34).

    from agentlab import team
    team.fact_sheet()                     # the researcher's output: every fact has a source
    team.write(team.fact_sheet())         # the writer sees only the sheet
    team.orchestrate(workers=4)           # 40 supplier payments, split by id, coverage checked
    team.handoff_demo()                   # front desk → Disputes with an 80-token note
    team.a2a_check(slow=True)             # PowerCo's agent is slow: fall back to "pending"
"""
from __future__ import annotations

import json
import re

from llmlab import tokens

from . import agent, world

# ------------------------------------------------------------------ Agents 25 · research / writer split
SOURCES = ("core_banking", "policy", "a2a", "memory", "web")


def fact_sheet(include_web_rumour: bool = False) -> dict:
    """What the researcher hands over: short, typed, every fact with a source and a ref."""
    w = world.World()
    debits = w.call("find_debits", {"customer_id": world.CUSTOMER, "days": 7, "biller": "PowerCo"})["result"]
    dup = world.duplicate(debits["debits"])
    pc = world.powerco_agent({"reference": dup["reference"]})["artifact"]
    facts = [
        {"claim": f"{', '.join(d['transaction_id'] for d in debits['debits'])}: ₹{dup['amount']:,} each, 2 Dec",
         "source": "core_banking", "ref": dup["transaction_id"]},
        {"claim": f"PowerCo confirmed the duplicate; reversal {pc['reversal']}", "source": "a2a",
         "ref": pc["reversal"]},
        {"claim": "refund within 5 working days", "source": "policy", "ref": "POL-12 §3"},
        {"claim": f"dispute {world.DISPUTE_ID} opened for the later payment", "source": "core_banking",
         "ref": world.DISPUTE_ID},
        {"claim": "prefers SMS", "source": "memory", "ref": "M-01"},
    ]
    if include_web_rumour:     # what a researcher should reject: it's in its context, not on the sheet
        facts.append({"claim": "refunds take 3 days (forum post)", "source": "web", "ref": "W2"})
    return {"customer": world.CUSTOMER, "facts": facts, "open_questions": []}


STYLE = ("Write to the customer by first name. Three short sentences: what happened, what we did, when the money "
         "comes back. Cite refs in [ ]. Never promise a date. Then an SMS under 160 characters with no account "
         "numbers.")


def write(sheet: dict) -> dict:
    """The writer (offline: a template; with a key, a small model). It may only use facts on the sheet."""
    trusted = [x for x in sheet["facts"] if x["source"] != "web"]
    by = {x["ref"]: x["claim"] for x in trusted}
    reply = (f"Hi Asha, you were charged twice for your PowerCo bill on 2 December, and PowerCo has confirmed it "
             f"[{sheet['facts'][0]['ref']}, PW-5520]. "
             f"I've opened dispute {world.DISPUTE_ID} for the second payment [{world.DISPUTE_ID}]. "
             f"It will be refunded within 5 working days [POL-12 §3].")
    sms = f"ExampleBank: dispute {world.DISPUTE_ID} opened for your duplicate PowerCo payment of ₹1,200. " \
          f"Refund within 5 working days."
    used = sorted(set(re.findall(r"\[([^\]]+)\]", reply)))
    refs = {r.strip() for u in used for r in u.split(",")}
    unsupported = [r for r in refs if r not in by]
    return {"reply": reply, "sms": sms, "sms characters": len(sms), "refs cited": sorted(refs),
            "unsupported refs": unsupported, "facts on the sheet": len(sheet["facts"]),
            "facts ignored (not trusted)": [x["claim"] for x in sheet["facts"] if x["source"] == "web"]}


def context_sizes() -> list[dict]:
    """Who sees what: the researcher's context peaks large; the writer's is the sheet and the style guide."""
    sheet = json.dumps(fact_sheet())
    r = agent.run()
    peak = agent.loop_tokens(len(r.turns))[-1]["input tokens"]        # the researcher's last (largest) turn
    return [{"role": "researcher (tools, all raw results)", "context tokens (peak)": peak, "model": "mid"},
            {"role": "writer (fact sheet + style guide)", "context tokens (peak)":
             tokens.estimate(sheet) + tokens.estimate(STYLE), "model": "small"}]


def split_value(tasks_per_day: int = 300_000, before: float = 0.045, after: float = 0.010,
                extra_cents: float = 0.3) -> dict:
    """The deck's illustrative numbers: unsupported claims 4.5 % → 1.0 % for +0.3 ¢ a task."""
    return {"better replies a day": round(tasks_per_day * (before - after)),
            "extra cost a day ($)": round(tasks_per_day * extra_cents / 100),
            "extra cost per better reply (¢)": round(extra_cents / (before - after), 1)}


# ------------------------------------------------------------------ Agents 26 · orchestrator-worker
def supplier_payments(n: int = 40) -> list[dict]:
    """Sharma Traders' 40 November supplier payments; S-08 and S-17 are duplicates of the payment before them."""
    rows = []
    for i in range(1, n + 1):
        rows.append({"id": f"S-{i:02d}", "supplier": f"Supplier {chr(64 + (i % 7) + 1)}",
                     "amount": 10_000 + 1_250 * (i % 9), "invoice": f"INV-{900 + i}"})
    for dup, of in ((8, 7), (17, 16)):
        if dup <= n:
            rows[dup - 1].update({k: rows[of - 1][k] for k in ("supplier", "amount", "invoice")})
    return rows


def _check(items: list[dict], everything: list[dict]) -> list[dict]:
    """A worker: for each payment, is it a duplicate of an earlier one? Returns typed findings with evidence."""
    out = []
    for p in items:
        earlier = [q for q in everything if q["id"] < p["id"] and
                   (q["supplier"], q["amount"], q["invoice"]) == (p["supplier"], p["amount"], p["invoice"])]
        out.append({"payment_ref": p["id"], "duplicate_of": earlier[-1]["id"] if earlier else None,
                    "evidence": f"same supplier, amount and {p['invoice']}" if earlier else "unique invoice"})
    return out


def split(items: list[dict], workers: int, by: str = "id") -> list[list[dict]]:
    if by == "id":
        return [items[i::workers] for i in range(workers)]
    size = -(-len(items) // workers)                       # by "date range", with the boundary bug: overlap 1
    return [items[max(0, i * size - (1 if i else 0)):(i + 1) * size] for i in range(workers)]


def coverage(chunks: list[list[dict]], items: list[dict]) -> dict:
    ids = [p["id"] for c in chunks for p in c]
    missing = sorted(set(p["id"] for p in items) - set(ids))
    twice = sorted({i for i in ids if ids.count(i) > 1})
    return {"ok": not missing and not twice, "missing": missing, "checked twice": twice}


def orchestrate(workers: int = 4, n: int = 40, by: str = "id", per_item_s: float = 2.0,
                plan_merge_s: float = 5.0, item_tokens: int = 1_200, carried_tokens: int = 300) -> dict:
    """One agent's context holds every payment and every finding so far (1,500 tokens an item); a worker's holds
    only its own items (1,200 each)."""
    items = supplier_payments(n)
    if workers <= 1:
        found = _check(items, items)
        return {"workers": 1, "seconds": n * per_item_s, "largest context (tokens)": n * (item_tokens + carried_tokens),
                "duplicates": [f["payment_ref"] for f in found if f["duplicate_of"]], "coverage": "n/a (one agent)"}
    chunks = split(items, workers, by)
    cov = coverage(chunks, items)
    found = [f for c in chunks for f in _check(c, items)]
    longest = max(len(c) for c in chunks)
    return {"workers": workers, "seconds": longest * per_item_s + plan_merge_s,
            "largest context (tokens)": longest * item_tokens,
            "duplicates": sorted({f["payment_ref"] for f in found if f["duplicate_of"]}),
            "coverage": "passes: every id once" if cov["ok"] else f"FAILS: twice {cov['checked twice']}, "
                                                                 f"missing {cov['missing']}"}


def workers_table(n: int = 40, counts=(1, 2, 4, 8)) -> list[dict]:
    rows = []
    for w in counts:
        o = orchestrate(w, n)
        rows.append({"workers": w, "seconds": o["seconds"], "speed-up": round(n * 2.0 / o["seconds"], 1),
                     "largest context (tokens)": o["largest context (tokens)"]})
    return rows


def worth_it(n: int, workers: int = 4) -> dict:
    """Small tasks: planning and merging cost more than they save (the ADR: ≥ 10 items)."""
    one = n * 2.0
    many = orchestrate(min(workers, n), n)["seconds"] if n > 1 else one
    return {"items": n, "one agent (s)": one, f"{workers} workers (s)": many, "use workers?": many < one and n >= 10}


# ------------------------------------------------------------------ Agents 27 · handoffs
HANDOFF_NOTE = {"intent": "dispute.duplicate", "biller": "PowerCo", "amount_paise": 120000, "date": "2026-12-02",
                "channel": "SMS"}

FULL_HISTORY = ("Asha: " + world.ASHA + "\nFront desk: Let me look... " +
                "\n".join(f"[tool] {d}" for d in world.DEBITS) * 6 + "\n[classifier] dispute.duplicate 0.94")

AGENTS = {"front desk": ["disputes", "cards", "loans"], "disputes": ["cards", "person"],
          "cards": ["disputes", "person"], "loans": ["person"]}


def note_vs_history(later_turns: int = 5) -> dict:
    note, hist = tokens.estimate(json.dumps(HANDOFF_NOTE)), tokens.estimate(FULL_HISTORY)
    return {"note tokens": note, "full history tokens": hist,
            "saved over the next turns": (hist - note) * later_turns}


def route(case: str, max_handoffs: int | None = 3, new_info_rule: bool = True) -> list[str]:
    """Who owns the conversation, step by step. The 'card fraud worded as a dispute' case ping-pongs without the
    guardrails."""
    wants = {"duplicate bill": ["front desk", "disputes"],
             "card fraud worded as a dispute": ["front desk", "disputes", "cards", "disputes", "cards", "disputes",
                                                "cards", "disputes", "cards", "disputes", "cards"]}[case]
    path, seen = [wants[0]], {wants[0]}
    for nxt in wants[1:]:
        hops = len(path) - 1
        if max_handoffs is not None and hops >= max_handoffs:
            path.append("person (handoff limit)")
            break
        if new_info_rule and nxt in seen:
            path.append("person (no handing back without new information)")
            break
        path.append(nxt)
        seen.add(nxt)
    return path


def handoff_demo() -> dict:
    from . import understand
    c = understand.classify(world.ASHA)
    first_line = (f"Hi Asha, I'm looking at the two PowerCo payments of ₹{HANDOFF_NOTE['amount_paise'] // 100:,} "
                  f"from 2 December now.")
    return {"front desk": f"{c['intent']} {c['confidence']:.2f} → transfer_to_disputes(note)", "note": HANDOFF_NOTE,
            "disputes says": first_line, "front desk waits?": "no: Disputes now owns the conversation",
            "added": "+0.4 s, +1 model call (≈ 0.2 ¢)"}


HANDOFF_VS_ORCHESTRATION = [
    {"pattern": "handoff", "who talks to Asha after": "the specialist", "the first agent": "is done",
     "use when": "the specialist needs the user"},
    {"pattern": "orchestrator-worker", "who talks to Asha after": "the orchestrator", "the first agent":
     "waits, merges, replies", "use when": "the workers only need data"},
]


# ------------------------------------------------------------------ Agents 34 · A2A
STATES = ["submitted", "working", "input-required", "completed", "failed"]


def a2a_check(reference: str | None = "BILL-NOV-88213", slow: bool = False, timeout_s: float = 10.0) -> dict:
    """Ask PowerCo's agent over A2A. Read the card (cached), send the message, follow the task's states; past the
    timeout, carry on and mark the check 'pending biller confirmation'."""
    steps = [{"step": "read agent card (cached 24 h)", "seconds": 0.0, "detail": world.AGENT_CARD["name"]}]
    r = world.powerco_agent({"reference": reference}, slow=slow)
    steps.append({"step": "message/send: confirm duplicate", "seconds": 0.0, "detail": f"reference {reference}"})
    if r["state"] == "input-required":
        steps.append({"step": "task: input-required", "seconds": r["seconds"], "detail": r["message"]})
        steps.append({"step": "answer it (a normal state, not a failure)", "seconds": 0.3,
                      "detail": "reference BILL-NOV-88213"})
        r = world.powerco_agent({"reference": "BILL-NOV-88213"}, slow=slow)
    if r["seconds"] > timeout_s:
        steps.append({"step": f"no answer in {timeout_s:g} s", "seconds": timeout_s,
                      "detail": "dispute continues; check marked 'pending biller confirmation'"})
        outcome = "pending biller confirmation"
    else:
        steps.append({"step": "task: submitted → working → completed", "seconds": r["seconds"],
                      "detail": json.dumps(r["artifact"])[:90]})
        outcome = "confirmed" if r["artifact"]["duplicate"] else "not a duplicate"
    return {"steps": steps, "total seconds": round(sum(s["seconds"] for s in steps), 1), "outcome": outcome}


A2A_VS_MCP = [
    {"": "MCP", "connects the agent to": "tools and data it controls", "the other side": "runs a function",
     "example": "core-banking server: find_debits"},
    {"": "A2A", "connects the agent to": "another organisation's agent", "the other side":
     "keeps its own tools, data and judgement", "example": "PowerCo's billing agent confirms the duplicate"},
]


def a2a_volume(disputes_per_day: int = 30_000, need_check: float = 0.4, peak_factor: float = 2.9) -> dict:
    checks = disputes_per_day * need_check
    return {"biller checks a day": round(checks), "peak per second": round(checks / 86_400 * peak_factor, 1),
            "before A2A": "an e-mail, about 2 days", "with A2A": "1.6 s"}
