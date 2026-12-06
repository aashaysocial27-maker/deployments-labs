"""Step 6 · Release: rolling updates (16), blue/green (15), canary analysis (14), feature flags (21)."""
from __future__ import annotations

import hashlib
import math

# ------------------------------------------------------------------ 16 · Rolling updates: waves and mixed versions
def rollout_seconds(pods: int = 12, max_surge: int = 3, wave_s: float = 50) -> float:
    return math.ceil(pods / max_surge) * wave_s


def rollout_table(pods: int = 12) -> list[dict]:
    return [{"maxSurge": s, "waves": math.ceil(pods / s), "seconds": rollout_seconds(pods, s),
             "minutes": round(rollout_seconds(pods, s) / 60, 1)} for s in (1, 3, 6)]


def mixed_requests(rate: float = 12, seconds: float = 200, overlap: float = 1.5) -> int:
    """Requests that may meet an old pod and a new pod (N and N+1) during one rollout."""
    return round(rate * seconds * overlap)


EXPAND_CONTRACT = [("release N+1 (expand)", "add the nullable column dispute_eta; write both, read old"),
                   ("release N+2 (migrate)", "backfill; read new, still write both"),
                   ("release N+3 (contract)", "stop writing the old field; drop it later")]


def compatible(old_reads: set, new_writes: set) -> bool:
    """N and N+1 run side by side: everything the old pods read must still be written."""
    return old_reads <= new_writes


# ------------------------------------------------------------------ 15 · Blue/green: the index swap
BLUE_GREEN = {"recall@10 (blue → green)": "0.90 → 0.92", "p95 ms (blue / green)": "61 / 58",
              "first queries on a cold index (ms)": "180 → 58 after warm-up", "cost per switch ($)": 180,
              "index rebuild (h)": 2.5, "switch back": "seconds (move the alias)"}

# ------------------------------------------------------------------ 14 · Canary: steps sized by statistical power
def canary_n(p1: float, p2: float, z: float = 7.85) -> int:
    """Requests per arm to tell an error rate p1 from p2 (95 % confidence, 80 % power: (1.96 + 0.84)² ≈ 7.85)."""
    return math.ceil(z * (p1 * (1 - p1) + p2 * (1 - p2)) / (p2 - p1) ** 2 / 10) * 10      # rounded up to tens


def minutes_to_decide(n: int, share: float, rate: float = 40) -> float:
    return round(n / (rate * share) / 60, 1)


def step_table(p1: float = 0.01, p2: float = 0.015, rate: float = 40) -> list[dict]:
    n = canary_n(p1, p2)
    return [{"canary share": f"{s:.0%}", "requests per arm needed": n,
             "minutes to decide": minutes_to_decide(n, s, rate)} for s in (0.01, 0.10, 0.50)]


def analyse(canary_n_req: int, canary_err: float, base_err: float, needed: int, max_ratio: float = 1.5) -> str:
    """Compare the canary with a baseline arm of the same size, started at the same time."""
    if canary_n_req < needed:
        return "WAIT: not enough requests to decide"
    if canary_err > base_err * max_ratio:
        return "ABORT: error rate above 1.5× the baseline"
    return "PROMOTE"


V13_STEPS = [("1 %", 360, 0.010, 0.010), ("10 %", 7_780, 0.009, 0.010), ("50 %", 36_000, 0.010, 0.010)]

# ------------------------------------------------------------------ 21 · Feature flags: stable buckets
def bucket(user: str, flag: str = "new-dispute-flow") -> int:
    """The same user lands in the same bucket (0-9,999) every time; different flags bucket independently."""
    return int(hashlib.sha256(f"{flag}:{user}".encode()).hexdigest(), 16) % 10_000


def enabled(user: str, percent: float, flag: str = "new-dispute-flow", kill: bool = False) -> bool:
    return not kill and bucket(user, flag) < percent * 100


def flag_facts(flags: int = 14) -> dict:
    return {"flags live": flags, "possible combinations": 2 ** flags, "evaluations a day": "40 M (in-process, ≈ 0.1 ms)",
            "25 % rollout": "bucket < 2,500 of 10,000", "kill switch": "≈ 2 s to every pod (streamed)"}


def stable_share(users: int = 10_000, percent: float = 25) -> dict:
    on = [u for u in range(users) if enabled(f"user-{u}", percent)]
    again = [u for u in range(users) if enabled(f"user-{u}", percent)]
    return {"users": users, "on at 25 %": len(on), "same users on the second time": on == again}
