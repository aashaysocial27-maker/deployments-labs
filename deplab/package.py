"""Step 1 · Package: Docker (1), Docker Compose (2), environment configs (6), Ollama for local models (20)."""
from __future__ import annotations



# ------------------------------------------------------------------ 1 · Docker: layers, pulls, the registry
LAYERS = [("slim OS", 43), ("python", 45), ("libs", 90), ("app 1.13", 2)]       # MB, the 180 MB image


def pull_seconds(size_mb: float, mb_per_s: float = 100, unpack_s_per_mb: float = 1.2 / 180) -> float:
    """Download plus unpack on a node that has nothing cached."""
    return round(size_mb / mb_per_s + size_mb * unpack_s_per_mb, 1)


def image_table() -> list[dict]:
    return [{"image": "old (1.2 GB)", "size MB": 1_200, "pull on a new node (s)": pull_seconds(1_200)},
            {"image": "slim, multi-stage", "size MB": 180, "pull on a new node (s)": pull_seconds(180)}]


def surge_pull(new_nodes: int = 3, image_mb: float = 180, base_cached: bool = False, app_mb: float = 2) -> int:
    """MB pulled when a surge adds nodes: each node pulls each distinct layer once, however many pods it runs."""
    return round(new_nodes * (app_mb if base_cached else image_mb))


def registry_storage(tags: int = 300, app_mb: float = 2, base_mb: float = 178, image_mb: float = 180) -> dict:
    shared = tags * app_mb + base_mb
    return {"tags": tags, "stored with shared layers (GB)": round(shared / 1000, 1),
            "if every image were stored whole (GB)": round(tags * image_mb / 1000)}


BUILD_TIMES = [("cold runner", 240), ("+ registry cache", 95), ("+ cache mounts", 62), ("code-only change", 48)]

# ------------------------------------------------------------------ 2 · Docker Compose: one stack per CI job
STACK_RAM_GB = {"api": 0.6, "postgres": 0.4, "redis": 0.1, "llm-stub": 0.1}


def compose_job(start_s: float = 25, tests_s: float = 150, teardown_s: float = 5, concurrent: int = 6) -> dict:
    ram = sum(STACK_RAM_GB.values())
    return {"one job (s)": start_s + tests_s + teardown_s, "RAM per stack (GB)": round(ram, 1),
            f"{concurrent} stacks at peak (GB)": round(ram * concurrent, 1),
            "flaky failures": "1 in 5 runs (shared env, no health waits) → 0 in 200 (own stack, up --wait)"}


TEST_TIERS = [("unit", "mock object", "$0", "1.5 min", "logic bugs"),
              ("integration", "cassette stub", "$0", "3 min", "wiring, schemas"),
              ("eval gate (5)", "production model", "$4", "3 min", "answer quality"),
              ("dev laptop", "Ollama 8B (20)", "$0", "live", "rough behaviour")]


def cassette(prompt_hash: str, store: dict) -> dict:
    """Integration tests replay recorded answers keyed by the prompt's hash; a new hash forces a gated re-record."""
    if prompt_hash in store:
        return {"result": "hit: replay", "answer": store[prompt_hash]}
    return {"result": "miss: re-record against the real model in a gated job; a human reviews the new answers"}


# ------------------------------------------------------------------ 6 · Environment configs: schema + policy
DEV = {"model_timeout_s": 10, "replicas_min": 1, "log_level": "debug", "retries": 2,
       "llm_api_secret": "vault:llm/dev", "prompt_channel": "dev"}
STAGING = {"model_timeout_s": 10, "replicas_min": 2, "log_level": "info", "retries": 2,
           "llm_api_secret": "vault:llm/staging", "prompt_channel": "canary"}
PROD = {"model_timeout_s": 10, "replicas_min": 3, "log_level": "info", "retries": 2,
        "llm_api_secret": "vault:llm/prod", "prompt_channel": "prod"}
PROD_25_NOV = dict(PROD, model_timeout_s=5)       # the change the nightly diff caught

