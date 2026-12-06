"""Step 2 · Gateway & route: an LLM gateway (SD 16), model routing (SD 2), and RAG vs fine-tuning (SD 12).

    from sdlab import gateway
    gw = gateway.Gateway()
    gw.call("helpdesk-chat", "When does the Andheri branch open?", api_key="key-retail-app")
    gateway.evaluate_routing()          # quality and cost: all small, all mid, all reasoning, routed

The gateway is real: with keys, calls go to the providers through llmlab (the same keys and spending cap as the
earlier tracks); without keys, the offline demo answers.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field

from llmlab import providers

from . import edge, prices

# alias -> the targets to try, in order: (provider label, llmlab model key, size for pricing)
ALIASES = {
    "helpdesk-chat": [("Provider A", "sonnet", "mid"), ("Provider B", "gpt-large", "mid")],
    "helpdesk-small": [("Small API", "haiku", "small"), ("Small API B", "gpt-small", "small")],
    "helpdesk-reasoning": [("Reasoning API", "opus", "reasoning")],
}
SIZE_ALIAS = {"small": "helpdesk-small", "mid": "helpdesk-chat", "reasoning": "helpdesk-reasoning"}


@dataclass
class Gateway:
    """One front door: alias -> provider, the tenant from the API key, a daily token budget per tenant, a log of
    every call, and failover to the next target when one fails."""
    aliases: dict = field(default_factory=lambda: {k: list(v) for k, v in ALIASES.items()})
    budgets: dict = field(default_factory=lambda: {"retail": 3_000_000_000, "business": 1_500_000_000,
                                                   "examplecard": 500_000_000})
    used: dict = field(default_factory=dict)
    down: set = field(default_factory=set)            # provider labels to treat as failing (for practice)
    log: list = field(default_factory=list)
    session: dict | None = None

    def call(self, alias: str, message: str, api_key: str = "key-retail-app", system: str = "",
             documents=None, max_tokens: int = 300) -> dict:
        tenant = edge.tag({}, api_key)["tenant"]
        if tenant == "unknown":
            return self._log(alias, tenant, "-", "-", "rejected: unknown API key", None)
        if alias not in self.aliases:
            return self._log(alias, tenant, "-", "-", f"rejected: no model called '{alias}'", None)
        if self.used.get(tenant, 0) >= self.budgets.get(tenant, 0):
            return self._log(alias, tenant, "-", "-", "rejected: tenant over its daily token budget", None)
        req = providers.Request(user=message, system=system, documents=documents or [], max_tokens=max_tokens)
        for label, model, size in self.aliases[alias]:
            t0 = time.time()
            if label in self.down:
                self._log(alias, tenant, label, model, "failed (marked down): trying the next", None,
                          time.time() - t0)
                continue
            r = providers.run(model, req, self.session)
            self.used[tenant] = self.used.get(tenant, 0) + r.input_tokens + r.output_tokens
            return self._log(alias, tenant, label, model, "ok", r, r.latency_s)
        return self._log(alias, tenant, "-", "-", "every target failed", None)

    def _log(self, alias, tenant, label, model, status, r, seconds=0.0) -> dict:
        row = {"tenant": tenant, "asked for": alias, "sent to": label, "model": model, "status": status,
               "answered by": r.provider if r else "-", "tokens": (r.input_tokens + r.output_tokens) if r else 0,
               "cost": r.cost_usd if r else 0.0, "seconds": round(seconds, 2),
               "answer": (r.text[:160] if r else "")}
        self.log.append(row)
        return row


# ------------------------------------------------------------------ SD 2 · routing
MONEY = re.compile(r"charg|twice|duplicate|refund|revers|fee|cost|rate|interest|dispute|fraud|scam|loan|"
                   r"overdraft|swift|complain|penalt|paid", re.I)
HARD = re.compile(r"\bcompare\b|\bwhich (?:policies|of)\b|\bexplain why\b|\bplan\b", re.I)


def route(question: str, history=None) -> str:
    """A rule router (a small classifier in production): money and multi-part questions to the mid model,
    comparisons across many documents to the reasoning model, the rest to the small model."""
    if HARD.search(question):
        return "reasoning"
    if MONEY.search(question) or history or question.count("?") > 1 or " or " in question.lower():
        return "mid"
    return "small"


SIZE_MODEL = {"small": "haiku", "mid": "sonnet", "reasoning": "opus"}


def evaluate_routing(router=route, items=None) -> list[dict]:
    """Answer ExampleBank's 40 test questions (RAG track) four ways: all small, all mid, all reasoning, routed.

    Answers come from the RAG pipeline with each model (offline without keys). Cost uses the decks' prices.
    """
    from raglab import measure, pipeline
    items = items or measure.GOLDEN
    pipes = {s: pipeline.Pipeline(pipeline.Config(**{**pipeline.TUNED.__dict__, "model": m}))
             for s, m in SIZE_MODEL.items()}
    right = {s: [] for s in SIZE_MODEL}
    for it in items:
        for s, p in pipes.items():
            o = p.ask(it["question"], it["history"])
            right[s].append(it["answer"] is None or it["answer"].lower() in o["answer"].lower())
    routed = [router(it["question"], it["history"]) for it in items]
    rows = []
    for name, sizes in [("all small", ["small"] * len(items)), ("all mid", ["mid"] * len(items)),
                        ("all reasoning", ["reasoning"] * len(items)), ("routed", routed)]:
        ok = sum(right[s][i] for i, s in enumerate(sizes))
        cost = sum(prices.turn_cost(s, fresh=1840, cached=3000) for s in sizes) / len(items)
        mix = {s: sizes.count(s) for s in SIZE_MODEL}
        rows.append({"design": name, "right": ok, "of": len(items), "cost per answer": cost,
                     "a month at 1M a day": prices.monthly(cost),
                     "mix (small/mid/reasoning)": f"{mix['small']}/{mix['mid']}/{mix['reasoning']}"})
    return rows


def routing_table(router=route, items=None) -> list[dict]:
    from raglab import measure
    return [{"question": it["question"], "kind": it["kind"], "routed to": router(it["question"], it["history"])}
            for it in (items or measure.GOLDEN)]


# ------------------------------------------------------------------ SD 12 · RAG vs fine-tuning
def rag_vs_finetune(changes_per_month: int = 4) -> list[dict]:
    """POL-12 changed on 1 September: duplicate bill payments now reversed in 5 working days, not 7.

    A model fine-tuned in August learned v6; RAG reads whatever version is active today.
    """
    from raglab import pipeline
    q = "How long does it take to reverse a duplicate bill payment?"
    rag = pipeline.Pipeline(pipeline.TUNED).ask(q)
    return [
        {"approach": "RAG (look it up)", "answer on 2 September": rag["answer"],
         "time to update": "minutes: re-index the changed document", "cost to update": "a few cents of embeddings",
         "shows its source": "yes, POL-12 v7 §3", f"stale days a month ({changes_per_month} changes)": 0},
        {"approach": "Fine-tuned in August", "answer on 2 September":
            "Duplicate bill payments are reversed within 7 working days of your report.",
         "time to update": "days: collect examples, train, test, deploy", "cost to update": "a training run each time",
         "shows its source": "no: it's in the weights", f"stale days a month ({changes_per_month} changes)":
            min(30, changes_per_month * 5)},
        {"approach": "Both: RAG for facts, a small fine-tune for tone", "answer on 2 September": rag["answer"],
         "time to update": "facts in minutes; tone rarely changes", "cost to update": "as RAG",
         "shows its source": "yes", f"stale days a month ({changes_per_month} changes)": 0},
    ]
