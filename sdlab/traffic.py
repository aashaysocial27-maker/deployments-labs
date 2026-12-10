"""A small, readable traffic simulator: HelpDesk at 09:00 on salary day, one event at a time.

Requests arrive, pass the gateway (cache, single-flight, budget, route, shed), and are sent to model providers that
have rate limits, a limited number of slots, and sometimes outages. Timeouts, retries, circuit breakers and
fallbacks decide what happens when a provider misbehaves. Nothing here calls a real model: it's a simulation, with
the decks' illustrative numbers, so a whole salary-day peak runs in a second.

    from sdlab import traffic
    run = traffic.simulate(traffic.DESIGNED)
    traffic.summary(run)                 # success, time to first token, errors, cost
    traffic.asha(run)                    # what happened to Asha's request
"""
from __future__ import annotations

import heapq
import math
import random
from collections import deque
from dataclasses import dataclass, field, replace

from . import prices


@dataclass
class Outage:
    start: float
    end: float
    mode: str = "hang"            # hang: accepts and never answers · error: fails at once · slow: 5x slower


@dataclass
class Provider:
    name: str
    size: str = "mid"
    deployments: int = 1
    tpm: float = 2_000_000        # tokens per minute, per deployment (the provider's rate limit)
    slots: int = 40               # requests in progress at once, per deployment
    base: float = 0.25            # seconds to start answering, before reading the prompt
    prefill_tps: float = 15_000   # prompt tokens read per second
    decode_tps: float = 38        # output tokens written per second
    outages: list = field(default_factory=list)

    def outage(self, t: float) -> Outage | None:
        return next((o for o in self.outages if o.start <= t < o.end), None)


@dataclass(frozen=True)
class Design:
    """Every lever the labs switch. NAIVE has none of them; DESIGNED has all."""
    name: str = "designed"
    deployments: int = 5          # SD 19: spread over several deployments
    routing: bool = True          # SD 5: small / mid / reasoning by question
    prefix_cache: bool = True     # SD 9
    semantic_cache: bool = True   # SD 10
    single_flight: bool = True    # SD 11
    timeout: float = 3.0          # SD 20: seconds to the first token, then give up
    fallback: bool = True         # SD 22: try the next provider
    breaker: bool = True          # SD 21
    shedding: bool = True         # SD 23
    in_house: bool = True         # SD 22, 13: own GPUs as the last model in the chain
    fair: bool = True             # SD 3: tenants can't starve each other (budgets)
    summarise_history: bool = True  # SD 8: old turns as a short summary (changes cost, not timing here)
    tenant_tpm: tuple = (("retail", 6_000_000), ("business", 3_000_000), ("examplecard", 1_000_000))


NAIVE = Design(name="naive", deployments=1, routing=False, prefix_cache=False, semantic_cache=False,
               single_flight=False, timeout=30.0, fallback=False, breaker=False, shedding=False, in_house=False,
               fair=False, summarise_history=False)
DESIGNED = Design()


@dataclass
class Req:
    id: int
    t: float
    tenant: str
    size: str
    priority: int                 # 1 customer chat · 2 staff tool · 3 suggested replies · 4 summaries
    key: str | None               # a shared question (cacheable), or None for a personal one
    name: str = ""
    # results
    status: str = "waiting"       # ok | error | shed | deferred | cached
    ttft: float | None = None
    done: float | None = None
    provider: str = ""
    attempts: list = field(default_factory=list)
    cost: float = 0.0
    model_calls: int = 0


GATEWAY_S = 0.07                  # edge + network 50 ms, gateway 20 ms
LOOKUP_S = 0.15                   # policy lookup (RAG), for questions that need it
CACHE_S = 0.05                    # a semantic cache hit
FAQS = [f"faq-{i}" for i in range(40)]
PEAK_KEY = "salary-credited"      # the question 300 people ask at 09:00


def traffic(seconds: float = 240, start: float = -60, peak: float = prices.PEAK_PER_SECOND, seed: int = 0,
            extra=()) -> list[Req]:
    """Requests from 08:59 to 09:03 (t = 0 is 09:00:00): rising to the peak at 09:00, with the salary rush."""
    rnd = random.Random(seed)
    out, t, i = [], start, 0
    while t < start + seconds:
        rate = peak * (0.35 + 0.65 / (1 + math.exp(-(t + 5) / 4)))          # 12/s before, 35/s from 09:00
        t += rnd.expovariate(rate)
        r = rnd.random()
        size = "small" if r < prices.MIX["small"] else "mid" if r < prices.MIX["small"] + prices.MIX["mid"] else "reasoning"
        tenant = rnd.choices(list(prices.TENANTS), list(prices.TENANTS.values()))[0]
        pr = rnd.choices([1, 2, 3, 4], [0.80, 0.05, 0.10, 0.05])[0]
        key = rnd.choice(FAQS) if size == "small" and rnd.random() < 0.6 else None
        out.append(Req(i, t, tenant, size, pr, key))
        i += 1
    rush = [Req(0, 0.0 + rnd.random(), "retail", "small", 1, PEAK_KEY) for _ in range(300)]   # SD 11
    out += rush
    out += [replace(e) for e in extra]
    out.sort(key=lambda r: r.t)
    for n, r in enumerate(out):
        r.id = n
    return out


