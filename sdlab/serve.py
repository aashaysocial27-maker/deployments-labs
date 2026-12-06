"""Step 4 · Serve the model: throughput vs latency (SD 21), vLLM (SD 22), continuous batching (SD 23),
PagedAttention (SD 24) and speculative decoding (SD 25).

A small model of one GPU running HelpDesk's 8B triage model, in plain Python and numpy, so it runs anywhere. The
numbers are the decks' illustrative ones: 80 tokens a second for one conversation alone; 50 each, 1,600 in total,
with 32 at once.

    from sdlab import serve
    serve.batch_curve()                  # per-user speed vs GPU throughput, batch 1..64
    serve.batching("continuous")         # static vs continuous batching
    serve.kv_memory()                    # reserved blocks vs pages: conversations per GPU
    serve.speculative(alpha=0.7, k=4)    # tokens per big-model step, and the speed-up
"""
from __future__ import annotations

import heapq
import math
import random

STEP_BASE = 0.01226               # seconds per decode step with one conversation (≈ 80 tokens/s)
STEP_PER_SEQ = 0.000242           # extra seconds per step for each extra conversation in the batch
PREFILL_TPS = 12_000              # prompt tokens read per second


def step_time(batch: int) -> float:
    """One decode step writes one token for every conversation in the batch."""
    return STEP_BASE + STEP_PER_SEQ * (max(batch, 1) - 1)


def batch_curve(sizes=(1, 2, 4, 8, 16, 32, 48, 64)) -> list[dict]:
    return [{"conversations at once": b, "tokens/s each user sees": round(1 / step_time(b)),
             "tokens/s the GPU makes": round(b / step_time(b)),
             "a 130-token reply takes (s)": round(130 * step_time(b), 1)} for b in sizes]


def workload(n: int = 400, per_second: float = 4, seed: int = 0) -> list[tuple[float, int, int]]:
    """(arrival, prompt tokens, output tokens): short classifications and long replies mixed."""
    rnd = random.Random(seed)
    t, out = 0.0, []
    for _ in range(n):
        t += rnd.expovariate(per_second)
        out.append((t, rnd.randint(300, 1500), rnd.choice([8, 20, 60, 130, 130, 250, 400])))
    return out


