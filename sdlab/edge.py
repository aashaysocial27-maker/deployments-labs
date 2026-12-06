"""Step 1 · Arrive: CDNs (SD 14), load balancing (SD 1) and multi-tenant design (SD 11).

    from sdlab import edge
    edge.page_load()                     # the chat screen from the edge vs the data centre
    edge.balance("least connections")    # 6 gateway servers, one unhealthy
    edge.tenants(fair=True)              # a noisy neighbour, with and without per-tenant fairness
"""
from __future__ import annotations

import heapq
import random
from collections import deque

# The chat screen's files: name, size in KB, changes (never / daily / every request)
ASSETS = [("app.js", 420, "never"), ("styles.css", 60, "never"), ("logo.svg", 8, "never"),
          ("fonts.woff2", 90, "never"), ("chat-config.json", 4, "daily"), ("your-messages", 6, "every request")]


def page_load(edge_ms: float = 20, origin_ms: float = 200, use_cdn: bool = True, mbps: float = 20,
              parallel: int = 6) -> dict:
    """Time to load the chat screen. Files that never change come from the edge; personal data never does."""
    rows, total = [], 0.0
    for name, kb, changes in ASSETS:
        at_edge = use_cdn and changes != "every request"
        rtt = edge_ms if at_edge else origin_ms
        ms = rtt * 2 + kb * 8 / mbps          # a connection round trip, a request round trip, then the bytes
        rows.append({"file": name, "KB": kb, "changes": changes, "served from": "edge (Mumbai)" if at_edge
                     else "data centre", "ms": round(ms)})
        total += ms
    longest = max(r["ms"] for r in rows)
    return {"files": rows, "screen ready (ms)": round(max(longest, total / parallel))}


POLICIES = ["round robin", "random", "least connections", "two random choices"]


def balance(policy: str = "least connections", servers: int = 6, per_second: float = 35, seconds: float = 120,
            capacity: int = 30, health_checks: bool = True, unhealthy: int | None = 4, seed: int = 0) -> dict:
    """Spread streaming chats (about 4 s each, sometimes much longer) over gateway servers.

    Server `unhealthy` (0-based; the decks' server 5) fails its health check at the start: with health checks it
    gets nothing; without, requests sent to it fail.
    """
    rnd = random.Random(seed)
    open_ = [0] * servers
    ends: list = []
    waits, failed, peak = [], 0, [0] * servers
    backlog = [deque() for _ in range(servers)]
    rr = 0
    t = 0.0
    healthy = [i for i in range(servers) if not (health_checks and i == unhealthy)]
    while t < seconds:
        t += rnd.expovariate(per_second)
        while ends and ends[0][0] <= t:
            _, s = heapq.heappop(ends)
            open_[s] -= 1
            if backlog[s]:                                # a queued request starts now
                arrived, dur = backlog[s].popleft()
                waits.append(t - arrived)
                open_[s] += 1
                heapq.heappush(ends, (t + dur, s))
        if policy == "round robin":
            s = healthy[rr % len(healthy)]
            rr += 1
        elif policy == "random":
            s = rnd.choice(healthy)
        elif policy == "least connections":
            s = min(healthy, key=lambda i: (open_[i] + len(backlog[i]), i))
        else:
            a, b = rnd.sample(healthy, 2)
            s = min(a, b, key=lambda i: open_[i] + len(backlog[i]))
        dur = rnd.lognormvariate(1.2, 0.6)                # median ≈ 3.3 s, a long tail
        if s == unhealthy and not health_checks:
            failed += 1
            continue
        if open_[s] < capacity:
            open_[s] += 1
            waits.append(0.0)
            heapq.heappush(ends, (t + dur, s))
        else:
            backlog[s].append((t, dur))
        peak[s] = max(peak[s], open_[s] + len(backlog[s]))
    waits.sort()
    n = len(waits) + failed
    return {"policy": policy, "requests": n, "failed": failed,
            "waited at all": round(sum(w > 0 for w in waits) / max(len(waits), 1), 3),
            "p99 wait (s)": round(waits[int(0.99 * (len(waits) - 1))], 2) if waits else 0.0,
            "busiest server (peak open)": max(peak), "peak open per server": peak}


def compare_balancers(**kw) -> list[dict]:
    return [{k: v for k, v in balance(p, **kw).items() if k != "peak open per server"} for p in POLICIES]


TENANT_SHARE = {"retail": 0.6, "business": 0.3, "examplecard": 0.1}


def tenants(fair: bool = True, capacity_tps: float = 160_000, seconds: float = 60, burst: bool = True,
            seed: int = 0) -> list[dict]:
    """Three tenants share one model capacity (tokens per second). At 09:00 Business banking starts a big batch.

    FIFO: everyone waits in one line, so the batch delays Asha. Fair: each tenant has its own line and its own share
    of the capacity (60/30/10). A tenant may use capacity nobody else needs, but can't take another tenant's share.
    """
    rnd = random.Random(seed)
    reqs = []
    for tenant, share in TENANT_SHARE.items():
        rate = 12 * share
        t = 0.0
        while t < seconds:
            t += rnd.expovariate(rate)
            reqs.append((t, tenant, 5000))
    if burst:                                             # Business: 3,000 summaries at once
        reqs += [(5.0, "business", 5000) for _ in range(3000)]
    reqs.sort()
    waits = {k: [] for k in TENANT_SHARE}
    if not fair:
        free = 0.0
        for t, tenant, tok in reqs:
            start = max(t, free)
            free = start + tok / capacity_tps
            waits[tenant].append(start - t)
    else:                                                 # weighted fair queuing: work-conserving
        pending = {k: deque() for k in TENANT_SHARE}
        last = {k: 0.0 for k in TENANT_SHARE}            # each tenant's virtual finish tag
        vtime, now, i = 0.0, 0.0, 0
        while i < len(reqs) or any(pending.values()):
            if not any(pending.values()):
                now = max(now, reqs[i][0])
            while i < len(reqs) and reqs[i][0] <= now:   # tag each request once, when it arrives
                t, k, tok = reqs[i]
                last[k] = max(last[k], vtime) + tok / TENANT_SHARE[k]
                pending[k].append((t, k, tok, last[k]))
                i += 1
            tenant = min((k for k in pending if pending[k]), key=lambda k: pending[k][0][3])
            t, _, tok, tag = pending[tenant].popleft()
            vtime = tag
            waits[tenant].append(now - t)
            now += tok / capacity_tps
    out = []
    for k, ws in waits.items():
        ws.sort()
        out.append({"tenant": k, "requests": len(ws), "median wait (s)": round(ws[len(ws) // 2], 2),
                    "p95 wait (s)": round(ws[int(0.95 * (len(ws) - 1))], 2)})
    return out


def tag(request: dict, api_key: str) -> dict:
    """The gateway tags each request with its tenant from the API key, never from what the app says."""
    owner = {"key-retail-app": "retail", "key-business": "business", "key-examplecard": "examplecard"}
    return request | {"tenant": owner.get(api_key, "unknown")}
