"""Three quick questions per lab (0 = the bridge, 8 = the capstone), checked in the notebook; answers with
explanations are in docs/quiz_answers.md (built from this file by tools/build_notebooks.py).

    from deplab import quiz
    quiz.show(1)
    quiz.check(1, "c a b")
"""
from __future__ import annotations

import random

QUIZ = {
    0: [
        ("PR #4412 changes one sentence in a prompt. Why does it need the whole deployment path?",
         ["A prompt change alters what 1 M customers a day hear, so it must be tested, released gradually and "
          "reversible like code", "It doesn't: prompts are text, not code", "Only because the image is rebuilt",
          "Because the model must be retrained"], "a",
         "Code, config, prompt and model are all changes. Each goes through the same gates and can be rolled back."),
        ("12 deploys a week with a 4 % change failure rate. How many failed changes a week, on average?",
         ["About 0.5", "About 4", "12", "About 0.04"], "a", "12 × 0.04 = 0.48: roughly one every two weeks."),
        ("Which three numbers does the Deployment track watch, alongside deploys a week?",
         ["Lead time, change failure rate and time to recover (DORA)", "CPU, RAM and disk",
          "Attack success rate, recall and precision", "Lines of code, PRs and reviewers"], "a",
         "Speed (deploys, lead time) and stability (change failure rate, MTTR) together: fast and safe are not a trade-off."),
    ],
    1: [
        ("The 1.2 GB image became 180 MB with a multi-stage build. What does that buy at a traffic surge?",
         ["A new node pulls it in ≈ 3 s instead of ≈ 20 s, so new pods serve sooner", "Nothing: size doesn't matter",
          "Lower LLM costs", "Fewer tests"], "a", "Pull time is download plus unpack; the slim image starts pods 17 s sooner."),
        ("On 25 November prod's model timeout was set to 5 s while staging stayed at 10 s. What caught it?",
         ["The cross-environment policy rule 'prod timeout ≥ staging' in CI", "A customer complaint",
          "The Dockerfile", "Nothing: it shipped"], "a",
         "Schemas check each environment; policy compares them. Config incidents fell about 70 % once both ran in CI."),
        ("Developers run an 8B model on their laptops with Ollama. Can the release eval use it too?",
         ["No: it passed 43/50 smoke cases vs 48/50 for the production model; release evals use the production model",
          "Yes: it's free", "Yes, if quantized to 4 bits", "Only on Fridays"], "a",
         "Local models are for fast iteration. Gates must measure the model customers will actually get."),
    ],
    2: [
        ("600 tests, each flaky 0.1 % of the time. How often does a whole run fail for no reason?",
         ["About 45 %", "About 0.1 %", "About 6 %", "Never"], "a",
         "1 − 0.999⁶⁰⁰ ≈ 0.45. Getting to 0.01 % per test brings it to ≈ 6 %: quarantine flaky tests."),
        ("A scanner reports 60 advisories. Which one blocks PR #4412?",
         ["PyYAML 5.3: reachable from our code and likely exploited (EPSS > 0.1)", "Every CVSS ≥ 7 finding",
          "All 60", "None: scans are advisory"], "a",
         "Rank by exploitation and reachability: 60 → 42 → 18 → 5 → 1. Triage time fell from 15 h to 3 h a month."),
        ("v13-draft regressed 12 cases and improved 6 (p = 0.12) but failed 14 critical cases. What does the gate say?",
         ["BLOCK: any critical failure blocks, whatever the statistics", "PASS: p > 0.05", "RERUN with more seeds",
          "PASS: more cases improved than the noise floor"], "a",
         "Critical cases are checked first. The '3 days' answer is a compliance error, not noise."),
    ],
    3: [
        ("v8 scores 0.810 (sd 0.003 over 5 seeds); v7 scores 0.780 (sd 0.004). Is the gain real?",
         ["Yes: 0.030 is 6 pooled sd, above the 3 sd bar", "No: one run isn't enough", "Can't tell without p-values",
          "No: sd is too high"], "a", "Pooled sd = √(0.003² + 0.004²) = 0.005; 0.030 ÷ 0.005 = 6."),
        ("v8 is more accurate but 3.1× slower. What should have stopped it on 3 December?",
         ["A 24 h shadow check with a 1.5× latency limit before the alias moved", "A bigger GPU",
          "MLflow tags", "A unit test"], "a",
         "Accuracy is one number on the model card; latency and cost are others. v8.1 at 1.2× later passed."),
        ("At 14:10 Kiran rolled back. What did he actually change?",
         ["The registry alias 'production' back to 'previous' (v7), which was kept warm", "The Docker image",
          "The prompt", "The Terraform state"], "a", "Pods follow the alias; all 12 had reloaded v7 by 14:13."),
    ],
    4: [
        ("Why split 180 cloud resources into 6 Terraform stacks?",
         ["A plan reads less (40 s → 8 s) and a bad apply can touch at most 41 resources, not 180",
          "Terraform can't handle 180", "It's cheaper", "So each team can use a different cloud"], "a",
         "Smaller state means a smaller blast radius and faster reviews."),
        ("Three zones each 99.5 %, Postgres 99.95 %, LLM API 99.9 %, load balancer 99.99 %. End to end?",
         ["About 99.84 %: the parts in series multiply, and the LLM API is the weakest", "99.5 %",
          "99.9999 %", "About 99.99 %"], "a",
         "Zones in parallel are almost perfect; everything else multiplies. A fallback for LLM outages lifts it to ≈ 99.9 %."),
        ("A dispute event is retried three times. How do you avoid refunding ₹2,340 three times?",
         ["A conditional write on the event ID: the second and third attempts do nothing", "Never retry",
          "Use a bigger function", "Ask the customer"], "a", "Queues deliver at least once; handlers must be idempotent."),
    ],
    5: [
        ("40 req/s, 2.0 s each, 6 in flight per pod. How many pods?",
         ["14", "40", "7", "80"], "a", "40 × 2.0 = 80 in flight; 80 ÷ 6 = 13.3, rounded up to 14."),
        ("On 3 December 95 req/s wanted 34 pods, but the cap was 30. Why cap it?",
         ["30 pods × 6 in flight = 180 concurrent calls: the LLM provider's quota. More pods would only get 429s",
          "To save money", "Kubernetes can't run more", "The cap was a mistake"], "a",
         "Scale to what the slowest dependency can take; queue the rest. p95 stayed at 2.4 s."),
        ("The reranker GPU serves 90 pairs/s at batch 1 and 700 at batch 32 with a 10 ms wait. What's the cost?",
         ["p95 rises from 12 to 45 ms, still well inside the budget; peak needs 3 GPUs instead of 20",
          "Accuracy drops", "Nothing at all", "It needs a bigger GPU"], "a",
         "Batching trades a little latency for a lot of throughput."),
    ],
    6: [
        ("12 pods, 50 s per wave, maxSurge 3. How long does a rolling update take?",
         ["About 3.3 min (4 waves)", "10 min", "50 s", "12 min"], "a",
         "12 ÷ 3 = 4 waves × 50 s = 200 s. Old and new pods overlap, so N and N+1 must be compatible."),
        ("To tell a 1 % error rate from 2 %, about 2,320 requests per arm are needed. At 1 % canary of 40 req/s?",
         ["About 97 minutes", "About 1 minute", "About 6 hours", "It can't be done"], "a",
         "2,320 ÷ 0.4 req/s ≈ 5,800 s. The first step is a smoke test; later steps are sized by power."),
        ("Asha is in bucket 1,004 of 10,000 for the new dispute flow. At a 25 % rollout, does she see it?",
         ["Yes, and every time: 1,004 < 2,500 and the hash is stable", "Only sometimes",
          "No: buckets are random per request", "Only after a restart"], "a",
         "Stable hashing means the same user gets the same experience as the percentage grows."),
    ],
    7: [
        ("Readiness checked the shared Redis. Redis slowed for 40 s. What happened, and the fix?",
         ["Every pod went unready at once: an outage. Readiness should check only the pod itself",
          "One pod restarted", "Nothing", "Liveness restarted Redis"], "a",
         "A shared dependency in readiness turns a blip into an outage; shed load with 429 instead."),
        ("A burn rate of 14.4 for 1 hour spends what share of the 30-day error budget?",
         ["2 %", "14.4 %", "0.5 %", "50 %"], "a", "14.4 × 1 ÷ 720 = 0.02. That's the fast-burn page."),
        ("Why does every deploy, flag, prompt and alias change appear on the dashboards?",
         ["So 'what changed?' is answered at a glance: deciding took 6 of the 12 minutes on 3 December",
          "For auditors only", "To make graphs prettier", "It doesn't matter"], "a",
         "Most incidents follow a change. Annotations plus one rollback tool cut MTTR from 31 to 18 min."),
    ],
    8: [
        ("A release takes ≈ 4.6 h and ≈ $146. Which stage costs the most money?",
         ["The full paired eval ($140)", "The canary", "Review", "The pipeline"], "a",
         "It runs during review, so it adds cost but no time. Smoke evals ($4) cover every PR."),
        ("Switching off autoscaling saves nothing. What does it cost?",
         ["About $1,130 a month more: you pay for peak all day", "Nothing", "Safety", "About $10 a month"], "a",
         "2,100 ÷ 0.65 ≈ 3,230: sizing for peak runs the API pods mostly idle at night."),
        ("'Some users see old answers.' Where do you look first?",
         ["Replies grouped by prompt bundle hash; then channel, cache TTL and flag bucket", "The Dockerfile",
          "Terraform state", "GPU memory"], "a", "Every reply logs its bundle hash, so 'which version?' is a query."),
    ],
}


