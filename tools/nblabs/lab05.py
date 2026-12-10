"""Lab 5 · Scale: Kubernetes (18), autoscaling (19), GPU serving (20)."""
from nbcommon import SETUP, code, colab_badge, concept_header, concept_tag, md, playground, quick_check

NAME = "05_scale"

CELLS = [
    md(f"""
# Lab 5 · Scale

{colab_badge(NAME)}

**Time:** about 60 minutes · **Level:** intermediate · **Runs:** free, no key needed

Average load is 12 requests a second; the daily peak is 40; on 3 December a PowerCo outage drove 95. How many copies
of the API run, who decides, and what limits them?
"""),
    concept_header(5),
    md("## Setup"),
    code(SETUP),
    code('''from deplab import checks, scale
# What: Load the course helpers: checks and scaling tools. Why: the service must grow for peaks and shrink to save money.'''),
    md(f"""
## Part A · Pods, requests and nodes {concept_tag(18)}

**Kubernetes** places pods on nodes by their **requests** (the CPU and memory they reserve). Requests were guessed at
0.5 vCPU; p95 use was 0.4.
"""),
    code('''print(scale.right_size())   # What: Print the right size for each server. Why: too big wastes money; too small crashes.
print("PodDisruptionBudget minAvailable 80 % of 8 pods → pods that may move at once:", scale.pdb_may_move())
# What: Print how many servers may be moved at once during maintenance. Why: keeps enough running to serve customers.'''),
    md("""
A 3.9-vCPU node fits 7 pods at 0.5 and 9 at 0.4: about **22 % fewer nodes** at scale. A **PodDisruptionBudget** keeps
enough pods up during node maintenance; Kubernetes rounds the 80 % up, so only 1 of 8 may move at a time.

## Part B · How many pods? """ + concept_tag(19) + """

An LLM-backed API waits on the model, so CPU is a poor signal. Scale on **requests in flight**: rate × latency
(Little's law again). Each pod handles 6 at once. The cap comes from the LLM provider's quota: 30 pods × 6 = 180
concurrent calls.

**✏️ Exercise 1 · Pods needed.** Write `pods_needed(rate, latency_s, per_pod=6, cap=30)`: in-flight requests divided by
`per_pod`, rounded **up**, never above `cap`.
"""),
    code('''import math   # What: Load the maths tools. Why: to round up.

def pods_needed(rate, latency_s, per_pod=6, cap=30):
    # What: Define how many servers (pods) are needed for a load. Why: autoscaling adds or removes them as traffic changes.
    return min(cap, math.ceil(rate * latency_s / per_pod))
    # What: Requests in progress divided by what one pod handles, rounded up, up to a cap. Why: the cap stops a bug from running up the bill.

pods_needed = checks.check_pods_needed(pods_needed)   # What: Check your function. Why: the numbers below depend on it.
for rate, lat in [(12, 1.9), (40, 2.0), (60, 2.0), (95, 2.1)]:   # What: Try four loads. Why: from quiet to peak.
    print(f"{rate:3} req/s × {lat} s → {pods_needed(rate, lat)} pods")
    # What: Print the pods needed for each. Why: see the service scale.''',
         '''import math   # What: Load the maths tools. Why: to round up.

def pods_needed(rate, latency_s, per_pod=6, cap=30):
    # What: Define how many servers (pods) are needed for a load. Why: autoscaling adds or removes them as traffic changes.
    raise NotImplementedError   # ✏️ ceil(rate × latency ÷ per_pod), at most cap
    # What: Your turn: work out the pods needed. Why: autoscaling adds or removes them as traffic changes.

pods_needed = checks.check_pods_needed(pods_needed)   # What: Check your function. Why: the numbers below depend on it.
for rate, lat in [(12, 1.9), (40, 2.0), (60, 2.0), (95, 2.1)]:   # What: Try four loads. Why: from quiet to peak.
    print(f"{rate:3} req/s × {lat} s → {pods_needed(rate, lat)} pods")
    # What: Print the pods needed for each. Why: see the service scale.'''),
    code('''print(scale.SURGE_3_DEC)   # What: Print the 3 December surge. Why: a real spike to plan for.
print("scaling lag (s):", scale.scaling_lag(), "· load growth to absorb meanwhile:", scale.headroom_needed())
# What: Print how long scaling takes, and the extra capacity needed meanwhile. Why: new pods take time, so keep some spare.'''),
    md("""
The peak needs **14** pods; the 3 December surge wanted **34** and was held at **30** for 9 minutes, p95 2.4 s. More
pods would only have collected 429s from the LLM provider; the extra requests queued instead. New pods take about
85 s to arrive (30 s metric, 15 s decision, 40 s start), so KEDA keeps headroom for load that grows during that lag.

## Part C · GPUs: memory, batching, cost """ + concept_tag(20) + """

A self-hosted model's GPU holds the weights plus the **KV cache** for every conversation in progress.
"""),
    code('''print("80 GB GPU, 16 GB of weights:", scale.kv_capacity())
# What: Print how many chats fit on an 80 GB GPU with 16 GB of model weights. Why: memory limits chats per GPU.
print("at 92 % memory use:", scale.kv_capacity(util=0.92))
# What: Print it at 92% memory use. Why: pushing harder fits more, with less safety margin.
print("$ per 1 M tokens at 2,500 tok/s, $3.50 an hour:", scale.gpu_cost_per_m())
# What: Print the cost per million tokens on a self-hosted GPU. Why: compare with an API's price.'''),
    md("""
64 GB left for KV cache holds about 500 k tokens: around 120 conversations of 4k tokens. The reranker is different:
short inputs, many of them. **Batching** trades a little latency for a lot of throughput:
"""),
    code('''display(pd.DataFrame([{"setting": s, "pairs/s per GPU": p, "p95 ms": m, "GPUs for 1,800 pairs/s": scale.gpus_for(1_800, p)}
                      for s, p, m in scale.BATCHING]))
# What: Show each batching setting: speed per GPU, wait, and GPUs needed. Why: batching serves more for the same hardware, at some extra wait.
print(scale.self_host_vs_api())   # What: Print self-hosting compared with an API. Why: the build-or-buy decision.'''),
    md("""
Batch 32 with a 10 ms wait serves 700 pairs a second at 45 ms: the peak needs **3 GPUs** instead of 20. v8 would have
needed 8. Self-hosting the LLM as a fallback would cost about $5,100 a month against $2,500 for the hosted API, so
ExampleBank self-hosts only the batched reranker.
"""),
    *playground("📈 5 · Scale", "Push the request rate to 95 and the cap down, and watch the pods and the queue."),
    md("""
## Questions to take back
1. Are our pods' resource requests set from measured use, or from a guess made at launch?
2. What limits our autoscaling at the top: our cluster, or a provider's quota?
3. If we self-host a model, how busy are its GPUs, and what does a million tokens really cost?
"""),
    *quick_check(5),
]
