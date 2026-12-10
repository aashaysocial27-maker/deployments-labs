"""Capstone · the deployment platform: a release budget, a monthly plan, a decision register and an incident playbook.

Switch a lever off and see what you save and what you stop catching. All prices are illustrative.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class Design:
    paired_eval_gate: bool = True      # 5: full paired eval (2,400 × 3) on every release candidate
    canary_analysis: bool = True       # 14: steps sized by power, baseline arm, automatic abort
    provenance: bool = True            # 26: signature + SLSA provenance checked at admission
    change_annotations: bool = True    # 11: every deploy, flag, prompt and alias move on the dashboards
    shadow_check: bool = True          # 22: 24 h shadow before a model alias moves
    right_sizing: bool = True          # 17: requests from p95 use (0.5 → 0.4 vCPU)
    autoscaling: bool = True           # 18: KEDA on in-flight requests, instead of sizing for peak
    gpu_batching: bool = True          # 19: batch 32 + 10 ms wait for the reranker
    artefact_retention: bool = True    # 24: keep models and runs that matter, expire the rest


def release(d: Design = Design()) -> list[dict]:
    rows = [{"stage": "Pipeline: lint, unit, build, scans, integration", "minutes": 9, "$": 0.30, "concepts": "5, 6, 7, 8"},
            {"stage": "Smoke eval (200 cases)", "minutes": 3, "$": 4.00, "concepts": "10, 9"}]
    if d.paired_eval_gate:
        rows.append({"stage": "Full paired eval (2,400 × 3), runs during review", "minutes": 0, "$": 140.00,
                     "concepts": "10"})
    rows += [{"stage": "Review and approval", "minutes": 125, "$": 0.00, "concepts": "5"},
             {"stage": "Staging deploy + checks", "minutes": 6, "$": 0.10, "concepts": "3, 21"}]
    if d.canary_analysis:
        rows.append({"stage": "Canary 1 → 10 → 50 % with analysis", "minutes": 75, "$": 1.50, "concepts": "23, 24"})
    rows.append({"stage": "100 % and watch for an hour", "minutes": 60, "$": 0.00, "concepts": "25, 26, 27"})
    rows.append({"stage": "Total for one release", "minutes": sum(r["minutes"] for r in rows),
                 "$": round(sum(r["$"] for r in rows), 2), "concepts": ""})
    return rows


def hours(rows: list[dict]) -> float:
    return round(rows[-1]["minutes"] / 60, 1)


def monthly(d: Design = Design()) -> list[dict]:
    api = 2_100 * (1 if d.right_sizing else 2_700 / 2_100) / (1 if d.autoscaling else 0.65)
    rows = [("API pods (18, 19)", "24 pods at peak, 9 at night" if d.autoscaling else "sized for peak all day", api),
            ("Reranker GPUs (20)", "3 GPUs, batched" if d.gpu_batching else "batch 1-32, no wait",
             1_650 * (1 if d.gpu_batching else 700 / 480)),
            ("Other GPU: training, evals (20, 11)", "nightly retrain, 2-slot pool", 1_650),
            ("Postgres, multi-AZ (16)", "primary + standby", 900),
            ("Network, load balancers (16)", "3 zones", 600),
            ("LLM API (20)", "1 M replies a day", 2_500),
            ("Functions and queue (17)", "dispute events", 230),
            ("Storage: images, models, runs (1, 14, 12)", "with retention" if d.artefact_retention
             else "+2.6 TB a month, a year in", 570 if d.artefact_retention else 1_290),
            ("CI and evals (5, 10)", "≈ 30 runs a day + nightly full eval" if d.paired_eval_gate else "smoke only",
             600 if d.paired_eval_gate else 180)]
    out = [{"component": c, "volume": v, "$ a month": round(x)} for c, v, x in rows]
    out.append({"component": "Total", "volume": "people are the rest", "$ a month": sum(r["$ a month"] for r in out)})
    return out


BLIND_SPOTS = {
    "paired_eval_gate": "v13-draft's 14 critical failures (the '3 days' answer) would reach the canary",
    "canary_analysis": "a 1 % → 2 % error rise reaches every customer before anyone can tell it from noise",
    "provenance": "a hand-built or tampered image can start in production",
    "change_annotations": "the page shows slow replies but not what changed: 'decide' grows from 6 min to ≈ 25",
    "shadow_check": "a model 3.1× slower (v8 on 3 December) moves to 'production' unseen",
    "right_sizing": "nothing more is caught: ≈ 22 % more API nodes",
    "autoscaling": "nothing more is caught: you pay for peak all day",
    "gpu_batching": "nothing more is caught: the reranker needs more GPUs for the same peak",
    "artefact_retention": "nothing more is caught: storage grows by 2.6 TB a month",
}


def blind_spots(d: Design) -> list[dict]:
    off = [k for k in BLIND_SPOTS if not getattr(d, k)]
    return [{"lever off": k, "what you lose": BLIND_SPOTS[k]} for k in off] or \
        [{"lever off": "none", "what you lose": "nothing: every lever is on"}]


def compare(d: Design) -> dict:
    base = Design()
    return {"release hours (deck)": hours(release(base)), "release hours (yours)": hours(release(d)),
            "release $ (deck)": release(base)[-1]["$"], "release $ (yours)": release(d)[-1]["$"],
            "$ a month (deck)": monthly(base)[-1]["$ a month"], "$ a month (yours)": monthly(d)[-1]["$ a month"],
            "safety checks off": sum(1 for k in list(BLIND_SPOTS)[:5] if not getattr(d, k))}


DECISIONS = [
    (1, "Digest-pinned, reproducible, multi-stage images"), (2, "One Compose project per CI job; cassette LLM"),
    (6, "Schema + cross-env policy; secrets as references"), (20, "Pinned Ollama for dev; release evals on prod model"),
    (3, "Merge queue; ≤ 10 min critical path; quarantine"), (4, "OIDC by sub claim; reusable workflows; SHA pins"),
    (27, "KEV / EPSS / reachability; P0 blocks; VEX"), (26, "Provenance + signature at admission; rescans"),
    (12, "Content-addressed bundles; channels need evals"), (5, "Critical cases + McNemar over a noise floor"),
    (25, "Dataset triggers; partitions; GPU pool; SLAs"), (24, "5-seed runs; required tags; fixed eval sets"),
    (22, "Semantic versions; model cards; 24 h shadow"), (23, "Evidence-checked aliases; warm 'previous'"),
    (9, "6 stacks; conftest policy; cost diff; CI apply"), (7, "1 region, 3 zones; LLM fallback; game days"),
    (8, "Queue in front; conditional-write idempotency"), (17, "Requests from p95; PDB 80 %; priorities"),
    (18, "KEDA on in-flight; cap from LLM quota"), (19, "Hosted LLM; batched self-hosted reranker"),
    (16, "N/N+1 compatible; expand / contract"), (15, "Blue/green only for swaps; warm + analyse"),
    (14, "Steps sized by power; baseline arm; quality"), (21, "OpenFeature; stable hashing; kill switches"),
    (10, "Local readiness; liveness = process; shed"), (11, "Multi-window burn-rate pages; annotations"),
    (13, "One rollback tool; reversibility labels; drills"),
]


def decisions() -> list[dict]:
    from . import concepts
    return [{"concept": f"Deploy {i} · {concepts.CONCEPTS[i][0]}", "step": concepts.CONCEPTS[i][1], "decision": t}
            for i, t in DECISIONS]


PLAYBOOK = [
    ("Latency jumps right after a change", "dashboard change annotations", "11, 13", "roll back that change via the rollback tool"),
    ("Pods restart in waves", "liveness failures, OOMKilled events", "10, 17", "remove dependency checks from liveness; raise limits"),
    ("All pods unready at once", "readiness reasons, shared dependency", "10", "make readiness local; shed load with 429"),
    ("At maxReplicas, errors rising", "in-flight per pod, LLM 429s", "18, 19", "check downstream quota; queue, don't scale"),
    ("Pods pending for minutes", "unschedulable events, node pool max", "17, 9", "raise pool max via reviewed plan; headroom"),
    ("Canary aborted", "analysis run: which metric, which cohort", "14", "keep stable; reproduce with the aborted digest"),
    ("Some users see old answers", "replies by prompt bundle hash", "12, 21", "check channel, cache TTL and flag bucket"),
    ("New model slower than expected", "shadow p95 ratio, model card", "22, 23", "move alias to 'previous'; add load test"),
    ("Pod refused at admission", "Kyverno event: signature / provenance", "26", "rebuild through CI; never bypass"),
    ("Queue age growing", "oldest message age, throttles, DLQ", "8", "raise reserved concurrency within quota"),
    ("Infra plan wants to destroy data", "plan JSON, conftest deny", "9", "moved block; deletion protection"),
    ("Critical CVE announced", "SBOM query across live + rollback", "27, 26", "rebuild on patched base; canary"),
]


def playbook() -> list[dict]:
    return [{"symptom": s, "check first": c, "concepts": k, "first fix": f} for s, c, k, f in PLAYBOOK]


def triage(symptom: str) -> dict:
    words = set(symptom.lower().replace(",", " ").split())
    best = max(PLAYBOOK, key=lambda r: len(words & set(r[0].lower().replace(",", " ").split())))
    from . import concepts
    return {"symptom": best[0], "check first": best[1],
            "concepts": [concepts.name(int(i)) for i in best[2].split(", ")], "first fix": best[3]}


def save(d: Design, path: str | Path = "deploy_design.json", notes: str = "") -> Path:
    p = Path(path)
    p.write_text(json.dumps({"design": asdict(d), "release": release(d), "monthly": monthly(d),
                             "blind spots": blind_spots(d), "compare": compare(d), "notes": notes},
                            indent=2, ensure_ascii=False))
    return p
