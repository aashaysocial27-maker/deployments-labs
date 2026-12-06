"""Lab 0 · From AI Security to deployment: the assistant is built, tested and defended; now ship a change safely."""
from __future__ import annotations

from . import automate, world

WHAT_CHANGES = [
    ("The question", "can someone break it?", "can we change it safely, every day?"),
    ("The unit of work", "an attack that must fail", "a change: code, config, prompt or model"),
    ("The headline numbers", "attack success rate", "deploys a week, change failure rate, time to recover"),
    ("A failure costs", "data or money", "a bad answer to many customers until it's rolled back"),
    ("Where it's decided", "guards, tokens, sandboxes", "pipelines, registries, canaries, alerts"),
    ("When it's done", "never: new attacks arrive", "never: about 12 releases a week"),
]


def what_changes() -> list[dict]:
    return [{"": a, "Security track": b, "Deployment track": c} for a, b, c in WHAT_CHANGES]


def one_change() -> dict:
    """PR #4412 in one line each: what Asha hears before and after."""
    return {"PR": f"#{world.PR['number']} by {world.PR['author']}: {world.PR['title']}",
            "Asha asks": world.ASHA,
            "v12 answers": world.CASSETTE["v12"], "v13 answers": world.CASSETTE["v13"],
            "the critical case (v12)": automate.grade(world.CASSETTE["v12"])["critical: refund time"],
            "the critical case (v13)": automate.grade(world.CASSETTE["v13"])["critical: refund time"]}


def anatomy() -> list[dict]:
    return [{"step": f"{n} · {t}", "what happens to PR #4412": w, "takes": d} for n, t, w, d in world.ANATOMY]


def failed_per_week(deploys: float, change_failure_rate: float) -> float:
    return round(deploys * change_failure_rate, 2)


def scale() -> list[dict]:
    return [{"what": k, "value": f"{v:,}" if isinstance(v, int) else v} for k, v in world.SCALE.items()]


JOURNEY = [
    (1, "Package", "one image, digest-pinned; the same settings schema in dev, staging and prod", "1, 2, 6, 20"),
    (2, "Automate", "tests, scans, prompt v13 hashed, the eval gate passes: v12's critical case fails, v13's passes",
     "3, 4, 27, 26, 12, 5"),
    (3, "Models", "the reranker that ranks policy chunks comes from the 'production' alias", "25, 24, 22, 23"),
    (4, "Cloud", "Terraform-built cluster in 3 zones; dispute events go through a queue", "9, 7, 8"),
    (5, "Scale", "pods sized from p95 use; KEDA adds pods at peaks up to the LLM quota", "17, 18, 19"),
    (6, "Release", "v13 at 1 % → 10 % → 50 % → 100 %; the new dispute flow behind a flag", "16, 15, 14, 21"),
    (7, "Operate", "probes, burn-rate alerts with change annotations; rollback in minutes", "10, 11, 13"),
]


def journey() -> list[dict]:
    return [{"step": f"{n} · {t}", "for PR #4412": what, "concepts": c} for n, t, what, c in JOURNEY]
