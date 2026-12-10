"""Lab 6 · Release: rolling updates (21), blue/green (22), canary releases (23), feature flags (24)."""
from nbcommon import SETUP, code, colab_badge, concept_header, concept_tag, md, playground, quick_check

NAME = "06_release"

CELLS = [
    md(f"""
# Lab 6 · Release

{colab_badge(NAME)}

**Time:** about 75 minutes · **Level:** intermediate · **Runs:** free, no key needed

PR #4412 passed every gate. Now it meets real customers, and that should happen a little at a time: replace pods
gradually, swap big things all at once only when you can swap back, expose the new prompt to 1 % first, and keep the
new dispute flow behind a switch.
"""),
    concept_header(6),
    md("## Setup"),
    code(SETUP),
    code('''from deplab import checks, release
# What: Load the course helpers: checks and release tools. Why: how a change reaches customers decides how many are hurt if it's bad.'''),
    md(f"""
## Part A · Rolling updates {concept_tag(21)}

Kubernetes replaces pods in **waves**: `maxSurge` new pods start, become ready, old ones stop. Each wave takes about
50 s.
"""),
    code('''display(pd.DataFrame(release.rollout_table()))
# What: Show rolling updates: pods replaced a few at a time. Why: no downtime during a release.
print("requests that may meet old and new pods in one rollout:", release.mixed_requests())
# What: Print how many requests may see both old and new pods in one rollout. Why: old and new must work together.
display(pd.DataFrame(release.EXPAND_CONTRACT, columns=["release", "what it does"]))
# What: Show expand and contract: change data in steps. Why: each release stays compatible with the one before.
print("v13 still writes what v12 reads:", release.compatible({"refund_eta", "dispute_id"}, {"refund_eta", "dispute_id", "dispute_eta"}))
# What: Print whether v13 still writes what v12 reads. Why: rollback stays safe.'''),
    md("""
maxSurge 3 replaces 12 pods in **3.3 minutes**. For those minutes old and new run side by side: about 3,600 requests
may meet both. So version N+1 must work with N's data. A schema change is spread over three releases (**expand,
migrate, contract**) so that any two neighbours are compatible.

## Part B · Blue/green for big swaps """ + concept_tag(22) + """

Rebuilding the search index takes 2.5 hours. Build a complete green copy next to blue, warm it, compare, then move the
alias. Switching back is just as fast.
"""),
    code('''print(release.BLUE_GREEN)
# What: Print the blue-green setup. Why: switch all traffic at once, and back instantly if needed.'''),
    md("""
Recall@10 rises from 0.90 to 0.92 and p95 stays at 58 ms, but only after warm-up: the first queries on a cold index
took 180 ms. Running two copies costs about $180 per switch, so blue/green is kept for swaps like this, not for every
release.

## Part C · Canary steps sized by statistics """ + concept_tag(23) + """

A canary sends a share of traffic to the new version and compares it with a **baseline arm** of the same size, started
at the same time. How many requests before you can tell an error rate p1 from p2? At 95 % confidence and 80 % power:
n per arm ≈ 7.85 × (p1(1 − p1) + p2(1 − p2)) ÷ (p2 − p1)².

**✏️ Exercise 1 · Canary sample size.** Write `canary_n(p1, p2)` with that formula, rounded **up** with `math.ceil`.
"""),
    code('''import math   # What: Load the maths tools. Why: to round up.

def canary_n(p1, p2):
    # What: Define how many requests each side of a canary needs. Why: too few and a real rise in errors goes unnoticed.
    return math.ceil(7.85 * (p1 * (1 - p1) + p2 * (1 - p2)) / (p2 - p1) ** 2)
    # What: 7.85 times the two variances, divided by the squared difference, rounded up. Why: 80% power at the usual 5% level.

canary_n = checks.check_canary_n(canary_n)   # What: Check your function. Why: the numbers below depend on it.
print("1 % vs 2 %:", canary_n(0.01, 0.02), "per arm · 1 % vs 1.5 %:", canary_n(0.01, 0.015), "per arm")
# What: Print the sample to spot errors rising from 1% to 2%, and to 1.5%. Why: smaller changes need much bigger samples.''',
         '''import math   # What: Load the maths tools. Why: to round up.

def canary_n(p1, p2):
    # What: Define how many requests each side of a canary needs. Why: too few and a real rise in errors goes unnoticed.
    raise NotImplementedError   # ✏️ ceil(7.85 × (p1(1 − p1) + p2(1 − p2)) ÷ (p2 − p1)²)
    # What: Your turn: work out the requests needed per side. Why: too few and a real rise in errors goes unnoticed.

canary_n = checks.check_canary_n(canary_n)   # What: Check your function. Why: the numbers below depend on it.
print("1 % vs 2 %:", canary_n(0.01, 0.02), "per arm · 1 % vs 1.5 %:", canary_n(0.01, 0.015), "per arm")
# What: Print the sample to spot errors rising from 1% to 2%, and to 1.5%. Why: smaller changes need much bigger samples.'''),
    code('''print("time to collect 7,750 requests per arm at 40 req/s:")
# What: Explain the table below. Why: so it's easy to read.
display(pd.DataFrame(release.step_table()))
# What: Show how long each canary step takes to collect enough requests. Why: plan the release timeline.
needed = release.canary_n(0.01, 0.015)   # What: Work out the sample needed. Why: the decision rule uses it.
display(pd.DataFrame([{"step": s, "requests": n, "canary errors": c, "baseline": b,
                       "decision": release.analyse(n, c, b, needed)} for s, n, c, b in release.V13_STEPS]))
# What: Show each step of v13's canary and its decision. Why: go on, wait, or roll back, from evidence.'''),
    md("""
About **2,316** requests per arm to tell 1 % from 2 %, and **7,748** to tell 1 % from 1.5 % (the release tooling
rounds these up to 2,320 and 7,750). At 1 % of 40 req/s that takes
5 hours, at 10 % about 32 minutes, at 50 % under 7. So the 1 % step is a smoke test (does it start, does it crash?) and
the real decision is made at 10 %. v13's canary: WAIT at 1 % (360 requests), PROMOTE at 10 % and 50 %. Over a year,
about 500 canaries ran and 4 were aborted, 1 of them falsely.

## Part D · Feature flags """ + concept_tag(24) + """

The new dispute flow ships switched off and is turned on per user. A user's bucket comes from a stable hash of the
flag and their ID, so they see the same thing every time, and a bigger percentage only adds users.
"""),
    code('''print("Asha's bucket:", release.bucket("asha"), "→ on at 25 %:", release.enabled("asha", 25))
# What: Print Asha's bucket and whether the feature is on for her at 25%. Why: each customer stays in the same group.
print("…and with the kill switch:", release.enabled("asha", 25, kill=True))
# What: Print it with the kill switch on. Why: turn a feature off instantly without a deploy.
print(release.stable_share())
# What: Print the share who stay in the same group as the rollout grows. Why: customers shouldn't flip back and forth.
print(release.flag_facts())   # What: Print the feature flag facts. Why: flags must be cleaned up, or they pile up.'''),
    md("""
Asha is in bucket 1,004, below 2,500, so she sees the new flow at 25 % and on every visit. Of 10,000 users about
2,500 are on. The kill switch reaches every pod in about 2 s. With 14 flags there are 16,384 possible combinations,
so old flags are removed once they're fully on.
"""),
    *playground("🚦 6 · Release", "Change maxSurge and the error rates, and try other user names at different percentages."),
    md("""
## Questions to take back
1. When we release, can two versions run side by side safely? Who checks that?
2. How do our canaries decide: by a fixed timer, or by enough traffic to tell a real difference?
3. How many feature flags are live, and which could be deleted?
"""),
    *quick_check(6),
]
