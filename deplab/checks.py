"""Checks for the ✏️ exercises. Each prints ✅ or ❌ with a hint and returns the function to use next: yours if it
passed, else the reference one, so "Run all" always works and later cells still teach."""
from __future__ import annotations

import math


def _ok(msg):
    print("✅", msg)


def _fail(msg, hint):
    print("❌", msg)
    print("   Hint:", hint)
    print("   Using the reference version so the rest of the notebook runs.")


def _safe(fn, *a):
    try:
        return fn(*a), None
    except NotImplementedError:
        return None, "not written yet (it raises NotImplementedError)"
    except Exception as e:  # show learners their error without stopping the notebook
        return None, f"{type(e).__name__}: {e}"


def _same(got, want, close):
    if close is None or got is None:
        return got == want
    return isinstance(got, (int, float)) and abs(got - want) <= close


def _run(fn, ref, cases, name, hint, close=None):
    for args in cases:
        got, err = _safe(fn, *args)
        want = ref(*args)
        if err or not _same(got, want, close):
            _fail(f"{name}{args if len(str(args)) < 120 else ''}: " + (err or f"got {got!r}, expected {want!r}"), hint)
            return ref
    _ok(f"{name} works on {len(cases)} cases.")
    return fn


# ------------------------------------------------------------------ Lab 0 · failed changes a week
def ref_failed_per_week(deploys: float, change_failure_rate: float) -> float:
    return round(deploys * change_failure_rate, 2)


def check_failed_per_week(fn):
    return _run(fn, ref_failed_per_week, [(12, 0.04), (30, 0.15), (1, 0.5), (0, 0.04)], "failed_per_week",
                "deploys × change failure rate, rounded to 2 places.", close=0.005)


# ------------------------------------------------------------------ Lab 1 · cross-environment policy
def ref_policy_failures(prod: dict, staging: dict) -> list:
    out = []
    if prod["model_timeout_s"] < staging["model_timeout_s"]:
        out.append("prod timeout >= staging")
    if prod["replicas_min"] < 3:
        out.append("prod replicas >= 3")
    if prod["log_level"] == "debug":
        out.append("no debug logs in prod")
    return out


def check_policy_failures(fn):
    base = {"model_timeout_s": 10, "replicas_min": 3, "log_level": "info"}
    cases = [(base, base), (dict(base, model_timeout_s=5), base), (dict(base, replicas_min=2, log_level="debug"), base),
             (dict(base, model_timeout_s=5, replicas_min=1, log_level="debug"), base), (dict(base, model_timeout_s=20), base)]
    return _run(fn, ref_policy_failures, cases, "policy_failures",
                "Check the three rules in order and append the rule's name (exactly as written) when it fails.")


# ------------------------------------------------------------------ Lab 2 · flaky runs and McNemar
def ref_flaky_fail(n_tests: int, p_flaky: float) -> float:
    return round(1 - (1 - p_flaky) ** n_tests, 3)


def check_flaky_fail(fn):
    return _run(fn, ref_flaky_fail, [(600, 0.001), (600, 0.0001), (600, 0.0005), (1, 0.5), (100, 0.0)], "flaky_fail",
                "1 − (1 − p)ⁿ: the chance at least one of n tests fails spuriously; round to 3 places.", close=0.001)


def ref_mcnemar_p(b: int, c: int) -> float:
    n = b + c
    return round(sum(math.comb(n, k) for k in range(b, n + 1)) / 2 ** n, 3)


def check_mcnemar_p(fn):
    return _run(fn, ref_mcnemar_p, [(12, 6), (2, 12), (9, 1), (5, 5), (3, 0)], "mcnemar_p",
                "Sum math.comb(b + c, k) for k from b to b + c, divide by 2 ** (b + c), round to 3 places.", close=0.001)


# ------------------------------------------------------------------ Lab 3 · is the gain real?
def ref_real_gain(mean_new: float, sd_new: float, mean_old: float, sd_old: float, k: float = 3) -> bool:
    return mean_new - mean_old > k * math.sqrt(sd_new ** 2 + sd_old ** 2)


def check_real_gain(fn):
    return _run(fn, ref_real_gain, [(0.810, 0.003, 0.780, 0.004), (0.805, 0.004, 0.800, 0.004),
                                    (0.80, 0.0, 0.79, 0.0), (0.78, 0.004, 0.80, 0.004), (0.82, 0.01, 0.80, 0.01)],
                "real_gain", "Pooled sd = √(sd_new² + sd_old²); real when the gain is bigger than k × pooled.")


# ------------------------------------------------------------------ Lab 4 · end-to-end availability
def ref_end_to_end(parts: list) -> float:
    out = 1.0
    for p in parts:
        out *= 1 - (1 - p[0]) ** p[1] if isinstance(p, tuple) else p
    return round(out, 4)


def check_end_to_end(fn):
    cases = [([(0.995, 3), 0.9995, 0.999, 0.9999],), ([0.99, 0.99],), ([(0.9, 2)],), ([0.999],), ([(0.995, 1), 0.9995],)]
    return _run(fn, ref_end_to_end, cases, "end_to_end",
                "Multiply everything together; a tuple (a, n) means n copies, any one enough: 1 − (1 − a)ⁿ. Round to 4.",
                close=0.0001)


# ------------------------------------------------------------------ Lab 5 · pods needed
def ref_pods_needed(rate: float, latency_s: float, per_pod: int = 6, cap: int = 30) -> int:
    return min(cap, math.ceil(rate * latency_s / per_pod))


def check_pods_needed(fn):
    return _run(fn, ref_pods_needed, [(40, 2.0), (95, 2.1), (60, 2), (12, 1.9), (10, 0.6), (0, 2)], "pods_needed",
                "In flight = rate × latency; divide by per_pod and round UP (math.ceil); never above cap.")


# ------------------------------------------------------------------ Lab 6 · canary sample size
def ref_canary_n(p1: float, p2: float) -> int:
    return math.ceil(7.85 * (p1 * (1 - p1) + p2 * (1 - p2)) / (p2 - p1) ** 2)


def check_canary_n(fn):
    return _run(fn, ref_canary_n, [(0.01, 0.02), (0.01, 0.015), (0.05, 0.10), (0.2, 0.3)], "canary_n",
                "7.85 × (p1(1 − p1) + p2(1 − p2)) ÷ (p2 − p1)², rounded UP with math.ceil.", close=1)


# ------------------------------------------------------------------ Lab 7 · error budget spent
def ref_budget_used(burn: float, hours: float) -> float:
    return round(burn * hours / 720, 4)


def check_budget_used(fn):
    return _run(fn, ref_budget_used, [(14.4, 1), (6, 6), (3, 72), (16, 0.2), (10, 2), (1, 720)], "budget_used",
                "burn rate × hours ÷ 720 (the hours in 30 days), rounded to 4 places.", close=0.0001)


# ------------------------------------------------------------------ Capstone · within budget?
def ref_release_ok(stage_minutes: list, stage_dollars: list, max_hours: float = 5.0, max_dollars: float = 150.0) -> bool:
    return sum(stage_minutes) <= max_hours * 60 and sum(stage_dollars) <= max_dollars


def check_release_ok(fn):
    cases = [([9, 3, 0, 125, 6, 75, 60], [0.3, 4, 140, 0, 0.1, 1.5, 0]), ([9, 3, 400], [0.3, 4, 0]),
             ([60, 60], [100, 51]), ([300], [150])]
    return _run(fn, ref_release_ok, cases, "release_ok", "Both totals within the budget: sum(minutes) ≤ max_hours × 60 "
                "and sum(dollars) ≤ max_dollars.")