SCHEMA = {"model_timeout_s": (1, 60), "replicas_min": (1, 30), "retries": (0, 3)}


def check_config(envs: dict) -> list[str]:
    """Schema ranges per environment, then the cross-environment policy rules. Returns what failed."""
    failed = []
    for name, cfg in envs.items():
        for key, (lo, hi) in SCHEMA.items():
            if key in cfg and not lo <= cfg[key] <= hi:
                failed.append(f"{name}: {key} = {cfg[key]} outside {lo}-{hi}")
    prod, stg = envs["prod"], envs["staging"]
    rules = [("prod timeout >= staging", prod["model_timeout_s"] >= stg["model_timeout_s"]),
             ("prod replicas >= 3", prod["replicas_min"] >= 3),
             ("no debug logs in prod", prod["log_level"] != "debug"),
             ("secrets are vault references", all(str(v).startswith("vault:") for k, v in prod.items()
                                                  if k.endswith("_secret"))),
             ("same keys everywhere", len({frozenset(c) for c in envs.values()}) == 1)]
    return failed + [r for r, ok in rules if not ok]


INCIDENTS_2026 = [("code change", 5), ("config change", 5), ("model / prompt", 2), ("dependency / cloud", 2)]
POLICY_CATCHES = [("prod timeout ≥ staging", "1 (MODEL_TIMEOUT_S)"), ("prod replicas ≥ 3", "1"),
                  ("no debug logging in prod", "2"), ("secrets are vault references", "1 (pasted key)"),
                  ("same keys in every env", "3"), ("retries ≤ 3 (schema range)", "1")]


def config_incidents() -> dict:
    return {"before CI policy": "≈ 1 a month", "after schema + env-diff policy": "2 in 7 months",
            "change": f"−{round((1 - (2 / 7) / 1) * 100, -1):.0f} %"}


# ------------------------------------------------------------------ 20 · Ollama: memory and the self-host maths
def kv_bytes_per_token(layers: int = 32, kv_heads: int = 8, head_dim: int = 128, bytes_each: int = 2) -> int:
    """Keys and values (×2), per layer, per KV head, per dimension: an 8B model with grouped-query attention."""
    return 2 * layers * kv_heads * head_dim * bytes_each


def conversation_gb(context_tokens: int = 8_192, per_token: int | None = None) -> float:
    per_token = per_token or kv_bytes_per_token()
    return round(context_tokens * per_token / 2 ** 30, 2)


def self_host_cost(gpu_per_hour: float = 1.00, tokens_per_s: float = 1_500, busy: float = 0.30,
                   seconds_a_month: float = 2.6e6) -> dict:
    month = gpu_per_hour * 730
    tokens = tokens_per_s * busy * seconds_a_month
    return {"GPU a month ($)": round(month), "tokens a month (B)": round(tokens / 1e9, 2),
            "$ per 1 M tokens": round(month / tokens * 1e6, 2)}


WHERE_MODELS_RUN = [("Ollama on a laptop", "development, demos", "$0 marginal", "no"),
                    ("shared dev GPU", "longer experiments", "$730 a month", "no"),
                    ("hosted API", "production answers", "per token", "yes (contract)"),
                    ("self-hosted vLLM (19)", "fallback, residency", "$0.4-0.6 per 1 M at scale", "no")]

BENCH_2_DEC = [{"model": "local 8B (Ollama)", "smoke cases passed": "43 / 50", "tokens / s": 30},
               {"model": "production model", "smoke cases passed": "48 / 50", "tokens / s": "-"}]


def laptop_fits(params_b: float = 8, bits: int = 4, gpu_gb: float = 8, context: int = 8_192) -> dict:
    weights = params_b * bits / 8
    kv = conversation_gb(context)
    return {"weights (GB)": weights, "KV cache at 8k (GB)": kv, "total (GB)": round(weights + kv, 2),
            "fits an 8 GB laptop GPU": weights + kv <= gpu_gb}