def asha_request() -> Req:
    return Req(0, 61.0, "retail", "mid", 1, None, name="Asha")          # 09:01:01, a personal money question


def providers(design: Design, outage: bool = True) -> dict[str, list[Provider]]:
    """Model size -> the providers to try, in order. Provider A's mid model hangs from 09:00 (as in the decks)."""
    a_out = [Outage(0, 600, "hang")] if outage else []
    d = design.deployments
    chain = {
        "small": [Provider("Small API", "small", d, slots=60, base=0.15, decode_tps=90)],
        "mid": [Provider("Provider A", "mid", d, outages=a_out), Provider("Provider B", "mid", d)],
        "reasoning": [Provider("Reasoning API", "reasoning", d, slots=10, base=0.8, decode_tps=40)],
    }
    if not design.fallback:
        chain["mid"] = chain["mid"][:1]
    if design.in_house and design.fallback:
        house = Provider("In-house (vLLM)", "in-house", 1, tpm=1e12, slots=12, base=0.1, decode_tps=50)
        for k in chain:
            chain[k] = chain[k] + [house]
    if not design.routing:
        chain = {k: chain["mid"] for k in chain}
    return chain


class Breaker:
    """SD 21: open after `fails` failures in the last `window` calls; try one call again after `cooldown` s."""

    def __init__(self, window: int = 10, fails: int = 5, cooldown: float = 30.0):
        self.window, self.fails, self.cooldown = window, fails, cooldown
        self.recent: deque = deque(maxlen=window)
        self.opened_at: float | None = None
        self.state = "closed"                          # closed · open · half-open
        self.log: list = []

    def allow(self, t: float) -> bool:
        if self.state == "closed":
            return True
        if self.state == "open" and t - self.opened_at >= self.cooldown:
            self.state = "half-open"                   # let exactly one call through to test
            self.log.append((t, "half-open"))
            return True
        return False                                   # open, or half-open with its test call still out

    def record(self, t: float, ok: bool) -> None:
        if self.state == "half-open":
            self.state = "closed" if ok else "open"
            self.opened_at = None if ok else t
            self.recent.clear()
            self.log.append((t, self.state))
            return
        self.recent.append(ok)
        if self.state == "closed" and list(self.recent).count(False) >= self.fails:
            self.state, self.opened_at = "open", t
            self.log.append((t, "open"))


class _Bucket:
    """A provider's rate limit: tokens per minute, refilled continuously, up to 10 seconds' worth at once."""

    def __init__(self, tpm: float):
        self.rate = tpm / 60
        self.cap = self.rate * 10
        self.level, self.t = self.cap, -1e9

    def take(self, t: float, n: float) -> bool:
        self.level = min(self.cap, self.level + (t - self.t) * self.rate)
        self.t = t
        if self.level >= n:
            self.level -= n
            return True
        return False


@dataclass
class Run:
    design: Design
    requests: list
    breakers: dict
    calls: int
    window: float


