"""Step 6 · Survive failure: provider rate limits (SD 19), timeouts (SD 20), circuit breakers (SD 21), model
fallbacks (SD 22) and load shedding (SD 23). The heavy lifting is in sdlab.traffic; this module asks it one
question per concept.

    from sdlab import resilience
    resilience.rate_limits()             # demand vs limits, 1 to 6 deployments
    resilience.ladder()                  # add one safety net at a time
"""
from __future__ import annotations

from dataclasses import replace

from . import prices, traffic


def demand_tpm(per_second: float = prices.PEAK_PER_SECOND, routing: bool = True) -> dict:
    """Tokens per minute at the peak, per model size."""
    tok = prices.prompt_tokens()
    out = {}
    for size, share in (prices.MIX.items() if routing else [("mid", 1.0)]):
        out[size] = per_second * share * (tok + prices.OUTPUT[size]) * 60
    return out


def rate_limits(deployments=(1, 2, 3, 5), per_deployment: float = 2_000_000) -> list[dict]:
    """Without routing, every request goes to the mid model: can the deployments take the salary-day peak?"""
    need = demand_tpm(routing=False)["mid"]
    rows = []
    for d in deployments:
        limit = d * per_deployment
        rows.append({"deployments": d, "limit (M tokens/min)": limit / 1e6, "peak demand (M tokens/min)":
                     round(need / 1e6, 1), "share refused (429)": f"{max(0, 1 - limit / need):.0%}"})
    return rows


# Labs 1-5 done (routing, caches, budgets), but no safety nets yet
NO_NETS = replace(traffic.DESIGNED, name="no safety nets", deployments=1, timeout=30.0, fallback=False,
                  breaker=False, shedding=False, in_house=False)
LADDER = [
    ("1 · Labs 1-5, no safety nets: one deployment, wait 30 s", NO_NETS),
    ("2 · + spread over 5 deployments (SD 19)", replace(NO_NETS, deployments=5)),
    ("3 · + give up after 3 s (SD 20)", replace(NO_NETS, deployments=5, timeout=3.0)),
    ("4 · + fall back to Provider B (SD 22)", replace(NO_NETS, deployments=5, timeout=3.0, fallback=True)),
    ("5 · + circuit breaker (SD 21)", replace(NO_NETS, deployments=5, timeout=3.0, fallback=True, breaker=True)),
    ("6 · + load shedding (SD 23)", replace(NO_NETS, deployments=5, timeout=3.0, fallback=True, breaker=True,
                                           shedding=True)),
]


def ladder(steps=LADDER, **kw) -> list[dict]:
    """Provider A hangs from 09:00. Add one safety net at a time and watch customer chats."""
    keep = ("answered", "first words p50 (s)", "first words p95 (s)", "first words p99 (s)", "errors",
            "waited before an error (s)", "shed (low priority)", "model calls")
    return [{"design": name} | {k: v for k, v in traffic.summary(traffic.simulate(d, **kw)).items() if k in keep}
            for name, d in steps]


def timeouts(values=(30.0, 10.0, 5.0, 3.0, 1.0, 0.7)) -> list[dict]:
    """How long to wait for the first token before trying Provider B. Too long: customers wait. Too short:
    healthy-but-slow calls are abandoned (more model calls, more cost)."""
    base = replace(NO_NETS, deployments=5, fallback=True)
    rows = []
    for v in values:
        s = traffic.summary(traffic.simulate(replace(base, timeout=v)))
        rows.append({"timeout (s)": v, "answered": f"{s['answered']:.1%}", "first words p95 (s)": s["first words p95 (s)"],
                     "first words p99 (s)": s["first words p99 (s)"], "model calls": s["model calls"]})
    return rows


def breaker_demo(outcomes: str = "ok ok fail fail fail fail fail fail fail fail ok ok ok",
                 cooldown_calls: int = 4) -> list[dict]:
    """A breaker by hand: one request a second; `outcomes` is what the provider would say if it were called."""
    b = traffic.Breaker(window=10, fails=5, cooldown=cooldown_calls)
    rows = []
    for t, o in enumerate(outcomes.split()):
        allowed = b.allow(t)
        if allowed:
            b.record(t, o == "ok")
        rows.append({"second": t, "provider says": o if allowed else "(not called)", "allowed?": allowed,
                     "breaker after": b.state})
    return rows
