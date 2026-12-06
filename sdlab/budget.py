"""Step 3 · Budget & cache: token budgets (SD 5), context window management (SD 6), prefix caching (SD 18),
semantic caching (SD 17) and single-flight locks (SD 20).

    from sdlab import budget
    budget.assemble("summary")                 # Asha's prompt, part by part, against the 8,000-token budget
    budget.prefix_order()                       # stable part first, or not: what the cache saves
    budget.SemanticCache().evaluate(0.9)        # hits, and wrong answers served from cache
    budget.single_flight(300)                   # 300 identical questions in one second
"""
from __future__ import annotations

import re

from llmlab import tokens

from . import prices

REQUEST_LIMIT = {"input": 8000, "output": 400}

INSTRUCTIONS = ("You are ExampleBank's HelpDesk assistant. Answer only from the policy text provided and cite "
                "the source ID after every claim, like [pol-12-v7-s3]. If the policies don't say, say you don't "
                "know and suggest calling 1800 555 0123. Never ask for a full card number, PIN or OTP. ")


def yesterday(turns: int = 25) -> list[str]:
    """Asha's 25 turns yesterday about card limits (made up, as everything here)."""
    lines = []
    for i in range(turns):
        lines.append(f"Asha: What is the daily limit for card payments abroad, and can I raise it for my trip, "
                     f"question {i + 1}?" if i % 2 == 0 else
                     f"HelpDesk: Your card's international daily limit is ₹50,000; you can raise it to ₹2,00,000 "
                     f"in the app under Cards > Limits for up to 30 days [faq-21-v1-s2]. (turn {i + 1})")
    return lines


SUMMARY = ("Earlier (2 Dec): Asha asked about card limits abroad for a trip; told the limit is ₹50,000 a day and "
           "can be raised in the app for up to 30 days [faq-21-v1-s2].")


def _policy(question: str, k: int = 2) -> list[str]:
    from raglab import pipeline
    hits, _ = pipeline.Pipeline(pipeline.TUNED).search(question, k=k)
    return [h.chunk.search_text for h in hits]


def assemble(strategy: str = "summary", question: str = "I was charged twice for my electricity bill. Can I get "
             "a refund?", instructions_tokens: int = 3000, limit: int = REQUEST_LIMIT["input"]) -> dict:
    """Build Asha's prompt. Strategies: everything (all 25 old turns, whole policy), last 4 turns, summary
    (a 150-token summary of old turns and the 2 policy sections that answer)."""
    old = yesterday()
    if strategy == "everything":
        history, policy = "\n".join(old * 6), _policy(question, k=8)
    elif strategy == "last 4 turns":
        history, policy = "\n".join(old[-4:]), _policy(question, k=2)
    else:
        history, policy = SUMMARY, _policy(question, k=2)
    parts = {"instructions (fixed)": instructions_tokens, "history": tokens.estimate(history),
             "policy text": sum(tokens.estimate(p) for p in policy), "question": tokens.estimate(question)}
    total = sum(parts.values())
    return {"strategy": strategy, "parts": parts, "input tokens": total, "limit": limit, "fits": total <= limit,
            "cost (mid model)": prices.turn_cost("mid", fresh=total - instructions_tokens, cached=instructions_tokens)}


def fits_budget(parts: dict, limit: int = REQUEST_LIMIT["input"]) -> bool:
    return sum(parts.values()) <= limit


def tenant_day(per_day_tokens: float, quota: float) -> dict:
    """How much of a tenant's daily quota is used, and what happens near the limit."""
    share = per_day_tokens / quota
    action = ("fine" if share < 0.8 else "warn the tenant's owner" if share < 1 else
              "slow down or refuse that tenant's non-urgent work")
    return {"used": f"{share:.0%}", "action": action}


# ------------------------------------------------------------------ SD 18 · prefix caching
def prefix_order(per_day: int = 250_000) -> list[dict]:
    """The same 4,840 tokens in two orders. The cache only reuses an identical start of the prompt."""
    rows = []
    for name, cached, note in [
            ("stable first: instructions, then the chat, then the question", 3000,
             "the 3,000-token instructions are identical for every customer: read once, reused"),
            ("customer's name and the time first, then the instructions", 0,
             "the first tokens differ for every request, so nothing after them can be reused"),
            ("no caching", 0, "every token read and paid in full")]:
        usd = prices.turn_cost("mid", fresh=prices.prompt_tokens() - cached, cached=cached)
        prefill = (prices.prompt_tokens() - cached) / 15_000
        rows.append({"order": name, "cached tokens": cached, "cost per turn": prices.cents(usd),
                     "a month (mid-model turns)": round(usd * per_day * 30),
                     "reading the prompt (s)": round(prefill, 2), "why": note})
    return rows


def long_instructions() -> str:
    """About 3,000 tokens of fixed instructions and policy excerpts: long enough for Claude's prompt cache."""
    from raglab.corpus_data import DOCS, clean_text
    text = INSTRUCTIONS + "\n\nReference policies:\n"
    for d in DOCS:
        if d["status"] == "active" and d["audience"] == "customer":
            text += f"\n## {d['id']} {d['title']}\n{clean_text(d)}\n"
        if tokens.estimate(text) > 4200:
            break
    while tokens.estimate(text) < 4200:            # Claude caches prompts above a minimum length
        text += "\nStyle: be brief and kind; one idea per sentence; cite every claim; no internal notes. "
    return text


