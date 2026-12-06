# Quick checks: answers and explanations

## Lab 0

1. PR #4412 changes one sentence in a prompt. Why does it need the whole deployment path?
   **d) A prompt change alters what 1 M customers a day hear, so it must be tested, released gradually and reversible like code**. Code, config, prompt and model are all changes. Each goes through the same gates and can be rolled back.

2. 12 deploys a week with a 4 % change failure rate. How many failed changes a week, on average?
   **b) About 0.5**. 12 × 0.04 = 0.48: roughly one every two weeks.

3. Which three numbers does the Deployment track watch, alongside deploys a week?
   **b) Lead time, change failure rate and time to recover (DORA)**. Speed (deploys, lead time) and stability (change failure rate, MTTR) together: fast and safe are not a trade-off.

## Lab 1

1. The 1.2 GB image became 180 MB with a multi-stage build. What does that buy at a traffic surge?
   **a) A new node pulls it in ≈ 3 s instead of ≈ 20 s, so new pods serve sooner**. Pull time is download plus unpack; the slim image starts pods 17 s sooner.

2. On 25 November prod's model timeout was set to 5 s while staging stayed at 10 s. What caught it?
   **c) The cross-environment policy rule 'prod timeout ≥ staging' in CI**. Schemas check each environment; policy compares them. Config incidents fell about 70 % once both ran in CI.

3. Developers run an 8B model on their laptops with Ollama. Can the release eval use it too?
   **b) No: it passed 43/50 smoke cases vs 48/50 for the production model; release evals use the production model**. Local models are for fast iteration. Gates must measure the model customers will actually get.

## Lab 2

1. 600 tests, each flaky 0.1 % of the time. How often does a whole run fail for no reason?
   **c) About 45 %**. 1 − 0.999⁶⁰⁰ ≈ 0.45. Getting to 0.01 % per test brings it to ≈ 6 %: quarantine flaky tests.

2. A scanner reports 60 advisories. Which one blocks PR #4412?
   **c) PyYAML 5.3: reachable from our code and likely exploited (EPSS > 0.1)**. Rank by exploitation and reachability: 60 → 42 → 18 → 5 → 1. Triage time fell from 15 h to 3 h a month.

3. v13-draft regressed 12 cases and improved 6 (p = 0.12) but failed 14 critical cases. What does the gate say?
   **d) BLOCK: any critical failure blocks, whatever the statistics**. Critical cases are checked first. The '3 days' answer is a compliance error, not noise.

## Lab 3

1. v8 scores 0.810 (sd 0.003 over 5 seeds); v7 scores 0.780 (sd 0.004). Is the gain real?
   **a) Yes: 0.030 is 6 pooled sd, above the 3 sd bar**. Pooled sd = √(0.003² + 0.004²) = 0.005; 0.030 ÷ 0.005 = 6.

2. v8 is more accurate but 3.1× slower. What should have stopped it on 3 December?
   **d) A 24 h shadow check with a 1.5× latency limit before the alias moved**. Accuracy is one number on the model card; latency and cost are others. v8.1 at 1.2× later passed.

3. At 14:10 Kiran rolled back. What did he actually change?
   **c) The registry alias 'production' back to 'previous' (v7), which was kept warm**. Pods follow the alias; all 12 had reloaded v7 by 14:13.

## Lab 4

1. Why split 180 cloud resources into 6 Terraform stacks?
   **c) A plan reads less (40 s → 8 s) and a bad apply can touch at most 41 resources, not 180**. Smaller state means a smaller blast radius and faster reviews.

2. Three zones each 99.5 %, Postgres 99.95 %, LLM API 99.9 %, load balancer 99.99 %. End to end?
   **a) About 99.84 %: the parts in series multiply, and the LLM API is the weakest**. Zones in parallel are almost perfect; everything else multiplies. A fallback for LLM outages lifts it to ≈ 99.9 %.

3. A dispute event is retried three times. How do you avoid refunding ₹2,340 three times?
   **c) A conditional write on the event ID: the second and third attempts do nothing**. Queues deliver at least once; handlers must be idempotent.

## Lab 5

1. 40 req/s, 2.0 s each, 6 in flight per pod. How many pods?
   **b) 14**. 40 × 2.0 = 80 in flight; 80 ÷ 6 = 13.3, rounded up to 14.

2. On 3 December 95 req/s wanted 34 pods, but the cap was 30. Why cap it?
   **b) 30 pods × 6 in flight = 180 concurrent calls: the LLM provider's quota. More pods would only get 429s**. Scale to what the slowest dependency can take; queue the rest. p95 stayed at 2.4 s.

3. The reranker GPU serves 90 pairs/s at batch 1 and 700 at batch 32 with a 10 ms wait. What's the cost?
   **c) p95 rises from 12 to 45 ms, still well inside the budget; peak needs 3 GPUs instead of 20**. Batching trades a little latency for a lot of throughput.

## Lab 6

1. 12 pods, 50 s per wave, maxSurge 3. How long does a rolling update take?
   **b) About 3.3 min (4 waves)**. 12 ÷ 3 = 4 waves × 50 s = 200 s. Old and new pods overlap, so N and N+1 must be compatible.

2. To tell a 1 % error rate from 2 %, about 2,320 requests per arm are needed. At 1 % canary of 40 req/s?
   **b) About 97 minutes**. 2,320 ÷ 0.4 req/s ≈ 5,800 s. The first step is a smoke test; later steps are sized by power.

3. Asha is in bucket 1,004 of 10,000 for the new dispute flow. At a 25 % rollout, does she see it?
   **d) Yes, and every time: 1,004 < 2,500 and the hash is stable**. Stable hashing means the same user gets the same experience as the percentage grows.

## Lab 7

1. Readiness checked the shared Redis. Redis slowed for 40 s. What happened, and the fix?
   **d) Every pod went unready at once: an outage. Readiness should check only the pod itself**. A shared dependency in readiness turns a blip into an outage; shed load with 429 instead.

2. A burn rate of 14.4 for 1 hour spends what share of the 30-day error budget?
   **d) 2 %**. 14.4 × 1 ÷ 720 = 0.02. That's the fast-burn page.

3. Why does every deploy, flag, prompt and alias change appear on the dashboards?
   **d) So 'what changed?' is answered at a glance: deciding took 6 of the 12 minutes on 3 December**. Most incidents follow a change. Annotations plus one rollback tool cut MTTR from 31 to 18 min.

## Lab 8

1. A release takes ≈ 4.6 h and ≈ $146. Which stage costs the most money?
   **c) The full paired eval ($140)**. It runs during review, so it adds cost but no time. Smoke evals ($4) cover every PR.

2. Switching off autoscaling saves nothing. What does it cost?
   **d) About $1,130 a month more: you pay for peak all day**. 2,100 ÷ 0.65 ≈ 3,230: sizing for peak runs the API pods mostly idle at night.

3. 'Some users see old answers.' Where do you look first?
   **b) Replies grouped by prompt bundle hash; then channel, cache TTL and flag bucket**. Every reply logs its bundle hash, so 'which version?' is a query.

