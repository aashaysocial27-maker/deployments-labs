"""The capstone: design HelpDesk for a million chat turns a day, prove it survives salary day, price it, and
write the one-page summary. The design is saved to a file the end-to-end build reads next.

    from sdlab import capstone
    s = capstone.evaluate(capstone.RECOMMENDED)
    capstone.summary(s, base=capstone.evaluate(traffic.NAIVE))
    capstone.save(s, "helpdesk_design.json")
"""
from __future__ import annotations

import json
from dataclasses import asdict, replace
from pathlib import Path

from . import prices, spend, traffic

RECOMMENDED = replace(traffic.DESIGNED, name="recommended")


def cost_per_turn(design: traffic.Design, history_after: int = 150, cache_hit_share: float = 0.15) -> float:
    """Average cost of a chat turn for this design, with the same arithmetic as Lab 7's waterfall."""
    mix = prices.MIX if design.routing else {"mid": 1.0}
    cached = prices.PROMPT["instructions"] if design.prefix_cache else 0
    fresh = prices.prompt_tokens() - cached
    if design.summarise_history:
        fresh += history_after - prices.PROMPT["history"]
    usd = sum(share * prices.turn_cost(size, fresh=fresh, cached=cached) for size, share in mix.items())
    return usd * (1 - (cache_hit_share if design.semantic_cache else 0))


def evaluate(design: traffic.Design, per_day: int = prices.TURNS_PER_DAY, seed: int = 0) -> dict:
    run = traffic.simulate(design, seed=seed)
    s = traffic.summary(run)
    a = traffic.asha(run)
    usd = cost_per_turn(design)
    return {"design": design, "name": design.name, "salary day": s, "asha": a,
            "breaker": traffic.breaker_log(run)[:3], "cost per turn": usd, "monthly": prices.monthly(usd, per_day),
            "per_day": per_day, "in flight at peak": prices.PEAK_PER_SECOND * 4,
            "triage": spend.gpu_vs_api(), "workers": spend.workers_needed()}


def summary(s: dict, base: dict | None = None, recommendation: str = "") -> str:
    d = s["design"]
    sd = s["salary day"]

    def sec(v):
        return "-" if v is None or v != v else f"{v} s"

    def vs(v):
        return f" (naive: {v})" if base else ""
    b = base["salary day"] if base else {}
    levers = ", ".join(n for n, on in [("routing", d.routing), ("prefix cache", d.prefix_cache),
                                        ("semantic cache", d.semantic_cache), ("single-flight", d.single_flight),
                                        (f"{d.deployments} deployments", True), (f"{d.timeout:g} s timeout", True),
                                        ("fallback", d.fallback), ("circuit breaker", d.breaker),
                                        ("load shedding", d.shedding), ("tenant budgets", d.fair)] if on)
    lines = [
        "# HelpDesk at a million chat turns a day",
        "",
        f"**Recommendation:** {recommendation or 'write yours in the notebook'}",
        "",
        f"**Design:** {levers}",
        "",
        "| At 09:00 on salary day, Provider A down | |",
        "|---|---|",
        f"| Customer chats answered | {sd['answered']:.1%}" + (vs(f"{b['answered']:.1%}") if base else "") + " |",
        f"| First words, median / 95th percentile | {sec(sd['first words p50 (s)'])} / {sec(sd['first words p95 (s)'])} "
        "(target: under 1 s for 95%) |",
        f"| Errors shown to customers | {sd['errors']}" + (vs(b['errors']) if base else "") + " |",
        f"| Low-priority work shed | {sd['shed (low priority)']} |",
        f"| Asha | {s['asha']['status']} via {s['asha']['provider'] or '-'}, first words in "
        f"{sec(s['asha']['first words (s)'])} |",
        "",
        "| Cost | |",
        "|---|---|",
        f"| Per chat turn | {prices.cents(s['cost per turn'])}"
        + (f" (naive: {prices.cents(base['cost per turn'])})" if base else "") + " |",
        f"| A month at {s['per_day']:,} turns a day | ${s['monthly']:,.0f} |",
        f"| Triage model | own GPUs ${s['triage']['own GPUs a month']:,} vs API ${s['triage']['API a month']:,} a "
        "month |",
        f"| Background workers | {s['workers']['workers (with headroom)']} |",
        "",
        "**Risks and what we do about them**",
        "- A provider fails or slows down: timeouts, a circuit breaker and a second provider; in-house model last.",
        "- A tenant floods the platform: per-tenant token budgets and fair queuing.",
        "- Cache serves a wrong answer: personal questions never cached; names and numbers must match.",
        "- The bill grows with traffic: routing, caching and batch jobs; cost per turn on the dashboard.",
        "",
        "<sub>Simulated with the decks' illustrative numbers, not production measurements. Measure your own "
        "traffic, latencies and prices before deciding.</sub>",
    ]
    return "\n".join(lines)


def save(s: dict, path: str | Path = "helpdesk_design.json") -> Path:
    """The design for the end-to-end build: every lever, and the numbers it was chosen on."""
    out = {"track": "AI System Design", "design": asdict(s["design"]), "cost per turn (USD)": s["cost per turn"],
           "monthly (USD)": s["monthly"], "salary day": s["salary day"]}
    p = Path(path)
    p.write_text(json.dumps(out, indent=2, default=str), encoding="utf-8")
    return p
