"""Step 2 · Automate: CI/CD (3), GitHub Actions (4), dependency scanning (27), image scanning (26),
prompt versioning (12), eval gates in CI (5)."""
from __future__ import annotations

import hashlib
import json
import time
from math import comb

from llmlab import providers

from . import world

# ------------------------------------------------------------------ 3 · CI/CD: the critical path and flaky tests
PIPELINE = {  # stage: (minutes, depends on)
    "lint + unit": (1.5, []),
    "build": (1.5, ["lint + unit"]),
    "scans": (1.0, ["build"]),
    "integration": (2.5, ["build"]),
    "eval gate": (3.0, ["build"]),
    "staging": (2.5, ["scans", "integration", "eval gate"]),
}


def critical_path(stages: dict = PIPELINE) -> dict:
    """Earliest finish of every stage; the longest chain sets the pipeline's time."""
    finish, via = {}, {}
    for s in stages:                                  # stages are listed after their dependencies
        mins, deps = stages[s]
        start = max((finish[d] for d in deps), default=0.0)
        via[s] = max(deps, key=lambda d: finish[d]) if deps else None
        finish[s] = start + mins
    end = max(finish, key=finish.get)
    path, s = [], end
    while s:
        path.append(s)
        s = via[s]
    return {"minutes": finish[end], "path": " → ".join(reversed(path)),
            "off the path": [s for s in stages if s not in path]}


def flaky_run_failure(n_tests: int, p_flaky: float) -> float:
    """Chance that at least one of n independent tests fails spuriously."""
    return round(1 - (1 - p_flaky) ** n_tests, 3)


def dora(deploys_week: float = 12, change_failure_rate: float = 0.04) -> dict:
    return {"deploys a week": deploys_week, "change failure rate": f"{change_failure_rate:.0%}",
            "failed changes a week": round(deploys_week * change_failure_rate, 2), "lead time (median)": "3 h",
            "MTTR (median)": "18 min"}


LEAD_TIME = [("review wait", 126), ("CI", 9), ("canary", 75)]

# ------------------------------------------------------------------ 4 · GitHub Actions: runners and OIDC
def runner_load(jobs_per_10_min: float = 12, job_minutes: float = 4, runner_minutes_month: int = 5_000,
                price_per_min: float = 0.008) -> dict:
    return {"busy runners at peak": round(jobs_per_10_min / 10 * job_minutes, 1),
            "hosted cost a month ($)": round(runner_minutes_month * price_per_min),
            "OIDC token lifetime": "5 min", "deploy role session": "1 h"}


def trust_policy(sub: str) -> str:
    """The cloud role trusts only production-environment jobs from this repository."""
    return "assume role" if sub == "repo:examplebank/helpdesk:environment:production" else "refused"


# ------------------------------------------------------------------ 27 · Dependency scanning: from 60 to 1
FUNNEL = [("raw advisories", 60), ("with a fixed version", 42), ("CVSS ≥ 7", 18), ("reachable from our code", 5),
          ("exploited (KEV) or EPSS > 0.1", 1)]

FINDINGS = [  # package, cve, cvss, epss, reachable, in KEV
    {"package": "PyYAML 5.3", "cve": "CVE-2020-1747", "cvss": 9.8, "epss": 0.15, "reachable": True, "kev": False},
    {"package": "lxml 4.6", "cve": "CVE-2021-28957", "cvss": 6.1, "epss": 0.01, "reachable": False, "kev": False},
    {"package": "requests 2.25", "cve": "CVE-2023-32681", "cvss": 6.1, "epss": 0.02, "reachable": True, "kev": False},
    {"package": "urllib3 1.26.4", "cve": "CVE-2021-33503", "cvss": 7.5, "epss": 0.03, "reachable": False, "kev": False},
    {"package": "jinja2 2.11", "cve": "CVE-2024-22195", "cvss": 5.4, "epss": 0.01, "reachable": True, "kev": False},
]


def priority(f: dict, vex: set = frozenset()) -> str:
    """Rank by exploitation and reachability, not CVSS alone. VEX: a reviewed 'not affected' statement."""
    if f["cve"] in vex:
        return "none (VEX: not affected)"
    if f["kev"] or (f["reachable"] and f["epss"] > 0.1):
        return "P0: blocks merges, fix in 24 h"
    if f["reachable"] and f["cvss"] >= 7:
        return "P1: fix this sprint"
    if f["cvss"] >= 7:
        return "P2: upgrade when convenient"
    return "P3: batch with routine updates"


def triage_hours(raw: int = 60, raw_min: float = 15, prioritised: int = 6, prioritised_min: float = 30) -> dict:
    return {"triage everything (h a month)": raw * raw_min / 60,
            "triage the prioritised few (h a month)": prioritised * prioritised_min / 60}


# ------------------------------------------------------------------ 26 · Image scanning: rescans and admission
def rescan(services: int = 9, live_each: int = 3, rollback_kept: int = 20, seconds_each: float = 20) -> dict:
    digests = services * live_each + rollback_kept
    return {"digests to rescan nightly": digests, "minutes": round(digests * seconds_each / 60)}


def admit(image: dict) -> tuple[bool, str]:
    """What the cluster's admission policy checks before a pod may start."""
    if not image.get("signed_by_ci"):
        return False, "no keyless signature from the build-sign-deploy workflow"
    if image.get("provenance_repo") != "https://github.com/examplebank/helpdesk":
        return False, "SLSA provenance names another repository"
    if "@sha256:" not in image.get("ref", ""):
        return False, "deploy by digest, not by tag"
    return True, "admitted; digest pinned"