def real_prefix_demo(model: str = "haiku", session=None) -> list[dict]:
    """With a Claude key: the same long instructions twice; the second call reads them from the cache."""
    from llmlab import providers
    system = long_instructions()
    rows = []
    for q in ("When does the Andheri branch open?", "I was charged twice for my electricity bill."):
        r = providers.run(model, providers.Request(user=q, system=system, cache=True, max_tokens=150), session)
        rows.append({"question": q, "answered by": r.provider, "input tokens": r.input_tokens,
                     "read from cache": r.cached_tokens, "written to cache": r.cache_write_tokens,
                     "seconds": round(r.latency_s, 2), "cost": f"${r.cost_usd:.5f}"})
    return rows


# ------------------------------------------------------------------ SD 17 · semantic caching
# (question, answer group). Same group = same answer. Near misses share words but not the answer.
QUESTIONS = [
    ("When does the Andheri branch open?", "andheri-open"), ("Andheri branch timings?", "andheri-open"),
    ("what time does andheri branch open", "andheri-open"), ("When does the Andheri branch close?", "andheri-close"),
    ("When does the Bandra branch open?", "bandra-open"),
    ("How do I block my card?", "block-card"), ("I lost my card, how to block it", "block-card"),
    ("How do I unblock my card?", "unblock-card"),
    ("What is the interest rate on the saver account?", "saver-rate"),
    ("saver account interest rate?", "saver-rate"), ("What is the interest rate on a fixed deposit?", "fd-rate"),
    ("Is reporting a duplicate payment free?", "report-free"), ("Do I pay to report a double payment?", "report-free"),
    ("Has my salary been credited yet?", "personal"), ("I was charged twice for my electricity bill", "personal"),
]
PERSONAL = re.compile(r"\b(my|me|i)\b.*\b(salary|charged|account|balance|payment|refund|transaction)", re.I)


def names(q: str) -> set:
    """The words that must match exactly for two questions to share an answer: places, products, open/close,
    and any number."""
    from raglab import text as T
    return {w for w in T.tokens(q) if w in NAMES or any(ch.isdigit() for ch in w)}


NAMES = {"andheri", "bandra", "saver", "deposit", "fixed", "unblock", "block", "close"}


class SemanticCache:
    """Look questions up by meaning (RAG track's embeddings). Personal questions are never cached. With
    `guard`, a hit also needs the same names (branch, product, open/close): meaning alone isn't enough."""

    def __init__(self, threshold: float = 0.95, model: str | None = None, session=None, guard: bool = False):
        from raglab import embed
        self.embed, self.threshold, self.guard = embed, threshold, guard
        self.model = model or embed.TOY
        self.session = session
        self.items: list = []                      # (vector, question, group)

    def personal(self, q: str) -> bool:
        return bool(PERSONAL.search(q))

    def get(self, q: str):
        if self.personal(q) or not self.items:
            return None
        v = self.embed.embed([q], self.model, self.session)[0]
        pool = [it for it in self.items if not self.guard or names(it[1]) == names(q)]
        if not pool:
            return None
        best = max(pool, key=lambda it: self.embed.cosine(v, it[0]))
        score = self.embed.cosine(v, best[0])
        return (best, score) if score >= self.threshold else None

    def put(self, q: str, group: str) -> None:
        if not self.personal(q):
            self.items.append((self.embed.embed([q], self.model, self.session)[0], q, group))

    def evaluate(self, threshold: float | None = None, questions=QUESTIONS) -> dict:
        """Ask every question in turn; answer from cache when there's a close enough earlier one."""
        if threshold is not None:
            self.threshold = threshold
        self.items, rows = [], []
        for q, group in questions:
            hit = self.get(q)
            if hit:
                (_, cq, cgroup), score = hit
                rows.append({"question": q, "result": "hit: right answer" if cgroup == group else
                             "hit: WRONG answer", "matched": cq, "similarity": round(score, 3)})
            else:
                rows.append({"question": q, "result": "personal: never cached" if self.personal(q) else "miss: "
                             "ask the model", "matched": "", "similarity": None})
                self.put(q, group)
        return {"threshold": self.threshold, "right hits": sum(r["result"] == "hit: right answer" for r in rows),
                "wrong hits": sum(r["result"] == "hit: WRONG answer" for r in rows), "rows": rows}


def threshold_sweep(thresholds=(0.7, 0.8, 0.85, 0.9, 0.95, 0.99), model: str | None = None,
                    guard: bool = False) -> list[dict]:
    c = SemanticCache(model=model, guard=guard)
    return [{"names must match": guard} | {k: v for k, v in c.evaluate(t).items() if k != "rows"} for t in thresholds]


# ------------------------------------------------------------------ SD 20 · single-flight
def single_flight(n: int = 300, window: float = 1.0, answer_s: float = 2.0, lock: bool = True) -> dict:
    """n identical questions arrive within `window` seconds. Without a lock, each is a model call; with one, the
    first makes the call and the rest wait for it (and share the answer)."""
    calls = 1 if lock else n
    usd = calls * prices.turn_cost("small", fresh=1840, cached=3000)
    waits = [answer_s - i * window / n for i in range(n)] if lock else [answer_s] * n
    return {"single-flight": "on" if lock else "off", "requests": n, "model calls": calls,
            "cost": f"${usd:.4f}", "longest wait (s)": round(max(waits), 2),
            "tokens per minute burst": calls * (prices.prompt_tokens() + 130)}
