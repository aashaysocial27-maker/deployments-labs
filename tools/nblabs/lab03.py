"""Lab 3 · Models: Airflow (25), MLflow (24), model versioning (22), model registry (23)."""
from nbcommon import SETUP, code, colab_badge, concept_header, concept_tag, md, playground, quick_check

NAME = "03_models"

CELLS = [
    md(f"""
# Lab 3 · Models

{colab_badge(NAME)}

**Time:** about 60 minutes · **Level:** intermediate · **Runs:** free, no key needed

The assistant also depends on a model ExampleBank trains itself: the **reranker** that orders policy chunks before the
LLM reads them. Meera retrains it nightly. On 3 December a new version, v8, went to production and replies slowed from
1.9 s towards 6.4 s. This lab follows the reranker from training run to the `production` alias, and shows what would
have stopped v8.
"""),
    concept_header(3),
    md("## Setup"),
    code(SETUP),
    code('''# Load the course helpers: checks, model tools and the bank's pretend world.
#   Why: trained models need their own release process.
from deplab import checks, models, world'''),
    md(f"""
## Part A · The nightly retrain {concept_tag(25)}

An **Airflow** DAG runs when new labelled clicks arrive (a dataset trigger, not a clock). GPU tasks share a pool of 2
slots. Each day is its own **partition**, so a backfill can run days in parallel.
"""),
    code('''# Show the training steps, their minutes and which machines they use.
#   Why: plan the training pipeline.
display(pd.DataFrame(models.DAG, columns=["task", "minutes", "pool"]))
# Print a summary.
#   Why: total time and cost.
print(models.dag_summary())
# Show what re-running old data costs (backfill).
#   Why: a cost to plan for.
display(pd.DataFrame(models.backfill_table()))
# Print the 1 December service promise.
#   Why: what the pipeline must meet.
print(models.SLA_1_DEC)'''),
    md("""
112 GPU minutes a night, well inside the 600-minute budget. Backfilling 30 days takes **25 h** one at a time, **7 h**
four at a time. The 1 December run registered its candidate at 01:58, 62 minutes inside its SLA.

## Part B · Is the gain real? """ + concept_tag(24) + """

**MLflow** records every run: parameters, metrics, tags, artefacts. Meera trained v8 with 5 seeds on the same fixed
evaluation set:
"""),
    code('''# Print version 8's scores across seeds, its average and spread, and version 7's.
#   Why: one run can be lucky; several show the real score.
print("v8 seeds:", models.SEEDS_V8, "→", models.seed_stats(), "· v7:", models.V7)
# Check a run for missing tags.
#   Why: a run you can't trace can't be released.
print("missing tags on a run:", models.run_ok({"git_commit": "4f2e91c", "seed": 0}))
# Print the storage needed a month without a retention rule.
#   Why: old runs pile up.
print("storage a month without retention:", models.storage_tb(), "TB")'''),
    md("""
Seeds alone move nDCG by about 0.003. A gain is **real** when it's bigger than a few standard deviations of that
noise. Two models each have their own noise, so combine them: pooled sd = √(sd_new² + sd_old²).

**✏️ Exercise 1 · Real gain.** Write `real_gain(mean_new, sd_new, mean_old, sd_old, k=3)`: return `True` when
`mean_new − mean_old` is greater than `k × pooled sd`.
"""),
    code('''# Load the maths tools.
#   Why: for the square root.
import math

# Define whether a gain is real, not just noise.
#   Why: don't ship a "better" model that's only luckier.
def real_gain(mean_new, sd_new, mean_old, sd_old, k=3):
    # The gain must beat 3 times the combined spread.
    #   Why: a safe margin against chance.
    return mean_new - mean_old > k * math.sqrt(sd_new ** 2 + sd_old ** 2)

# Check your function.
#   Why: the results below depend on it.
real_gain = checks.check_real_gain(real_gain)
# Print the result for v8 against v7.
#   Why: a real gain.
print("v8 vs v7:", real_gain(0.810, 0.003, 0.780, 0.004), models.real_gain(0.810, 0.003, 0.780, 0.004))
# Print it for a tiny gain.
#   Why: just noise.
print("a 0.005 'gain':", real_gain(0.805, 0.004, 0.800, 0.004), models.real_gain(0.805, 0.004, 0.800, 0.004))''',
         '''# Load the maths tools.
#   Why: for the square root.
import math

# Define whether a gain is real, not just noise.
#   Why: don't ship a "better" model that's only luckier.
def real_gain(mean_new, sd_new, mean_old, sd_old, k=3):
    # Your turn: compare the gain with the combined spread.
    #   Why: don't ship a "better" model that's only luckier.
    raise NotImplementedError   # ✏️ gain > k × √(sd_new² + sd_old²)

# Check your function.
#   Why: the results below depend on it.
real_gain = checks.check_real_gain(real_gain)
# Print the result for v8 against v7.
#   Why: a real gain.
print("v8 vs v7:", real_gain(0.810, 0.003, 0.780, 0.004), models.real_gain(0.810, 0.003, 0.780, 0.004))
# Print it for a tiny gain.
#   Why: just noise.
print("a 0.005 'gain':", real_gain(0.805, 0.004, 0.800, 0.004), models.real_gain(0.805, 0.004, 0.800, 0.004))'''),
    md("""
v8's gain of 0.030 is **6 pooled sd**: real. A 0.005 gain is 0.9 sd: noise. So v8 really was more accurate. What
nobody checked was its speed.

## Part C · What a version changes """ + concept_tag(22) + """

A model version is more than a score: latency and cost go on the model card too.
"""),
    code('''# Show the cost of each model version.
#   Why: better must also be affordable.
display(pd.DataFrame(models.cost_table()))
# Check versions 8 and 8.1 in shadow.
#   Why: run the new model on real traffic without customers seeing it.
for v in ("v8", "v8.1"):
    # Print the shadow result.
    #   Why: is it safe to switch?
    print(models.shadow_check(v))
# Try three kinds of change.
#   Why: each needs a different version number.
for change in ("new training data, same features", "new features or architecture", "different input or output contract"):
    # Print the version bump for each.
    #   Why: tells users whether something might break.
    print(f"{change:40} → {models.semver(change)} version")'''),
    md("""
v8 takes 140 ms per batch against v7's 45: **3.1×** slower and 3.1× the cost ($2.2 a day instead of $0.7). A **24-hour
shadow check** (the candidate scores live traffic, its results are discarded) with a 1.5× latency limit holds v8.
v8.1 keeps most of the gain (0.805) at 1.2× and passes.

## Part D · The registry and its aliases """ + concept_tag(23) + """

Pods load whatever the `production` alias points at. Moving it needs four pieces of evidence; `previous` stays warm
for rollback.
"""),
    code('''# Start a model registry.
#   Why: one place records which model is live and why.
reg = models.Registry()
# Try to promote v8 with only an eval report.
#   Why: must be refused without full evidence.
print(reg.promote("v8", {"eval report": "run 812"}, "14:00"))
# Promote v8 with all the evidence.
#   Why: allowed now.
print(reg.promote("v8", {e: "✓" for e in models.EVIDENCE}, "14:00"))
# Roll back.
#   Why: a bad model must be reversible in minutes.
print(reg.rollback("14:10"))
# Print the aliases.
#   Why: which version is live now.
print("aliases:", reg.aliases)
# Show the 3 December incident.
#   Why: a real case where rollback mattered.
display(pd.DataFrame(world.INCIDENT, columns=["3 December", "what happened"]))'''),
    md("""
On 3 December the promotion had evidence for accuracy but no shadow report. At 14:10 Kiran moved the alias back to
`previous`; all 12 reranker pods had reloaded v7 by 14:13. Today the registry refuses a promotion without all four
links, and v8.1 went through the shadow check first.
"""),
    *playground("🧪 3 · Models", "Compare two models' scores, then shadow v8 or v8.1 against your latency limit."),
    md("""
## Questions to take back
1. When a model's score improves, do we know how much of that is seed-to-seed noise?
2. Does a model's card record its latency and cost, and is there a limit a new version must stay under?
3. Which model version is serving right now, and how long would it take to go back to the previous one?
"""),
    *quick_check(3),
]
