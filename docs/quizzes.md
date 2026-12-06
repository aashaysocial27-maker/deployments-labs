# Quick checks

Three questions per lab. Answers: [quiz_answers.md](quiz_answers.md).

## Lab 0

1. PR #4412 changes one sentence in a prompt. Why does it need the whole deployment path?
   - a) Only because the image is rebuilt
   - b) Because the model must be retrained
   - c) It doesn't: prompts are text, not code
   - d) A prompt change alters what 1 M customers a day hear, so it must be tested, released gradually and reversible like code

2. 12 deploys a week with a 4 % change failure rate. How many failed changes a week, on average?
   - a) 12
   - b) About 0.5
   - c) About 4
   - d) About 0.04

3. Which three numbers does the Deployment track watch, alongside deploys a week?
   - a) Lines of code, PRs and reviewers
   - b) Lead time, change failure rate and time to recover (DORA)
   - c) Attack success rate, recall and precision
   - d) CPU, RAM and disk

## Lab 1

1. The 1.2 GB image became 180 MB with a multi-stage build. What does that buy at a traffic surge?
   - a) A new node pulls it in ≈ 3 s instead of ≈ 20 s, so new pods serve sooner
   - b) Fewer tests
   - c) Nothing: size doesn't matter
   - d) Lower LLM costs

2. On 25 November prod's model timeout was set to 5 s while staging stayed at 10 s. What caught it?
   - a) The Dockerfile
   - b) A customer complaint
   - c) The cross-environment policy rule 'prod timeout ≥ staging' in CI
   - d) Nothing: it shipped

3. Developers run an 8B model on their laptops with Ollama. Can the release eval use it too?
   - a) Yes, if quantized to 4 bits
   - b) No: it passed 43/50 smoke cases vs 48/50 for the production model; release evals use the production model
   - c) Only on Fridays
   - d) Yes: it's free

## Lab 2

1. 600 tests, each flaky 0.1 % of the time. How often does a whole run fail for no reason?
   - a) About 6 %
   - b) Never
   - c) About 45 %
   - d) About 0.1 %

2. A scanner reports 60 advisories. Which one blocks PR #4412?
   - a) None: scans are advisory
   - b) Every CVSS ≥ 7 finding
   - c) PyYAML 5.3: reachable from our code and likely exploited (EPSS > 0.1)
   - d) All 60

3. v13-draft regressed 12 cases and improved 6 (p = 0.12) but failed 14 critical cases. What does the gate say?
   - a) RERUN with more seeds
   - b) PASS: more cases improved than the noise floor
   - c) PASS: p > 0.05
   - d) BLOCK: any critical failure blocks, whatever the statistics

## Lab 3

1. v8 scores 0.810 (sd 0.003 over 5 seeds); v7 scores 0.780 (sd 0.004). Is the gain real?
   - a) Yes: 0.030 is 6 pooled sd, above the 3 sd bar
   - b) No: sd is too high
   - c) Can't tell without p-values
   - d) No: one run isn't enough

2. v8 is more accurate but 3.1× slower. What should have stopped it on 3 December?
   - a) A unit test
   - b) A bigger GPU
   - c) MLflow tags
   - d) A 24 h shadow check with a 1.5× latency limit before the alias moved

3. At 14:10 Kiran rolled back. What did he actually change?
   - a) The Docker image
   - b) The prompt
   - c) The registry alias 'production' back to 'previous' (v7), which was kept warm
   - d) The Terraform state

## Lab 4

1. Why split 180 cloud resources into 6 Terraform stacks?
   - a) It's cheaper
   - b) So each team can use a different cloud
   - c) A plan reads less (40 s → 8 s) and a bad apply can touch at most 41 resources, not 180
   - d) Terraform can't handle 180

2. Three zones each 99.5 %, Postgres 99.95 %, LLM API 99.9 %, load balancer 99.99 %. End to end?
   - a) About 99.84 %: the parts in series multiply, and the LLM API is the weakest
   - b) About 99.99 %
   - c) 99.5 %
   - d) 99.9999 %

3. A dispute event is retried three times. How do you avoid refunding ₹2,340 three times?
   - a) Ask the customer
   - b) Never retry
   - c) A conditional write on the event ID: the second and third attempts do nothing
   - d) Use a bigger function

## Lab 5

1. 40 req/s, 2.0 s each, 6 in flight per pod. How many pods?
   - a) 40
   - b) 14
   - c) 80
   - d) 7

2. On 3 December 95 req/s wanted 34 pods, but the cap was 30. Why cap it?
   - a) Kubernetes can't run more
   - b) 30 pods × 6 in flight = 180 concurrent calls: the LLM provider's quota. More pods would only get 429s
   - c) To save money
   - d) The cap was a mistake

3. The reranker GPU serves 90 pairs/s at batch 1 and 700 at batch 32 with a 10 ms wait. What's the cost?
   - a) Nothing at all
   - b) Accuracy drops
   - c) p95 rises from 12 to 45 ms, still well inside the budget; peak needs 3 GPUs instead of 20
   - d) It needs a bigger GPU

## Lab 6

1. 12 pods, 50 s per wave, maxSurge 3. How long does a rolling update take?
   - a) 12 min
   - b) About 3.3 min (4 waves)
   - c) 10 min
   - d) 50 s

2. To tell a 1 % error rate from 2 %, about 2,320 requests per arm are needed. At 1 % canary of 40 req/s?
   - a) It can't be done
   - b) About 97 minutes
   - c) About 1 minute
   - d) About 6 hours

3. Asha is in bucket 1,004 of 10,000 for the new dispute flow. At a 25 % rollout, does she see it?
   - a) No: buckets are random per request
   - b) Only after a restart
   - c) Only sometimes
   - d) Yes, and every time: 1,004 < 2,500 and the hash is stable

## Lab 7

1. Readiness checked the shared Redis. Redis slowed for 40 s. What happened, and the fix?
   - a) One pod restarted
   - b) Liveness restarted Redis
   - c) Nothing
   - d) Every pod went unready at once: an outage. Readiness should check only the pod itself

2. A burn rate of 14.4 for 1 hour spends what share of the 30-day error budget?
   - a) 14.4 %
   - b) 0.5 %
   - c) 50 %
   - d) 2 %

3. Why does every deploy, flag, prompt and alias change appear on the dashboards?
   - a) For auditors only
   - b) To make graphs prettier
   - c) It doesn't matter
   - d) So 'what changed?' is answered at a glance: deciding took 6 of the 12 minutes on 3 December

## Lab 8

1. A release takes ≈ 4.6 h and ≈ $146. Which stage costs the most money?
   - a) The pipeline
   - b) The canary
   - c) The full paired eval ($140)
   - d) Review

2. Switching off autoscaling saves nothing. What does it cost?
   - a) Nothing
   - b) About $10 a month
   - c) Safety
   - d) About $1,130 a month more: you pay for peak all day

3. 'Some users see old answers.' Where do you look first?
   - a) The Dockerfile
   - b) Replies grouped by prompt bundle hash; then channel, cache TTL and flag bucket
   - c) Terraform state
   - d) GPU memory

