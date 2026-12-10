"""Step 4 · Cloud: infrastructure as code (15), high availability (16), serverless (17)."""
from __future__ import annotations

import math

# ------------------------------------------------------------------ 9 · IaC: stacks, plans, policy
STACKS = {"network": 22, "cluster": 34, "data": 18, "app-infra": 41, "ml": 37, "observability": 28}


def blast_radius(stacks: dict = STACKS) -> dict:
    """One state file vs one per stack: how much a plan must read, and what a bad apply can touch."""
    total = sum(stacks.values())
    return {"resources": total, "one state: plan (s)": 40, "per stack: plan (s)": 8,
            "worst case, one state": total, "worst case, per stack": max(stacks.values())}


def cost_diff(change: str = "GPU pool 2 → 4", nodes_added: int = 2, per_hour: float = 1.00) -> dict:
    return {"change": change, "+$ a month": round(nodes_added * per_hour * 730)}


POLICY_140 = {"passed": 118, "warned": 15, "denied": 7}


def plan_policy(plan: dict) -> list[str]:
    """conftest-style rules on the plan JSON."""
    out = []
    for r in plan.get("delete", []):
        if r.startswith("aws_db_instance") or r.startswith("aws_s3_bucket"):
            out.append(f"deny: plan destroys {r} (use a moved block, or remove deletion protection by review)")
    for r in plan.get("create", []):
        if r.endswith("0.0.0.0/0"):
            out.append(f"deny: {r} opens a port to the internet")
    if plan.get("monthly_delta", 0) > 1_000:
        out.append(f"warn: +${plan['monthly_delta']:,} a month needs a cost owner's approval")
    return out or ["pass"]


# ------------------------------------------------------------------ 7 · HA: series, parallel, fallbacks
def parallel(a: float, n: int) -> float:
    """n independent copies, any one is enough."""
    return 1 - (1 - a) ** n


def end_to_end(parts: list) -> float:
    """parts: availabilities, or (availability, copies) for redundant groups; all are needed (series)."""
    out = 1.0
    for p in parts:
        out *= parallel(*p) if isinstance(p, tuple) else p
    return round(out, 4)


PARTS = [("zones (3, each 0.995)", (0.995, 3)), ("Postgres (multi-AZ)", 0.9995), ("LLM API", 0.999),
         ("load balancer", 0.9999)]


def availability(fallback: bool = False) -> dict:
    llm = 1 - (1 - 0.999) * 0.4 if fallback else 0.999       # the fallback answers 60 % of LLM-outage requests
    parts = [(0.995, 3), 0.9995, llm, 0.9999]
    a = end_to_end(parts)
    return {"availability": a, "downtime a month (min)": round((1 - a) * 30 * 24 * 60),
            "LLM's share (min)": round((1 - llm) * 43_200), "Postgres's share (min)": round(0.0005 * 43_200)}


# ------------------------------------------------------------------ 17 · Serverless: concurrency and idempotency
def concurrency(rate: float, seconds: float) -> float:
    """Little's law: requests in flight = arrival rate × time each takes."""
    return round(rate * seconds, 1)


def serverless_cost() -> dict:
    return {"functions $ a day": 7.50, "always-on container $ a day": 2.40,
            "break-even": "functions win below ≈ 30 % busy; this load is steady, so the queue worker is a container"}


class Ledger:
    """Idempotent handler: a conditional write on the event ID, so a retried event does nothing twice."""

    def __init__(self):
        self.seen, self.refunds = set(), []

    def handle(self, event_id: str, amount: int) -> str:
        if event_id in self.seen:              # put_item(ConditionExpression='attribute_not_exists(id)')
            return "duplicate: skipped"
        self.seen.add(event_id)
        self.refunds.append(amount)
        return "processed"


def retries(attempts: int = 3) -> dict:
    naive, safe = [], Ledger()
    for _ in range(attempts):
        naive.append(2_340)
        safe.handle("evt-DR-4471", 2_340)
    return {"without idempotency (₹ refunded)": sum(naive), "with a conditional write (₹ refunded)": sum(safe.refunds)}
