"""Lab 0 · From RAG to production: the RAG capstone's pipeline, now at a million chat turns a day.

    from sdlab import bridge
    bridge.from_rag()              # what the RAG track measured per answer, and what that means at scale
    bridge.salary_day()            # 09:00 on salary day: a naive app vs a designed system
    bridge.asha_trace()            # Asha's request through every step, with the concepts behind each number
"""
from __future__ import annotations

from . import prices, traffic

ASHA = "I was charged twice for my electricity bill. Can I get a refund?"
STORY = ("In the RAG track, HelpDesk learned to find the right policy and cite it. Now it has to do that for a "
         "million chat turns a day, and at 09:00 on salary day, the busiest minute of the month, Provider A stops "
         "answering.")


def in_flight(per_second: float, seconds: float) -> float:
    """Little's law: requests in progress = arrivals per second × seconds each."""
    return per_second * seconds


def from_rag(per_day: int = prices.TURNS_PER_DAY) -> list[dict]:
    """The RAG capstone's tuned pipeline, measured per answer, multiplied out."""
    from raglab import pipeline
    p = pipeline.Pipeline(pipeline.TUNED)
    ctx = p.context_tokens()
    usd = prices.turn_cost("mid", fresh=prices.prompt_tokens(), cached=0)
    return [
        {"question": "What did the RAG track give us?", "answer": f"the right policy chunks, about {ctx:.0f} tokens "
         "of them per question, with citations", "from": "RAG capstone"},
        {"question": "How many questions?", "answer": f"{per_day:,} chat turns a day; {prices.PEAK_PER_SECOND} a "
         "second at 09:00 on salary day (3× the average)", "from": "SD decks"},
        {"question": "How many at once?", "answer": f"{in_flight(prices.PEAK_PER_SECOND, 4):.0f} replies being "
         "written at the peak (35 a second × about 4 s each)", "from": "Little's law"},
        {"question": "What would it cost as built?", "answer": f"{prices.cents(usd)} a turn on the mid model: about "
         f"${prices.monthly(usd, per_day):,.0f} a month", "from": "LLM 13"},
        {"question": "What can go wrong?", "answer": "rate limits, a provider that hangs, a slow first word, a "
         "noisy tenant, a surprise bill", "from": "this track"},
    ]


def salary_day(seed: int = 0) -> dict:
    naive, designed = traffic.simulate(traffic.NAIVE, seed=seed), traffic.simulate(traffic.DESIGNED, seed=seed)
    return {"summary": [traffic.summary(naive), traffic.summary(designed)],
            "timeline": {"naive": traffic.timeline(naive), "designed": traffic.timeline(designed)},
            "asha": {"naive": traffic.asha(naive), "designed": traffic.asha(designed)}}


def asha_trace() -> list[dict]:
    """Asha's turn at 09:01, stage by stage (the Advanced deck's capstone), with the concepts behind each number
    and the earlier concepts they build on."""
    return [
        {"stage": "edge + network", "what happens": "chat screen from the Mumbai edge; request to the least-busy "
         "gateway", "time": "50 ms", "SD": "14, 1", "earlier": ""},
        {"stage": "gateway", "what happens": "API key → tenant retail; budget checked; routed to the mid model",
         "time": "20 ms", "SD": "16, 11, 5, 2", "earlier": "LLM 11, LLM 1, RAG 15"},
        {"stage": "policy lookup", "what happens": "POL-12 v7 §3 found and filtered (active, customer-facing)",
         "time": "150 ms", "SD": "12", "earlier": "RAG 14, RAG 15, RAG 16"},
        {"stage": "cache", "what happens": "personal question: never from the semantic cache; 3,000-token "
         "instructions from the prefix cache", "time": "-", "SD": "17, 18", "earlier": "LLM 17, LLM 18"},
        {"stage": "survive failure", "what happens": "Provider A's breaker is open: straight to Provider B",
         "time": "0 ms", "SD": "9, 15, 8, 7", "earlier": "LLM 1"},
        {"stage": "queue + read prompt", "what happens": "B is 80% busy: 260 ms queue; 1,840 fresh tokens read",
         "time": "380 ms", "SD": "21, 4", "earlier": "LLM 16"},
        {"stage": "first words", "what happens": "streamed: 'Sorry about that, Asha...'", "time": "0.6 s",
         "SD": "3, 4", "earlier": "LLM 14"},
        {"stage": "after the reply", "what happens": "dispute DR-4471 and the SMS queued; summary in tonight's batch",
         "time": "-", "SD": "10, 27", "earlier": "RAG 17"},
        {"stage": "cost", "what happens": "0.84¢ (mid model, prefix cached)", "time": "", "SD": "13, 18",
         "earlier": "LLM 13"},
    ]
