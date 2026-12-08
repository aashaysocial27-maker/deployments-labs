"""Lab 2 · Automate: CI/CD (3), GitHub Actions (4), dependency scanning (27), image scanning (26),
prompt versioning (12), eval gates in CI (5)."""
from nbcommon import SETUP, code, colab_badge, concept_header, concept_tag, md, playground, quick_check

NAME = "02_automate"

CELLS = [
    md(f"""
# Lab 2 · Automate

{colab_badge(NAME)}

**Time:** about 75 minutes · **Level:** intermediate · **Runs:** free, no key needed (a Claude key is optional in
Part E)

25 pull requests a day, 30 pipeline runs. Nobody can check each one by hand, so the pipeline does: tests, scans,
signatures, and an eval gate that knows the difference between "3 days" and "within 5 working days".
"""),
    concept_header(2),
    md("## Setup"),
    code(SETUP),
    code('''# Load the course helpers: automation tools, checks and the bank's pretend world.
#   Why: an automated pipeline ships every change the same, safe way.
from deplab import automate, checks, world'''),
    md(f"""
## Part A · The pipeline and its critical path {concept_tag(3, 4)}

Stages that don't depend on each other run in parallel. The pipeline takes as long as its longest chain: the
**critical path**.
"""),
    code('''# Show each pipeline stage, its minutes and what it waits for.
#   Why: see what runs in what order.
display(pd.DataFrame([{"stage": s, "minutes": m, "after": ", ".join(d) or "-"} for s, (m, d) in automate.PIPELINE.items()]))
# Print the longest chain of stages.
#   Why: it sets how fast a fix can ship.
print(automate.critical_path())'''),
    md("""
**8.5 minutes**: lint → build → eval gate → staging. Scans and integration tests run alongside and add nothing.
Speeding up the scans would save no time; speeding up the eval gate would.

Flaky tests are the other enemy. A test that fails 0.1 % of the time for no reason sounds harmless, but a run has
600 of them.

**✏️ Exercise 1 · Flaky runs.** Write `flaky_fail(n_tests, p_flaky)`: the chance that at least one of n independent
tests fails spuriously, `1 − (1 − p)ⁿ`, rounded to 3 places.
"""),
    code('''# Define the chance a test run fails for no real reason.
#   Why: flaky tests teach people to ignore failures.
def flaky_fail(n_tests, p_flaky):
    # One minus the chance that every test passes.
    #   Why: many slightly flaky tests add up.
    return round(1 - (1 - p_flaky) ** n_tests, 3)

# Check your function.
#   Why: the numbers below depend on it.
flaky_fail = checks.check_flaky_fail(flaky_fail)
# Try three flakiness levels per test.
#   Why: see how low it must be.
for p in (0.001, 0.0005, 0.0001):
    # Print how often 600 tests fail for no reason.
    #   Why: even 0.1% each fails nearly half the runs.
    print(f"600 tests at {p:.2%} each → a run fails for no reason {flaky_fail(600, p):.0%} of the time")''',
         '''# Define the chance a test run fails for no real reason.
#   Why: flaky tests teach people to ignore failures.
def flaky_fail(n_tests, p_flaky):
    # Your turn: work out the chance of a false failure.
    #   Why: flaky tests teach people to ignore failures.
    raise NotImplementedError   # ✏️ 1 − (1 − p) ** n, rounded to 3 places

# Check your function.
#   Why: the numbers below depend on it.
flaky_fail = checks.check_flaky_fail(flaky_fail)
# Try three flakiness levels per test.
#   Why: see how low it must be.
for p in (0.001, 0.0005, 0.0001):
    # Print how often 600 tests fail for no reason.
    #   Why: even 0.1% each fails nearly half the runs.
    print(f"600 tests at {p:.2%} each → a run fails for no reason {flaky_fail(600, p):.0%} of the time")'''),
    md("""
**45 %** at 0.1 %, **6 %** at 0.01 %. Flaky tests go to quarantine (still run, not blocking) until fixed; a merge
queue tests each PR on top of the others before it lands.
"""),
    code('''# Print the DORA measures: deploy rate, lead time, failure rate, recovery time.
#   Why: the standard way to judge delivery.
print(automate.dora())
# Show where the lead time goes.
#   Why: find what to speed up.
display(pd.DataFrame(automate.LEAD_TIME, columns=["lead time part", "minutes"]))
# Print the build-machine load.
#   Why: capacity to plan for.
print(automate.runner_load())
# Try three identities asking to deploy.
#   Why: only the right repo and branch may deploy to production.
for sub in ("repo:examplebank/helpdesk:environment:production", "repo:examplebank/helpdesk:ref:refs/heads/feature-x",
            "repo:someone-else/fork:environment:production"):
    # Print each identity and the decision.
    #   Why: a feature branch or a fork must be refused.
    print(f"{sub:55} → {automate.trust_policy(sub)}")'''),
    md("""
Review waits (126 min) dominate lead time, not CI (9 min). GitHub Actions needs about 5 busy runners at peak.
Deploy jobs get **short-lived cloud credentials through OIDC**: the cloud role trusts only production-environment
jobs from this repository, so no long-lived key is stored anywhere.
"""),
    md(f"""
## Part B · 60 advisories, 1 that matters {concept_tag(27)}

The dependency scanner reports 60 advisories. Triage everything and Neha's team spends 15 hours a month. Rank by
**exploitation** (is it in CISA's KEV list? what's its EPSS score?) and **reachability** (does our code call it?):
"""),
    code('''# Show how security advisories are filtered down.
#   Why: most don't affect you, so filtering saves time.
display(pd.DataFrame(automate.FUNNEL, columns=["filter", "advisories left"]))
# Show the findings with their priority.
#   Why: fix the most urgent first.
display(pd.DataFrame([{**f, "priority": automate.priority(f)} for f in automate.FINDINGS]))
# Print the hours of triage needed.
#   Why: staff to plan for.
print(automate.triage_hours())'''),
    md("""
**PyYAML 5.3** is reachable and likely exploited (EPSS 0.15): P0, it blocks PR #4412 until the upgrade. urllib3 has
CVSS 7.5 but our code never reaches it: P2. A reviewed **VEX** statement ("not affected, because…") silences a
finding with an expiry date:
"""),
    code('''# Print a finding's priority once marked "not affected" (VEX).
#   Why: documented exceptions stop the same alert recurring.
print(automate.priority(automate.FINDINGS[3], vex={"CVE-2021-33503"}))'''),
    md(f"""
## Part C · Images signed, scanned and admitted {concept_tag(26)}

CI signs each image (keyless, tied to the workflow) and attaches **SLSA provenance**: which repo, commit and workflow
built it. The cluster's admission policy checks both before a pod may start.
"""),
    code('''# Show which images are allowed to run, and why.
#   Why: only signed, scanned images may reach production.
display(pd.DataFrame([{"image": k, "admitted": a[0], "why": a[1]} for k, a in
                      ((k, automate.admit(v)) for k, v in automate.IMAGES.items())]))
# Print the result of rescanning running images.
#   Why: new problems are found after release, too.
print(automate.rescan())'''),
    md("""
The laptop build and the `:latest` tag are refused. New CVEs appear after release, so every live image and every
rollback target (47 digests) is rescanned nightly, in about 16 minutes.
"""),
    md(f"""
## Part D · A prompt version is a hash {concept_tag(12)}

A prompt "version" is the template **plus** the model, tools and parameters it runs with. Hash all of them together:
change any part and it's a new version. Channels (dev, canary, prod, previous) point at hashes, and prod moves only
with a passing eval report for that exact hash.
"""),
    code('''# Start a prompt registry.
#   Why: prompts are versioned like code.
reg = automate.PromptRegistry()
# Add version 12 and get its hash.
#   Why: the hash identifies it exactly.
h12 = reg.add(automate.bundle(world.PROMPT_V12))
# Add version 13.
#   Why: the change to ship.
h13 = reg.add(automate.bundle(world.PROMPT_V13))
# Work out version 13's hash on another model.
#   Why: the same prompt on another model is a different release.
h13_sonnet = automate.bundle_hash(automate.bundle(world.PROMPT_V13, model_id="claude-sonnet"))
# Print the three hashes.
#   Why: they all differ.
print("v12:", h12, "· v13:", h13, "· v13 on another model:", h13_sonnet)
# Record that v12 passed its eval, and move prod to it.
#   Why: the known good version.
reg.record_eval(h12, "PASS"); print(reg.move("prod", h12, "Kiran"))
# Try to move prod to v13 before its eval.
#   Why: must be refused.
print(reg.move("prod", h13, "Sam"))
# Record v13's pass, then move prod.
#   Why: allowed now.
reg.record_eval(h13, "PASS"); print(reg.move("prod", h13, "Sam"))
# Print which version each channel uses.
#   Why: always know what's live.
print("channels:", reg.channels)
# Print the prompt traffic.
#   Why: how many replies each version serves.
print(automate.prompt_traffic())'''),
    md("""
v13's first move is refused: there is no eval report for its hash. After the eval passes, prod moves and `previous` keeps v12
for a 33-second rollback (30 s cache plus requests in flight). Every reply logs its 8-byte hash: 8 MB a day answers
"which prompt said that?".
"""),
    md(f"""
## Part E · The eval gate {concept_tag(5)}

First, ask Asha's question with each prompt. Offline you get the recorded answers; with a Claude key, set `MODEL`
to `"haiku"` (or `"sonnet"`) and a real model answers.
"""),
    code('''# Choose the model: offline, or a Claude model with a key.
#   Why: compare the two prompt versions.
MODEL = "offline"          # or "haiku" / "sonnet" with a Claude key; other providers are not needed here
# Try versions 12 and 13.
#   Why: same question, different prompt.
for v in ("v12", "v13"):
    # Ask the question.
    #   Why: get each answer.
    a = automate.ask(v, MODEL)
    # Print the answer and its grade.
    #   Why: is the new version better?
    print(v, f"({a['by']}):", a["answer"], "\\n   ", automate.grade(a["answer"]), "\\n")'''),
    md("""
The gate compares old and new **on the same cases** (paired). Of the cases whose result changed, b got worse and c
got better. If the change were harmless, each changed case would be a coin flip; McNemar's test asks how surprising b
regressions out of b + c would be.

**✏️ Exercise 2 · McNemar.** Write `mcnemar_p(b, c)`: the one-sided exact p-value, the chance of b or more heads in
b + c fair coin flips: `sum(math.comb(b + c, k) for k in range(b, b + c + 1)) / 2 ** (b + c)`, rounded to 3 places.
"""),
    code('''# Load the maths tools.
#   Why: for combinations.
import math

# Define the p-value of McNemar's exact test.
#   Why: is the new prompt really worse, or is it chance?
def mcnemar_p(b, c):
    # The cases where the two versions disagree.
    #   Why: only these tell them apart.
    n = b + c
    # The chance of at least this many regressions if neither version is better.
    #   Why: a small value means the regressions are real.
    return round(sum(math.comb(n, k) for k in range(b, n + 1)) / 2 ** n, 3)

# Check your function.
#   Why: the results below depend on it.
mcnemar_p = checks.check_mcnemar_p(mcnemar_p)
# Go through each paired comparison.
#   Why: one row per comparison.
for name, r in automate.PAIRED.items():
    # Take the regressions and improvements.
    #   Why: the two counts that matter.
    b, c = r["regressed (b)"], r["improved (c)"]
    # Print them, the p-value and the release decision.
    #   Why: the gate that decides what ships.
    print(f"{name:10} b={b:2} c={c:2} p={mcnemar_p(b, c)} → {automate.gate(b, c, r['critical fails'])}")''',
         '''# Load the maths tools.
#   Why: for combinations.
import math

# Define the p-value of McNemar's exact test.
#   Why: is the new prompt really worse, or is it chance?
def mcnemar_p(b, c):
    raise NotImplementedError   # ✏️ sum of comb(b + c, k) for k = b … b + c, over 2 ** (b + c); round to 3
# Your turn: work out the p-value.
#   Why: is the new prompt really worse, or is it chance?

# Check your function.
#   Why: the results below depend on it.
mcnemar_p = checks.check_mcnemar_p(mcnemar_p)
# Go through each paired comparison.
#   Why: one row per comparison.
for name, r in automate.PAIRED.items():
    # Take the regressions and improvements.
    #   Why: the two counts that matter.
    b, c = r["regressed (b)"], r["improved (c)"]
    # Print them, the p-value and the release decision.
    #   Why: the gate that decides what ships.
    print(f"{name:10} b={b:2} c={c:2} p={mcnemar_p(b, c)} → {automate.gate(b, c, r['critical fails'])}")'''),
    md("""
The draft of v13 regressed 12 and improved 6: p = 0.119, not significant, but **14 critical cases failed** (the old
"3 days" wording slipped back in), so it's blocked whatever the statistics say. The final v13 regressed 2 (within
the noise floor of 5) and improved 12: **PASS**.
"""),
    code('''# Show each test suite: cases, runs, cost, time and when it runs.
#   Why: cheap suites run often, big ones before release.
display(pd.DataFrame(automate.SUITES, columns=["suite", "cases", "runs", "cost", "time", "when"]))
# Print how well the model grader agrees with 300 human labels.
#   Why: an automated grader is only useful if it agrees with people.
print("LLM judge vs 300 human labels, Cohen's kappa:", automate.kappa())'''),
    md("""
The smoke suite (200 cases, $4, 3 min) runs on every prompt or model PR; the full paired suite (2,400 × 3 seeds,
$140, 25 min) before releases. The judge agrees with humans at κ = 0.81, good enough to gate on.
"""),
    *playground("⚙️ 2 · Automate", "Switch v12/v13, move b, c and the critical failures, and watch the gate."),
    md("""
## Questions to take back
1. What is our pipeline's critical path, and what share of runs fail for flaky reasons?
2. How many open dependency advisories do we have, and how many are reachable and exploited?
3. Does a prompt change pass the same gate as a code change, and does the gate check critical cases first?
"""),
    *quick_check(2),
]
