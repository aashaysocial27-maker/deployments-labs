"""The decks' illustrative, vendor-neutral prices and HelpDesk's numbers at scale.

Real model prices for real calls are in llmlab.models (they change: check each provider's pricing page). The system
design labs use these round numbers so every result can be checked with a calculator, as in the decks.
"""
from __future__ import annotations

# model size: (USD per million input tokens, per million output tokens)
PRICES = {"small": (0.25, 1.25), "mid": (3.0, 15.0), "reasoning": (15.0, 75.0), "in-house": (0.05, 0.40)}   # own GPUs: rent spread over the tokens they make
CACHE_READ = 0.1          # cached input tokens cost 10% of the input price
CACHE_WRITE = 1.25        # writing the cache costs 25% more, once
BATCH = 0.5               # batch jobs cost half

# HelpDesk at scale (the Advanced deck's assumptions)
TURNS_PER_DAY = 1_000_000
PEAK_PER_SECOND = 35                                   # 09:00 on salary day, 3x the average
PROMPT = {"instructions": 3000, "history": 1200, "policy": 600, "question": 40}   # 4,840 input tokens
OUTPUT = {"small": 130, "mid": 130, "reasoning": 500, "in-house": 130}
MIX = {"small": 0.70, "mid": 0.25, "reasoning": 0.05}  # the routing mix
TENANTS = {"retail": 0.60, "business": 0.30, "examplecard": 0.10}
GPU_HOUR = 2.10                                        # one rented GPU, USD an hour (illustrative)


def prompt_tokens(parts: dict | None = None) -> int:
    return sum((parts or PROMPT).values())


def turn_cost(size: str = "mid", fresh: int | None = None, cached: int = 0, out: int | None = None,
              batch: bool = False) -> float:
    """USD for one model call: fresh input at the full price, cached input at 10%, output at the output price."""
    p_in, p_out = PRICES[size]
    fresh = prompt_tokens() - cached if fresh is None else fresh
    out = OUTPUT[size] if out is None else out
    usd = (fresh * p_in + cached * p_in * CACHE_READ + out * p_out) / 1e6
    return usd * (BATCH if batch else 1)


def cents(usd: float) -> str:
    return f"{usd * 100:.2f}¢"


def monthly(usd_per_turn: float, per_day: int = TURNS_PER_DAY) -> float:
    return usd_per_turn * per_day * 30
