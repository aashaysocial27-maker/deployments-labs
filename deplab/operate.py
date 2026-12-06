"""Step 7 · Operate: health checks (10), alerting (11), rollback strategies (13)."""
from __future__ import annotations

# ------------------------------------------------------------------ 10 · Health checks: three probes, three jobs
PROBES = {  # probe: (period s, failure threshold, what it checks, what failing does)
    "startup": (10, 30, "model and index loaded", "keeps the other probes off while the pod starts"),
    "readiness": (5, 2, "this pod can serve: local checks only", "takes the pod out of the load balancer"),
    "liveness": (10, 3, "the process answers at all", "restarts the container"),
}


def detection_s(probe: str) -> int:
    period, threshold, *_ = PROBES[probe]
    return period * threshold


def probe_table() -> list[dict]:
    return [{"probe": p, "checks": v[2], "on failure": v[3], "detects in (s)": detection_s(p)} for p, v in PROBES.items()]


def redis_blip(readiness_checks_shared_redis: bool, pods: int = 18, slow_pod: str = "q8") -> dict:
    """A 40-second Redis slowdown: what readiness does with and without a shared dependency in it."""
    if readiness_checks_shared_redis:
        return {"pods unready": pods, "serving": 0, "result": "every pod leaves the load balancer at once: outage"}
    return {"pods unready": 1, "serving": pods - 1,
            "result": f"only pod {slow_pod} (whose own cache is warming) is out, for ≈ 30 s; the rest shed load with 429"}


def false_restarts_a_day(p_false: float = 1e-9, checks_a_day: int = 8_640, pods: int = 24) -> float:
    return round(p_false * checks_a_day * pods * 1000, 1) / 1000


# ------------------------------------------------------------------ 11 · Alerting: SLO burn rates
SLO = 0.995
WINDOW_H = 720                                          # 30 days


def budget_used(burn: float, hours: float) -> float:
    """Share of the 30-day error budget spent: burn rate × hours ÷ 720."""
    return round(burn * hours / WINDOW_H, 4)


RULES = [("page", 14.4, "1 h", 1), ("page", 6, "6 h", 6), ("ticket", 3, "3 days", 72)]


def rule_table() -> list[dict]:
    return [{"action": a, "burn rate": b, "window": w, "budget spent if it lasts": f"{budget_used(b, h):.0%}"}
            for a, b, w, h in RULES]


def burn_rate(error_share: float, slo: float = SLO) -> float:
    return round(error_share / (1 - slo), 1)


def should_page(burn_long: float, burn_short: float, threshold: float = 14.4) -> bool:
    """Multi-window: both the long window (1 h) and the short one (5 min) must burn fast, so it pages quickly and
    stops paging once fixed."""
    return burn_long >= threshold and burn_short >= threshold


ALERTS = {"pages a month": "160 → 3", "precision (pages that needed a human)": "12 % → 85 %"}

# ------------------------------------------------------------------ 13 · Rollback: one tool, labelled reversibility
ROLLBACK_PATHS = [("flag", "feature flag (21)", 2), ("prompt", "prompt channel (12)", 30),
                  ("model", "model alias (23)", 120), ("image", "image (16)", 180), ("config", "config (6)", 600)]
ONE_WAY = {"schema contract step", "data backfill", "sent message"}


def rollback_table() -> list[dict]:
    return [{"what changed": label, "rollback takes (s)": s} for _, label, s in ROLLBACK_PATHS]


def mttr(detect: float = 2, decide: float = 6, act: float = 3, verify: float = 1) -> dict:
    return {"detect": detect, "decide": decide, "act": act, "verify": verify, "MTTR (min)": detect + decide + act + verify}


def pick_rollback(change: str) -> str:
    """One tool, every kind of change: it knows how to undo each, and which can't be undone."""
    if change in ONE_WAY:
        return f"{change}: one-way; roll forward with a new change behind a flag"
    for key, label, s in ROLLBACK_PATHS:
        if key == change:
            return f"{label}: roll back in ≈ {s} s"
    return f"{change}: unknown; label it before it ships"


INCIDENTS_2026 = {"incidents": 14, "rolled back": 9, "rolled forward": 3, "flag off": 2,
                  "median rollback (min)": 11, "MTTR by quarter (min)": "31 → 26 → 21 → 18"}


def three_december() -> list[dict]:
    from . import world
    return [{"time": t, "what happened": w} for t, w in world.INCIDENT]