def batching(mode: str = "continuous", max_batch: int = 32, n: int = 400, per_second: float = 4,
             seed: int = 0) -> dict:
    """Static: a batch starts together and finishes when its longest reply is done; newcomers wait for the next
    batch. Continuous (what vLLM does): a request joins at the next step and leaves the moment it's done."""
    reqs = workload(n, per_second, seed)
    t, i = 0.0, 0
    waiting: list = []
    running: list = []                     # [remaining tokens, request index]
    first, done = {}, {}
    busy_steps, tokens_made = 0, 0
    while len(done) < n:
        while i < n and reqs[i][0] <= t:
            waiting.append(i)
            i += 1
        admit = (mode == "continuous" and len(running) < max_batch) or (mode == "static" and not running)
        if admit and waiting:
            take = waiting[: max_batch - len(running)]
            waiting = waiting[len(take):]
            t += sum(reqs[j][1] for j in take) / PREFILL_TPS          # read their prompts
            for j in take:
                running.append([reqs[j][2], j])
                first[j] = t - reqs[j][0]
        if not running:
            t = reqs[i][0] if i < n else t
            continue
        dt = step_time(len(running))
        t += dt
        busy_steps += 1
        tokens_made += sum(1 for r in running if r[0] > 0)
        for r in running:
            r[0] -= 1
            if r[0] == 0:
                done[r[1]] = t - reqs[r[1]][0]
        if mode == "continuous":
            running = [r for r in running if r[0] > 0]
        elif all(r[0] <= 0 for r in running):
            running = []
    waits = sorted(first.values())
    return {"batching": mode, "requests": n, "median wait for first token (s)": round(waits[n // 2], 2),
            "p95 wait for first token (s)": round(waits[int(0.95 * (n - 1))], 2),
            "GPU tokens/s": round(tokens_made / t), "finished in (s)": round(t, 1)}


# ------------------------------------------------------------------ SD 24 · PagedAttention
def kv_bytes_per_token(layers: int = 32, kv_heads: int = 8, head_dim: int = 128, bytes_per: int = 2) -> int:
    """LLM 17's KV cache: a key and a value per layer, per KV head, for every token kept."""
    return 2 * layers * kv_heads * head_dim * bytes_per


def kv_memory(kv_gb: float = 22, max_tokens: int = 4608, page: int = 16, n: int = 2000, seed: int = 0,
              **model) -> dict:
    """Conversations that fit in the GPU memory left for the KV cache.

    Reserved: every conversation gets a block for the longest it could ever be (max_tokens). Paged: memory is
    handed out in pages of 16 tokens as the conversation actually grows.
    """
    rnd = random.Random(seed)
    per = kv_bytes_per_token(**model)
    lengths = [min(max_tokens, int(rnd.lognormvariate(7.1, 0.5))) for _ in range(n)]     # median ≈ 1,200
    budget = kv_gb * 1e9
    reserved = int(budget // (max_tokens * per))
    avg_pages = sum(math.ceil(x / page) * page for x in lengths) / n
    paged = int(budget // (avg_pages * per))
    used = sum(lengths) / n
    return {"KV per token (KB)": round(per / 1024), "typical conversation (tokens)": round(used),
            "reserved: conversations": reserved, "reserved: memory wasted": f"{1 - used / max_tokens:.0%}",
            "paged: conversations": paged, "paged: memory wasted": f"{1 - used / avg_pages:.1%}"}


# ------------------------------------------------------------------ SD 25 · speculative decoding
def accepted_per_step(alpha: float, k: int) -> float:
    """Expected tokens per big-model step when the draft guesses k and each is right with probability alpha
    (stopping at the first wrong one; the big model always adds one of its own)."""
    if alpha >= 1:
        return k + 1
    return (1 - alpha ** (k + 1)) / (1 - alpha)


def speculative(alpha: float = 0.7, k: int = 4, draft_cost: float = 0.05) -> dict:
    """Speed-up: tokens per step, divided by the cost of a step (one big step plus k small draft steps)."""
    tokens = accepted_per_step(alpha, k)
    cost = 1 + k * draft_cost
    return {"draft guesses (k)": k, "draft right (alpha)": alpha, "tokens per big-model step": round(tokens, 2),
            "speed-up": round(tokens / cost, 2)}


def speculative_grid(alphas=(0.3, 0.5, 0.7, 0.9), ks=(1, 2, 4, 8)) -> list[dict]:
    return [{"alpha": a} | {f"k={k}": speculative(a, k)["speed-up"] for k in ks} for a in alphas]


REPLY = "Sorry about that , Asha . Duplicate bill payments are reversed within 5 working days of your report ."


def speculative_trace(alpha: float = 0.7, k: int = 4, seed: int = 1) -> list[dict]:
    """Asha's reply written with a draft model: each big step keeps the right guesses and fixes the first wrong one."""
    rnd = random.Random(seed)
    words, i, rows = REPLY.split(), 0, []
    while i < len(words):
        guesses = words[i:i + k]
        keep = 0
        while keep < len(guesses) and rnd.random() < alpha:
            keep += 1
        new = words[i:i + keep + 1]
        rows.append({"big-model step": len(rows) + 1, "draft guessed": " ".join(guesses),
                     "kept": keep, "written this step": " ".join(new)})
        i += len(new)
    return rows


VLLM_CODE = '''# Real vLLM (needs a GPU runtime, e.g. Colab: Runtime > Change runtime type > T4 GPU)
!pip install -q vllm
from vllm import LLM, SamplingParams
llm = LLM(model="Qwen/Qwen2.5-0.5B-Instruct", gpu_memory_utilization=0.8)
prompts = [f"Classify this banking message: {q}" for q in ["charged twice", "lost card", "branch hours"] * 20]
outs = llm.generate(prompts, SamplingParams(max_tokens=20))      # 60 prompts, batched continuously
print(outs[0].outputs[0].text)'''
