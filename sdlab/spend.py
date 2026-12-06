"""Step 7 · Scale & spend: async job pipelines (SD 10), batch inference (SD 27), GPU vs API cost (SD 26) and cost
optimization (SD 13).

    from sdlab import spend
    spend.jobs(asynchronous=True)          # what Asha waits for, and how many disputes get opened
    spend.batch()                          # 200,000 summaries tonight: now or as a batch
    spend.gpu_vs_api()                     # the triage model: rent per token or run it yourself
    spend.waterfall()                      # 1.65¢ a turn down to ..., one lever at a time
"""
from __future__ import annotations

from . import prices

JOBS = [("open dispute DR-4471", 0.7), ("write a summary for staff", 2.0), ("send the SMS", 2.0)]


def jobs(asynchronous: bool = True, idempotent: bool = True, crash: bool = True) -> dict:
    """After answering Asha, three things must happen. In line, she waits for all of them. In a queue, she gets her
    reply at once and workers do the rest, retrying on failure.

    `crash`: the worker crashes right after opening the dispute, before marking the job done, so the job is retried.
    With an idempotency key (one per customer and transaction) the retry finds the dispute already open.
    """
    reply_at = 4.0                                       # her answer, streamed (Lab 5)
    log, disputes, t = [], set(), reply_at
    attempts = [("open dispute DR-4471", 1)] + ([("open dispute DR-4471", 2)] if crash else [])
    plan = attempts + [(n, 1) for n, _ in JOBS[1:]]
    for name, attempt in plan:
        secs = dict(JOBS)[name]
        t += secs
        if name.startswith("open dispute"):
            key = "asha:T-5532" if idempotent else f"attempt-{attempt}"
            new = key not in disputes
            disputes.add(key)
            note = ("created" if new else "already exists: nothing done (idempotency key)") + (
                ": then the worker crashed, so the job is retried" if crash and attempt == 1 else "")
        else:
            note = "done"
        log.append({"t (s)": round(t, 1), "job": name, "attempt": attempt, "result": note})
    total = t
    return {"Asha sees her reply at (s)": reply_at if asynchronous else round(total, 1),
            "all jobs done at (s)": round(total, 1), "disputes opened": len(disputes), "log": log,
            "mode": "queue (async)" if asynchronous else "in line (sync)"}


def workers_needed(per_day: int = 300_000, seconds_each: float = 1.5, peak_factor: float = 3.0,
                   headroom: float = 2.0) -> dict:
    """Little's law: jobs in progress = arrival rate × time each. Size for the peak, with headroom."""
    rate = per_day / 86_400 * peak_factor
    busy = rate * seconds_each
    return {"jobs a second at peak": round(rate, 1), "in progress at once": round(busy, 1),
            "workers (with headroom)": max(1, round(busy * headroom + 0.499))}


def batch(n: int = 200_000, input_tokens: int = 3000, output_tokens: int = 150, size: str = "small") -> list[dict]:
    """Tonight's 200,000 conversation summaries for quality review: one call at a time, or a batch job."""
    one = prices.turn_cost(size, fresh=input_tokens, cached=0, out=output_tokens)
    return [{"how": "one call each, now", "cost": round(one * n, 2), "ready": "as fast as rate limits allow",
             "uses peak capacity?": "yes: competes with customers"},
            {"how": "batch job (50% off)", "cost": round(one * n * prices.BATCH, 2), "ready": "within 24 h, usually "
             "by morning", "uses peak capacity?": "no"},
            {"how": "on our own triage GPUs, 01:00-05:00", "cost": 0.0, "ready": "by 05:00",
             "uses peak capacity?": "no: the GPUs are idle at night (already paid for)"}]


def gpu_vs_api(per_day: int = 1_000_000, input_tokens: int = 700, output_tokens: int = 10, size: str = "small",
               gpus: int = 2, gpu_hour: float = prices.GPU_HOUR) -> dict:
    """HelpDesk's triage model (one classification per message): pay per token, or rent GPUs by the hour."""
    api = prices.turn_cost(size, fresh=input_tokens, cached=0, out=output_tokens) * per_day * 30
    own = gpus * gpu_hour * 24 * 30
    per_msg_api = api / (per_day * 30)
    breakeven = own / per_msg_api / 30
    return {"API a month": round(api), "own GPUs a month": round(own), "cheaper": "own GPUs" if own < api else "API",
            "break-even (messages a day)": round(breakeven),
            "but remember": "own GPUs need people, monitoring and a fallback (SD 15); the API scales to zero"}


def gpu_api_curve(volumes=(100_000, 250_000, 500_000, 1_000_000, 2_000_000), **kw) -> list[dict]:
    return [{"messages a day": v} | {k: r[k] for k in ("API a month", "own GPUs a month", "cheaper")}
            for v in volumes for r in [gpu_vs_api(v, **kw)]]


def _avg(mix: dict, fresh: int, cached: int) -> float:
    return sum(share * prices.turn_cost(size, fresh=fresh, cached=cached) for size, share in mix.items())


def waterfall(cache_hit_share: float = 0.15, history_after: int = 150) -> list[dict]:
    """Average cost of a chat turn, adding one lever at a time (SD 13). The decks: 1.65¢ down to 0.70¢."""
    full = prices.prompt_tokens()
    hist = prices.PROMPT["history"]
    steps = [
        ("everything to the mid model, nothing cached", {"mid": 1.0}, full, 0, 0.0, "LLM 12"),
        ("+ routing: small / mid / reasoning (SD 2)", prices.MIX, full, 0, 0.0, "LLM 16"),
        ("+ prefix caching: 3,000 instruction tokens (SD 18)", prices.MIX, full - 3000, 3000, 0.0, "LLM 10"),
        ("+ shorter prompts: old turns as a summary (SD 6)", prices.MIX, full - 3000 - hist + history_after, 3000,
         0.0, "LLM 4"),
        ("+ semantic cache for repeated questions (SD 17)", prices.MIX, full - 3000 - hist + history_after, 3000,
         cache_hit_share, "RAG 4"),
    ]
    rows, prev = [], None
    for name, mix, fresh, cached, hits, ref in steps:
        usd = _avg(mix, fresh, cached) * (1 - hits)
        rows.append({"lever": name, "cost per turn": prices.cents(usd),
                     "saved": "" if prev is None else prices.cents(prev - usd),
                     "a month at 1M turns a day": round(prices.monthly(usd)), "builds on": ref})
        prev = usd
    return rows