def _shuffled(quiz: dict) -> dict:
    """The same options in a fixed, mixed order, so the answer isn't always in the same place."""
    out = {}
    for lab, qs in quiz.items():
        out[lab] = []
        for i, (q, opts, ans, why) in enumerate(qs):
            right = opts[ord(ans) - 97]
            order = opts[:]
            random.Random(f"dep-{lab}-{i}").shuffle(order)
            out[lab].append((q, order, "abcd"[order.index(right)], why))
    return out


QUIZ = _shuffled(QUIZ)


def show(lab: int) -> None:
    print(f"Quick check · Lab {lab}: answer with letters, e.g. quiz.check({lab}, \"b a c\")\n")
    for i, (q, opts, _, _) in enumerate(QUIZ[lab], 1):
        print(f"{i}. {q}")
        for letter, o in zip("abcd", opts):
            print(f"   {letter}) {o}")
        print()


def answers(lab: int) -> str:
    return " ".join(a for _, _, a, _ in QUIZ[lab])


def check(lab: int, given: str) -> int:
    """Mark your answers ("b a c"). Prints each with an explanation; returns how many were right."""
    g = given.replace(",", " ").split()
    if not g:
        print(f"Type your answers first, e.g. quiz.check({lab}, \"b a c\")")
        return 0
    right = 0
    for i, (q, opts, ans, why) in enumerate(QUIZ[lab]):
        mine = g[i].lower() if i < len(g) else "-"
        ok = mine == ans
        right += ok
        print(f"{'✅' if ok else '❌'} {i + 1}. "
              f"{'right' if ok else f'you said {mine}; the answer is {ans}) {opts[ord(ans) - 97]}'}\n   {why}")
    print(f"\n{right}/{len(QUIZ[lab])}")
    return right


def markdown(with_answers: bool) -> str:
    out = ["# Quick checks: answers and explanations" if with_answers else "# Quick checks", ""]
    if not with_answers:
        out += ["Three questions per lab. Answers: [quiz_answers.md](quiz_answers.md).", ""]
    for lab, qs in QUIZ.items():
        out += [f"## Lab {lab}", ""]
        for i, (q, opts, ans, why) in enumerate(qs, 1):
            out.append(f"{i}. {q}")
            if with_answers:
                out += [f"   **{ans}) {opts[ord(ans) - 97]}**. {why}", ""]
            else:
                out += [f"   - {letter}) {o}" for letter, o in zip("abcd", opts)] + [""]
    return "\n".join(out)