IMAGES = {
    "1.13.0 from CI": {"ref": "reg/helpdesk-api@sha256:4be1…", "signed_by_ci": True,
                       "provenance_repo": "https://github.com/examplebank/helpdesk"},
    "hand-built on a laptop": {"ref": "reg/helpdesk-api@sha256:77aa…", "signed_by_ci": False},
    "CI image, deployed as :latest": {"ref": "reg/helpdesk-api:latest", "signed_by_ci": True,
                                      "provenance_repo": "https://github.com/examplebank/helpdesk"},
}

# ------------------------------------------------------------------ 12 · Prompt versioning: content-addressed bundles
def bundle(template: str, model_id: str = "claude-haiku", tools: tuple = ("find_transactions", "create_dispute"),
           params: dict | None = None) -> dict:
    return {"template": template, "model_id": model_id, "tools": list(tools),
            "params": params or {"temperature": 0, "max_tokens": 300}}


def bundle_hash(b: dict) -> str:
    """Change the template, the model, a tool or a parameter and the hash changes: that's what 'version' means."""
    return hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest()[:16]


class PromptRegistry:
    """Channels (dev, canary, prod, previous) point at bundle hashes; moving prod needs an eval report for that hash."""

    def __init__(self):
        self.bundles, self.channels, self.reports, self.log = {}, {}, {}, []

    def add(self, b: dict) -> str:
        h = bundle_hash(b)
        self.bundles[h] = b
        return h

    def record_eval(self, h: str, verdict: str):
        self.reports[h] = verdict

    def move(self, channel: str, h: str, who: str) -> str:
        if channel == "prod" and self.reports.get(h) != "PASS":
            return f"refused: no passing eval report for {h}"
        if channel == "prod" and "prod" in self.channels:
            self.channels["previous"] = self.channels["prod"]
        self.channels[channel] = h
        self.log.append((channel, h, who))
        return f"{channel} → {h}"

    def resolve(self, channel: str) -> dict:
        return self.bundles[self.channels[channel]]


def prompt_traffic(prompts: int = 9, pods: int = 24, lookups_per_min: int = 2, replies: int = 1_000_000,
                   hash_bytes: int = 8, cache_ttl_s: int = 30, in_flight_s: int = 3) -> dict:
    return {"registry reads a minute": prompts * pods * lookups_per_min,
            "hash logged per reply (MB a day)": replies * hash_bytes / 1e6,
            "prompt rollback takes (s)": cache_ttl_s + in_flight_s}


# ------------------------------------------------------------------ 5 · Eval gates: paired, with critical cases
def mcnemar_p(b: int, c: int) -> float:
    """One-sided exact McNemar: if the change were harmless, regressions b of the b + c changed cases would be a fair
    coin. Chance of b or more."""
    n = b + c
    return round(sum(comb(n, k) for k in range(b, n + 1)) / 2 ** n, 3)


def gate(b: int, c: int, critical_fails: int = 0, noise_b: int = 5, alpha: float = 0.05) -> str:
    if critical_fails:
        return f"BLOCK: {critical_fails} critical cases fail"
    if b > noise_b and mcnemar_p(b, c) < alpha:
        return "BLOCK: significantly worse"
    if b > noise_b:
        return "RERUN with more seeds: more regressions than the noise floor, not yet significant"
    return "PASS"


PAIRED = {"v13-draft": {"both pass": 160, "regressed (b)": 12, "improved (c)": 6, "both fail": 22,
                        "critical fails": 14},
          "v13": {"both pass": 166, "regressed (b)": 2, "improved (c)": 12, "both fail": 20, "critical fails": 0}}

SUITES = [("smoke", 200, "1", "$4", "3 min", "every prompt or model PR"),
          ("full", 2_400, "3 seeds", "$140", "25 min", "nightly and before releases"),
          ("online", "300 a step", "live", "$1.50", "during the canary", "each canary step (14)")]


def kappa(table=((221, 9), (11, 59))) -> float:
    """Judge vs 300 human labels: agreement beyond chance."""
    (a, b), (c, d) = table
    n = a + b + c + d
    po = (a + d) / n
    pe = ((a + b) * (a + c) + (c + d) * (b + d)) / n ** 2
    return round((po - pe) / (1 - pe), 2)


SYSTEM = {"v12": world.PROMPT_V12, "v13": world.PROMPT_V13}


def ask(version: str, model: str = "offline", session: dict | None = None) -> dict:
    """Asha's question with prompt v12 or v13. Offline (or without a key) the recorded answer is replayed."""
    if model != "offline":
        t0 = time.time()
        r = providers.run(model, providers.Request(user=world.ASHA, system=SYSTEM[version], max_tokens=200), session)
        if r.provider != "offline" and r.text:
            return {"answer": r.text.strip(), "by": r.provider, "seconds": round(time.time() - t0, 1)}
    return {"answer": world.CASSETTE[version], "by": "cassette (recorded answer)", "seconds": 0.0}


def grade(answer: str) -> dict:
    """The critical case: the refund time must match POL-12 §3."""
    a = answer.lower()
    ok = "5 working days" in a or "five working days" in a
    return {"critical: refund time": "pass" if ok else "FAIL", "mentions dispute ID": "DR-" in answer}