def simulate(design: Design = DESIGNED, outage: bool = True, seed: int = 0, seconds: float = 240,
             peak: float = prices.PEAK_PER_SECOND, include_asha: bool = True) -> Run:
    """Run the salary-day peak through a design. Returns every request with what happened to it."""
    reqs = traffic(seconds, peak=peak, seed=seed, extra=[asha_request()] if include_asha else [])
    chain = providers(design, outage)
    provs = {p.name: p for ps in chain.values() for p in ps}
    buckets = {n: _Bucket(p.tpm * p.deployments) for n, p in provs.items()}
    busy = {n: 0 for n in provs}
    queue = {n: deque() for n in provs}
    breakers = {n: Breaker() for n in provs}
    tenant_buckets = {t: _Bucket(v) for t, v in design.tenant_tpm} if design.fair else {}
    cache: dict = {}
    inflight: dict = {}
    events: list = []
    seq = [0]
    calls = [0]

    def push(t, kind, *data):
        seq[0] += 1
        heapq.heappush(events, (t, seq[0], kind, data))

    for r in reqs:
        push(r.t, "arrive", r)

    prompt = prices.prompt_tokens()

    def tokens_for(r):
        cached = prices.PROMPT["instructions"] if design.prefix_cache else 0
        return prompt - cached, cached, prices.OUTPUT[r.size]

    def finish(r, t, status):
        r.status, r.done = status, t
        if r.key and design.single_flight and inflight.get(r.key) is r:
            for w in inflight.pop(r.key + ":waiters", []):     # they share the leader's streamed answer
                first = r.t + r.ttft if r.ttft is not None else t
                w.status, w.ttft, w.done, w.provider = status, max(first - w.t, GATEWAY_S), t, r.provider + " (shared)"
            inflight.pop(r.key, None)
        if status == "ok" and r.key and design.semantic_cache:
            cache[r.key] = t

    def queue_delay(name):
        p = provs[name]
        return len(queue[name]) / max(p.slots * p.deployments, 1) * 3.5

    def attempt(r, t, tried):
        options = [p for p in chain[r.size] if p.name not in tried]
        for p in options:
            if design.breaker and not breakers[p.name].allow(t):
                r.attempts.append((round(t, 2), p.name, "skipped: breaker open"))
                tried.add(p.name)
                continue
            fresh, cached, out = tokens_for(r)
            if not buckets[p.name].take(t, fresh + cached + out):
                r.attempts.append((round(t, 2), p.name, "429 rate limited"))
                if design.breaker:
                    breakers[p.name].record(t, False)
                tried.add(p.name)
                if not design.fallback:
                    return finish(r, t, "error")
                continue
            r.attempts.append((round(t, 2), p.name, "sent"))
            calls[0] += 1
            r.model_calls += 1
            if busy[p.name] < p.slots * p.deployments:
                start(r, p, t, t, tried)
            else:
                queue[p.name].append((r, t, tried))
                push(t + design.timeout, "timeout", r, p.name, t, tried, "queued")
            return
        if design.in_house or design.fallback:
            r.attempts.append((round(t, 2), "-", "every model failed: 'We're busy, we'll message you'"))
            return finish(r, t, "deferred")
        return finish(r, t, "error")

    def start(r, p, sent, t, tried):
        busy[p.name] += 1
        fresh, cached, out = tokens_for(r)
        o = p.outage(t)
        slow = 5 if o and o.mode == "slow" else 1
        jit = random.Random(r.id * 7919 + len(r.attempts))      # real latencies vary from call to call
        slow *= jit.lognormvariate(0, 0.25)
        out = round(out * jit.uniform(0.6, 1.4))
        first = t + (p.base + fresh / p.prefill_tps) * slow
        if o and o.mode == "hang":
            first = math.inf
        if o and o.mode == "error":
            return push(t + 0.2, "fail", r, p.name, sent, tried)
        if first - sent > design.timeout:
            return push(sent + design.timeout, "timeout", r, p.name, sent, tried, "running")
        end = first + out / p.decode_tps * slow
        push(end, "done", r, p.name, sent, first, tried)

    def release(name, t):
        busy[name] -= 1
        while queue[name] and busy[name] < provs[name].slots * provs[name].deployments:
            r, sent, tried = queue[name].popleft()
            if r.status == "waiting" and not getattr(r, "_gave_up", None) == (name, sent):
                start(r, provs[name], sent, t, tried)

    while events:
        t, _, kind, data = heapq.heappop(events)
        if kind == "arrive":
            r = data[0]
            t0 = t + GATEWAY_S
            if r.key and design.semantic_cache and r.key in cache:
                r.status, r.ttft, r.done, r.provider = "cached", t0 + CACHE_S - r.t, t0 + CACHE_S, "semantic cache"
                continue
            if r.key and design.single_flight and r.key in inflight:
                inflight.setdefault(r.key + ":waiters", []).append(r)
                continue
            if r.key and design.single_flight:
                inflight[r.key] = r
            if design.fair and not tenant_buckets[r.tenant].take(t, prompt):
                r.attempts.append((round(t, 2), "gateway", f"{r.tenant} over its token budget"))
                finish(r, t, "error")
                continue
            if design.shedding and r.priority >= 3:
                first = chain[r.size][0].name
                if queue_delay(first) > 2.0 or (design.breaker and breakers[first].state != "closed"):
                    r.attempts.append((round(t, 2), "gateway", "shed: low priority while overloaded"))
                    finish(r, t, "shed")
                    continue
            if r.size != "small" and not r.key:
                t0 += LOOKUP_S
            push(t0, "send", r, set())
        elif kind == "send":
            r, tried = data
            attempt(r, t, tried)
        elif kind == "done":
            r, name, sent, first, tried = data
            release(name, t)
            if r.status != "waiting":
                continue
            if design.breaker:
                breakers[name].record(t, True)
            fresh, cached, out = tokens_for(r)
            size = provs[name].size
            r.cost += prices.turn_cost(size, fresh, cached, out)
            r.provider, r.ttft = name, first - r.t
            r.attempts.append((round(first, 2), name, "first token"))
            finish(r, t, "ok")
        elif kind in ("timeout", "fail"):
            r, name, sent, tried = data[:4]
            where = data[4] if kind == "timeout" else "running"
            if r.status != "waiting" or r.ttft is not None:
                continue
            if where == "queued":
                if not any(x[0] is r and x[1] == sent for x in queue[name]):
                    continue                     # it started; the running timer decides
                queue[name] = deque(x for x in queue[name] if not (x[0] is r and x[1] == sent))
            else:
                release(name, t)
            r.attempts.append((round(t, 2), name, "timed out" if kind == "timeout" else "error"))
            if design.breaker:
                breakers[name].record(t, False)
            tried = set(tried) | {name}
            if design.fallback:
                push(t, "send", r, tried)
            else:
                finish(r, t, "error")
    for r in reqs:
        if r.status == "waiting":
            r.status = "error"
    return Run(design, reqs, breakers, calls[0], seconds)


