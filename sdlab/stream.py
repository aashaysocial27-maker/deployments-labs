"""Step 5 · Stream back: streaming responses (SD 17) and time to first token (SD 18).

    from sdlab import stream
    stream.ttft_budget()                 # Asha's 0.6 s, stage by stage
    stream.queue_curve()                 # how the queue grows as the provider gets busy
    stream.simulated()                   # a reply streamed vs all at once
    stream.real("haiku")                 # with a Claude key: a real streamed reply, timed
"""
from __future__ import annotations

import time

from . import prices

SERVICE_S = 0.065                 # how long the provider spends per request slot, for the queue (illustrative)


def queue_wait(utilisation: float, service: float = SERVICE_S) -> float:
    """The average wait in a queue (M/M/1): service × ρ / (1 − ρ). It explodes as ρ approaches 1."""
    if utilisation >= 1:
        return float("inf")
    return service * utilisation / (1 - utilisation)


def ttft_budget(utilisation: float = 0.8, fresh: int = 1840, cached: int = 3000, network: float = 0.05,
                gateway: float = 0.02, lookup: float = 0.15, prefill_tps: float = 15_000) -> list[dict]:
    """Asha's time to first token, stage by stage (the Advanced deck: 0.6 s at peak with Provider B)."""
    rows = [("network (edge, TLS)", network, "SD 1, SD 2"), ("gateway: key, budget, route", gateway, "SD 4, 7, 5"),
            ("policy lookup (RAG)", lookup, "RAG track"),
            ("queue at the provider", queue_wait(utilisation), "SD 12, SD 19"),
            ("read the prompt (prefill)", fresh / prefill_tps, f"{fresh:,} fresh tokens; {cached:,} cached (SD 9)")]
    out = [{"stage": s, "seconds": round(v, 3), "concepts": c} for s, v, c in rows]
    out.append({"stage": "= first token (total)", "seconds": round(sum(v for _, v, _ in rows), 2), "concepts": "SD 18"})
    return out


def ttft(utilisation: float = 0.8, **kw) -> float:
    return ttft_budget(utilisation, **kw)[-1]["seconds"]


def queue_curve(points=(0.3, 0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 0.98)) -> list[dict]:
    return [{"provider busy (ρ)": p, "queue (s)": round(queue_wait(p), 3), "time to first token (s)": ttft(p)}
            for p in points]


def simulated(reply: str = "Sorry about that, Asha. Duplicate bill payments are reversed within 5 working days "
              "[POL-12 §3]. I've opened request DR-4471 and you'll get an SMS when it's done.",
              first: float = 0.6, tokens_per_s: float = 38, tokens: int = 130) -> list[dict]:
    """When Asha sees what: streamed word by word from 0.6 s, or nothing until the whole reply is ready."""
    words = reply.split()
    per_word = tokens / len(words) / tokens_per_s
    done = first + tokens / tokens_per_s
    rows = []
    for t in (0.3, 0.6, 1.0, 2.0, 3.0, round(done, 1)):
        shown = 0 if t < first else min(len(words), int((t - first) / per_word) + 1)
        rows.append({"time (s)": t, "streamed: Asha sees": " ".join(words[:shown]) or "(waiting)",
                     "not streamed: Asha sees": reply if t >= done else "(spinning wheel)"})
    return rows


def real(model: str = "haiku", message: str = "I was charged twice for my electricity bill. Can I get a refund?",
         session: dict | None = None, max_tokens: int = 200) -> dict:
    """With a Claude key: stream a real reply and time the first token and the last. Counts towards the spending
    cap like every real call in the course. Without a key, says so and returns None values."""
    from llmlab import keys, models, providers
    card = models.get(model)
    api_key = keys.get("anthropic", session) if card.provider == "claude" else None
    if not api_key:
        return {"model": card.label, "streamed": False, "note": "no Claude key: see stream.simulated() instead",
                "first token (s)": None, "whole reply (s)": None, "text": ""}
    if providers.SPEND["usd"] >= providers.budget():
        return {"model": card.label, "streamed": False, "note": "spending cap reached",
                "first token (s)": None, "whole reply (s)": None, "text": ""}
    import anthropic
    client = anthropic.Anthropic(api_key=api_key)
    t0, first, chunks = time.time(), None, []
    with client.messages.stream(model=providers.model_id_for(card, session), max_tokens=max_tokens,
                                messages=[{"role": "user", "content": message}]) as s:
        for text in s.text_stream:
            if first is None and text:
                first = time.time() - t0
            chunks.append((round(time.time() - t0, 2), text))
        final = s.get_final_message()
    total = time.time() - t0
    cost = card.price(final.usage.input_tokens, final.usage.output_tokens)
    providers.SPEND["usd"] += cost
    providers.SPEND["calls"] += 1
    return {"model": card.label, "streamed": True, "first token (s)": round(first or total, 2),
            "whole reply (s)": round(total, 2), "output tokens": final.usage.output_tokens,
            "cost": f"${cost:.5f}", "text": "".join(t for _, t in chunks), "pieces": chunks[:12]}


def perceived(first: float, total: float) -> dict:
    return {"streamed: waits before reading": f"{first:.1f} s", "not streamed: waits before reading": f"{total:.1f} s",
            "saved": f"{total - first:.1f} s"}


USD_PER_TURN = prices.turn_cost("mid", fresh=1840, cached=3000)
