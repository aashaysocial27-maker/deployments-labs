"""Lab 6 · Release: rolling updates (16), blue/green (15), canary releases (14), feature flags (21)."""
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
    code('''# Load the course helpers: checks and release tools.
#   Why: how a change reaches customers decides how many are hurt if it's bad.
from deplab import checks, release'''),
    md(f"""
## Part A · Rolling updates {concept_tag(16)}

Kubernetes replaces pods in **waves**: `maxSurge` new pods start, become ready, old ones stop. Each wave takes about
50 s.
"""),
    code('''# Show rolling updates: pods replaced a few at a time.
#   Why: no downtime during a release.
display(pd.DataFrame(release.rollout_table()))
# Print how many requests may see both old and new pods in one rollout.
#   Why: old and new must work together.
print("requests that may meet old and new pods in one rollout:", release.mixed_requests())
# Show expand and contract: change data in steps.
#   Why: each release stays compatible with the one before.
display(pd.DataFrame(release.EXPAND_CONTRACT, columns=["release", "what it does"]))
# Print whether v13 still writes what v12 reads.
#   Why: rollback stays safe.
print("v13 still writes what v12 reads:", release.compatible({"refund_eta", "dispute_id"}, {"refund_eta", "dispute_id", "dispute_eta"}))'''),
    md("""
maxSurge 3 replaces 12 pods in **3.3 minutes**. For those minutes old and new run side by side: about 3,600 requests
may meet both. So version N+1 must work with N's data. A schema change is spread over three releases (**expand,
migrate, contract**) so that any two neighbours are compatible.

## Part B · Blue/green for big swaps """ + concept_tag(15) + """

Rebuilding the search index takes 2.5 hours. Build a complete green copy next to blue, warm it, compare, then move the
alias. Switching back is just as fast.
"""),
    code('''# Print the blue-green setup.
#   Why: switch all traffic at once, and back instantly if needed.
print(release.BLUE_GREEN)'''),
    md("""
Recall@10 rises from 0.90 to 0.92 and p95 stays at 58 ms, but only after warm-up: the first queries on a cold index
took 180 ms. Running two copies costs about $180 per switch, so blue/green is kept for swaps like this, not for every
release.

## Part C · Canary steps sized by statistics """ + concept_tag(14) + """

A canary sends a share of traffic to the new version and compares it with a **baseline arm** of the same size, started
at the same time. How many requests before you can tell an error rate p1 from p2? At 95 % confidence and 80 % power:
n per arm ≈ 7.85 × (p1(1 − p1) + p2(1 − p2)) ÷ (p2 − p1)².

**✏️ Exercise 1 · Canary sample size.** Write `canary_n(p1, p2)` with that formula, rounded **up** with `math.ceil`.
"""),
    code('''# Load the maths tools.
#   Why: to round up.
import math

# Define how many requests each side of a canary needs.
#   Why: too few and a real rise in errors goes unnoticed.
def canary_n(p1, p2):
    # 7.85 times the two variances, divided by the squared difference, rounded up.
    #   Why: 80% power at the usual 5% level.
    return math.ceil(7.85 * (p1 * (1 - p1) + p2 * (1 - p2)) / (p2 - p1) ** 2)

# Check your function.
#   Why: the numbers below depend on it.
canary_n = checks.check_canary_n(canary_n)
# Print the sample to spot errors rising from 1% to 2%, and to 1.5%.
#   Why: smaller changes need much bigger samples.
print("1 % vs 2 %:", canary_n(0.01, 0.02), "per arm · 1 % vs 1.5 %:", canary_n(0.01, 0.015), "per arm")''',
         '''# Load the maths tools.
#   Why: to round up.
import math

# Define how many requests each side of a canary needs.
#   Why: too few and a real rise in errors goes unnoticed.
def canary_n(p1, p2):
    # Your turn: work out the requests needed per side.
    #   Why: too few and a real rise in errors goes unnoticed.
    raise NotImplementedError   # ✏️ ceil(7.85 × (p1(1 − p1) + p2(1 − p2)) ÷ (p2 − p1)²)

# Check your function.
#   Why: the numbers below depend on it.
canary_n = checks.check_canary_n(canary_n)
# Print the sample to spot errors rising from 1% to 2%, and to 1.5%.
#   Why: smaller changes need much bigger samples.
print("1 % vs 2 %:", canary_n(0.01, 0.02), "per arm · 1 % vs 1.5 %:", canary_n(0.01, 0.015), "per arm")'''),
    code('''# Explain the table below.
#   Why: so it's easy to read.
print("time to collect 7,750 requests per arm at 40 req/s:")
# Show how long each canary step takes to collect enough requests.
#   Why: plan the release timeline.
display(pd.DataFrame(release.step_table()))
# Work out the sample needed.
#   Why: the decision rule uses it.
needed = release.canary_n(0.01, 0.015)
# Show each step of v13's canary and its decision.
#   Why: go on, wait, or roll back, from evidence.
display(pd.DataFrame([{"step": s, "requests": n, "canary errors": c, "baseline": b,
                       "decision": release.analyse(n, c, b, needed)} for s, n, c, b in release.V13_STEPS]))'''),
    md("""
About **2,316** requests per arm to tell 1 % from 2 %, and **7,748** to tell 1 % from 1.5 % (the release tooling
rounds these up to 2,320 and 7,750). At 1 % of 40 req/s that takes
5 hours, at 10 % about 32 minutes, at 50 % under 7. So the 1 % step is a smoke test (does it start, does it crash?) and
the real decision is made at 10 %. v13's canary: WAIT at 1 % (360 requests), PROMOTE at 10 % and 50 %. Over a year,
about 500 canaries ran and 4 were aborted, 1 of them falsely.

## Part D · Feature flags """ + concept_tag(21) + """

The new dispute flow ships switched off and is turned on per user. A user's bucket comes from a stable hash of the
flag and their ID, so they see the same thing every time, and a bigger percentage only adds users.
"""),
    code('''# Print Asha's bucket and whether the feature is on for her at 25%.
#   Why: each customer stays in the same group.
print("Asha's bucket:", release.bucket("asha"), "→ on at 25 %:", release.enabled("asha", 25))
# Print it with the kill switch on.
#   Why: turn a feature off instantly without a deploy.
print("…and with the kill switch:", release.enabled("asha", 25, kill=True))
# Print the share who stay in the same group as the rollout grows.
#   Why: customers shouldn't flip back and forth.
print(release.stable_share())
# Print the feature flag facts.
#   Why: flags must be cleaned up, or they pile up.
print(release.flag_facts())'''),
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
