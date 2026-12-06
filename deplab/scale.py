"""Step 5 · Scale: Kubernetes (17), autoscaling (18), GPU serving (19)."""
from __future__ import annotations

import math

# ------------------------------------------------------------------ 17 · Kubernetes: requests, packing, PDBs
def pods_per_node(node_vcpu: float = 3.9, request_vcpu: float = 0.5) -> int:
    return int(node_vcpu // request_vcpu + 1e-9)


def right_size(pods: int = 30, node_vcpu: float = 3.9, before: float = 0.5, after: float = 0.4) -> dict:
    n_before = math.ceil(pods / pods_per_node(node_vcpu, before))
    n_after = math.ceil(pods / pods_per_node(node_vcpu, after))
    return {"pods per node (0.5 vCPU)": pods_per_node(node_vcpu, before),
            "pods per node (0.4 vCPU, from p95 use)": pods_per_node(node_vcpu, after),
            f"nodes for {pods} pods": f"{n_before} → {n_after}",
            "fewer nodes at scale": f"−{round((1 - pods_per_node(node_vcpu, before) / pods_per_node(node_vcpu, after)) * 100)} %"}


def pdb_may_move(replicas: int = 8, min_available: float = 0.8) -> int:
    """Kubernetes rounds a percentage minAvailable up, so this many pods may be evicted at once."""
    return replicas - math.ceil(replicas * min_available)


# ------------------------------------------------------------------ 18 · Autoscaling on in-flight requests
def pods_needed(rate: float, latency_s: float, per_pod: int = 6, cap: int = 30) -> int:
    """In-flight = rate × latency (Little's law); each pod handles per_pod at once; never above the cap."""
    return min(cap, math.ceil(rate * latency_s / per_pod))


def scaling_lag(metric_s: int = 30, decide_s: int = 15, pod_start_s: int = 40) -> int:
    return metric_s + decide_s + pod_start_s


SURGE_3_DEC = {"peak req/s": 95, "pods wanted": pods_needed(95, 2.1, cap=999), "cap": 30,
               "minutes at the cap": 9, "p95 (s)": 2.4,
               "why the cap": "the LLM quota: 30 pods × 6 in flight = 180 concurrent calls, the provider's limit"}


def headroom_needed(growth_per_min: float = 0.2, lag_s: int = 85) -> float:
    """Load can grow this much while new pods start (linear growth)."""
    return round(growth_per_min * lag_s / 60, 2)


# ------------------------------------------------------------------ 19 · GPU serving: memory, batching, cost
def kv_capacity(gpu_gb: float = 80, weights_gb: float = 16, util: float = 1.0, kb_per_token: float = 128) -> dict:
    free = gpu_gb * util - weights_gb
    tokens = free * 1e6 / kb_per_token
    return {"free for KV (GB)": round(free, 1), "tokens in cache": f"{round(tokens / 1000)} k",
            "4k-context conversations": int(tokens // 4096)}


def gpu_cost_per_m(tokens_s: float = 2_500, per_hour: float = 3.50) -> float:
    return round(per_hour / (tokens_s * 3600) * 1e6, 2)


BATCHING = [  # setting, pairs/s per GPU, p95 ms
    ("batch 1", 90, 12), ("batch 32", 480, 40), ("batch 32 + 10 ms wait", 700, 45), ("v8, batch 32", 230, 140)]


def gpus_for(peak_pairs_s: float = 1_800, per_gpu: float = 700) -> int:
    return math.ceil(peak_pairs_s / per_gpu)


def self_host_vs_api(gpus: int = 2, per_hour: float = 3.5, api_month: float = 2_500) -> dict:
    return {"self-hosted fallback ($ a month)": round(gpus * per_hour * 730, -2), "hosted API ($ a month)": api_month,
            "decision": "hosted for answers; self-host only the batched reranker"}