def pct(xs, q):
    xs = sorted(xs)
    if not xs:
        return float("nan")
    return xs[min(len(xs) - 1, int(q * len(xs)))]


def summary(run: Run, after: float = 0.0) -> dict:
    """Customer chats (priority 1) from 09:00: share answered, time to first words, errors, cost."""
    rs = [r for r in run.requests if r.priority == 1 and r.t >= after]
    n = len(rs)
    got = [r for r in rs if r.status in ("ok", "cached")]
    ttft = [r.ttft for r in got]
    cost = sum(r.cost for r in run.requests)
    answered = [r for r in run.requests if r.status in ("ok", "cached")]
    return {"design": run.design.name, "customer chats": n,
            "answered": len(got) / n if n else 0,
            "first words p50 (s)": round(pct(ttft, 0.5), 2), "first words p95 (s)": round(pct(ttft, 0.95), 2),
            "first words p99 (s)": round(pct(ttft, 0.99), 2),
            "errors": sum(r.status == "error" for r in rs),
            "waited before an error (s)": round(pct([r.done - r.t for r in rs if r.status == "error"], 0.5), 1), "'we'll message you'": sum(r.status == "deferred" for r in rs),
            "shed (low priority)": sum(r.status == "shed" for r in run.requests),
            "from cache": sum(r.status == "cached" for r in run.requests),
            "model calls": run.calls,
            "cost per answer": cost / len(answered) if answered else 0.0}


def asha(run: Run) -> dict:
    r = next(x for x in run.requests if x.name == "Asha")
    return {"status": r.status, "provider": r.provider, "first words (s)": None if r.ttft is None else round(r.ttft, 2),
            "steps": r.attempts, "cost": r.cost}


def clock(t: float, decimals: bool = False) -> str:
    """Seconds after 09:00 as a clock time: -60 -> 08:59:00."""
    whole = 9 * 3600 + t
    h, m = int(whole // 3600), int(whole % 3600 // 60)
    sec = whole % 60
    return f"{h:02d}:{m:02d}:" + (f"{sec:04.1f}" if decimals else f"{int(sec):02d}")


def timeline(run: Run, step: float = 5.0) -> list[dict]:
    """Per 5 seconds: customer chats answered, failed, and the median wait for first words."""
    rows = []
    t = -60.0
    while t < run.window - 60:
        rs = [r for r in run.requests if t <= r.t < t + step and r.priority == 1]
        ok = [r.ttft for r in rs if r.status in ("ok", "cached")]
        rows.append({"t": t, "clock": clock(t),
                     "arrived": len(rs), "answered": len(ok),
                     "failed": sum(r.status in ("error", "deferred") for r in rs),
                     "median first words (s)": round(pct(ok, 0.5), 2) if ok else None})
        t += step
    return rows


def breaker_log(run: Run) -> list[dict]:
    return [{"provider": n, "when": clock(t, True), "state": s}
            for n, b in run.breakers.items() for t, s in b.log]


def compare(designs: dict, **kw) -> list[dict]:
    return [summary(simulate(d, **kw)) | {"design": name} for name, d in designs.items()]
