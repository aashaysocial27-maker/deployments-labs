"""Step 3 · Models: Airflow orchestration (11), MLflow experiment tracking (12), model versioning (13),
model registries (14). The reranker's path from a training run to the 'production' alias."""
from __future__ import annotations

import math
import statistics

# ------------------------------------------------------------------ 25 · Airflow: the nightly retrain DAG
DAG = [  # task, minutes, pool
    ("wait for labelled clicks (dataset trigger)", 0, None), ("build features", 22, "gpu"),
    ("train reranker", 90, "gpu"), ("evaluate on fixed set", 12, None), ("register candidate", 2, None)]


def dag_summary(gpu_budget_min: int = 600) -> dict:
    gpu = sum(m for _, m, p in DAG if p == "gpu")
    return {"run time (min)": sum(m for _, m, _ in DAG), "GPU minutes": gpu, "GPU pool slots": 2,
            "within the nightly GPU budget": gpu <= gpu_budget_min}


def backfill_hours(days: int = 30, minutes_each: float = 50, parallelism: int = 1) -> int:
    """Daily partitions run independently, so a backfill spreads across slots."""
    return math.ceil(math.ceil(days / parallelism) * minutes_each / 60)


def backfill_table() -> list[dict]:
    return [{"parallelism": p, "hours for 30 days": backfill_hours(parallelism=p)} for p in (1, 2, 4)]


SLA_1_DEC = {"run": "1 December", "registered at": "01:58", "SLA": "03:00", "inside the SLA by (min)": 62}

# ------------------------------------------------------------------ 24 · MLflow: is the gain real?
SEEDS_V8 = [0.808, 0.812, 0.806, 0.814, 0.810]
V7 = {"mean": 0.780, "sd": 0.004}


def seed_stats(scores: list = SEEDS_V8) -> dict:
    return {"mean": round(statistics.mean(scores), 3), "sd": round(statistics.stdev(scores), 3)}


def real_gain(mean_new: float, sd_new: float, mean_old: float, sd_old: float, k: float = 3) -> dict:
    """A gain is real when it is bigger than k pooled standard deviations of seed-to-seed noise."""
    pooled = math.sqrt(sd_new ** 2 + sd_old ** 2)
    gain = mean_new - mean_old
    return {"gain": round(gain, 3), "pooled sd": round(pooled, 4), "gain in sd": round(gain / pooled, 1),
            "real": gain > k * pooled}


REQUIRED_TAGS = ["git_commit", "dataset_version", "eval_set", "seed", "owner"]


def run_ok(tags: dict) -> list[str]:
    """What a run is missing before it can be compared or registered."""
    return [t for t in REQUIRED_TAGS if not tags.get(t)]


def storage_tb(runs_a_month: int = 1_300, gb_each: float = 2.0, months: int = 1) -> float:
    return round(runs_a_month * gb_each * months / 1000, 1)


# ------------------------------------------------------------------ 22 · Versioning: what changed and what it costs
VERSIONS = {  # nDCG@10, ms per batch of 32
    "v7": {"ndcg": 0.780, "ms": 45}, "v8": {"ndcg": 0.810, "ms": 140}, "v8.1": {"ndcg": 0.805, "ms": 54}}


def cost_per_1000(ms_per_batch: float, gpu_per_hour: float = 1.00, batch: int = 32) -> float:
    """GPU seconds for 1,000 reranks, priced by the hour."""
    return round(1000 / batch * ms_per_batch / 1000 * gpu_per_hour / 3600, 4)


def cost_table(reranks_a_day: float = 1.8e6) -> list[dict]:
    return [{"version": v, "ms per batch of 32": x["ms"], "$ per 1,000 reranks": cost_per_1000(x["ms"]),
             "$ a day": round(cost_per_1000(x["ms"]) * reranks_a_day / 1000, 1)} for v, x in VERSIONS.items()]


def shadow_check(candidate: str, baseline: str = "v7", max_latency_ratio: float = 1.5,
                 top5_agreement: float = 0.72, min_agreement: float = 0.6) -> dict:
    c, b = VERSIONS[candidate], VERSIONS[baseline]
    ratio = round(c["ms"] / b["ms"], 1)
    ok = ratio <= max_latency_ratio and top5_agreement >= min_agreement and c["ndcg"] > b["ndcg"]
    return {"candidate": candidate, "nDCG@10": c["ndcg"], "latency vs " + baseline: f"{ratio}×",
            "top-5 agreement": top5_agreement, "verdict": "promote" if ok else "hold: fails the shadow check"}


def semver(change: str) -> str:
    return {"new training data, same features": "patch", "new features or architecture": "minor",
            "different input or output contract": "major"}[change]


# ------------------------------------------------------------------ 23 · Registry: aliases with evidence
EVIDENCE = ["eval report", "model card", "shadow report", "approval"]


class Registry:
    def __init__(self):
        self.aliases = {"production": "v7"}
        self.log = []

    def promote(self, version: str, evidence: dict, at: str = "") -> str:
        missing = [e for e in EVIDENCE if not evidence.get(e)]
        if missing:
            return f"refused: missing {', '.join(missing)}"
        self.aliases["previous"] = self.aliases["production"]
        self.aliases["production"] = version
        self.log.append((at, "production", version))
        return f"production → {version} (previous = {self.aliases['previous']}, kept warm)"

    def rollback(self, at: str = "") -> str:
        prev = self.aliases.get("previous")
        if not prev:
            return "nothing to roll back to"
        self.aliases["production"], self.aliases["previous"] = prev, self.aliases["production"]
        self.log.append((at, "production", prev))
        return f"production → {prev}: pods reload in ≈ 2 min (p95 convergence 2.6 min)"
