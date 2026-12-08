"""Capstone · Your deployment platform: a release budget, a monthly plan, a decision register and a playbook."""
from nbcommon import SETUP, code, colab_badge, md, playground, quick_check

NAME = "08_capstone"

CELLS = [
    md(f"""
# Capstone · Your deployment platform

{colab_badge(NAME)}

**Time:** about 60 minutes · **Level:** intermediate · **Runs:** free, no key needed

All 27 concepts on one page: what one release costs in time and money, what the platform costs a month, the
decision behind each concept, and where to look first when something goes wrong. Then switch levers off and see what
you save and what you lose.
"""),
    md("## Setup"),
    code(SETUP),
    code('''# Load the course helpers: the capstone, checks and concepts.
#   Why: the capstone puts every earlier lab together into one design.
from deplab import capstone, checks, concepts'''),
    md("""
## Part A · One release, PR to 100 %
"""),
    code('''# Get the release plan: time and cost of each stage.
#   Why: a release process that's too slow gets skipped.
rel = capstone.release()
# Show it.
#   Why: see where the minutes and dollars go.
display(pd.DataFrame(rel))'''),
    md("""
About **4.6 hours** and **$146**. Review is the slowest stage; the full paired eval is the most expensive, but it runs
during review, so it adds cost and no time.

**✏️ Exercise 1 · Within budget?** Write `release_ok(stage_minutes, stage_dollars, max_hours=5.0, max_dollars=150.0)`:
`True` when the minutes add up to at most `max_hours × 60` **and** the dollars to at most `max_dollars`.
"""),
    code('''# Define whether a release fits the time and cost budget.
#   Why: the promise the team makes to the business.
def release_ok(stage_minutes, stage_dollars, max_hours=5.0, max_dollars=150.0):
    # Total minutes and total dollars must both be within their limits.
    #   Why: both matter.
    return sum(stage_minutes) <= max_hours * 60 and sum(stage_dollars) <= max_dollars

# Check your function.
#   Why: the result below depends on it.
release_ok = checks.check_release_ok(release_ok)
# Print whether this release fits, leaving out the total row.
#   Why: the answer the team needs.
print("this release is within budget:", release_ok([r["minutes"] for r in rel[:-1]], [r["$"] for r in rel[:-1]]))''',
         '''# Define whether a release fits the time and cost budget.
#   Why: the promise the team makes to the business.
def release_ok(stage_minutes, stage_dollars, max_hours=5.0, max_dollars=150.0):
    # Your turn: check both totals against the budget.
    #   Why: the promise the team makes to the business.
    raise NotImplementedError   # ✏️ sum(minutes) ≤ max_hours × 60 and sum(dollars) ≤ max_dollars

# Check your function.
#   Why: the result below depends on it.
release_ok = checks.check_release_ok(release_ok)
# Print whether this release fits, leaving out the total row.
#   Why: the answer the team needs.
print("this release is within budget:", release_ok([r["minutes"] for r in rel[:-1]], [r["$"] for r in rel[:-1]]))'''),
    md("""
## Part B · The platform, a month
"""),
    code('''# Show the monthly cost of each part.
#   Why: the ongoing budget to ask for.
display(pd.DataFrame(capstone.monthly()))'''),
    md("""
About **$10,800** a month. The LLM API is the biggest line, then the API pods and the GPUs.

## Part C · Levers and what they cost you

Four levers only save money; switching them off loses nothing but money:
"""),
    code('''# Switch off each cost lever in turn.
#   Why: see what each one saves.
for lever in ("right_sizing", "autoscaling", "gpu_batching", "artefact_retention"):
    # Print the monthly cost without it.
    #   Why: the case for keeping it.
    print(f"{lever:20} off →", capstone.compare(capstone.Design(**{lever: False}))["$ a month (yours)"], "$ a month")'''),
    md("""
Autoscaling off costs about $1,130 a month (sizing for peak all day); batching off about $760. Five levers are safety
checks: switching them off saves time or money and opens a blind spot.
"""),
    code('''# A lean design: no paired eval gate, no canary analysis, no shadow check.
#   Why: a tempting shortcut.
lean = capstone.Design(paired_eval_gate=False, canary_analysis=False, shadow_check=False)
# Print it compared with the full design.
#   Why: what it saves.
print(capstone.compare(lean))
# Show what you'd stop catching.
#   Why: the risk you'd be accepting.
display(pd.DataFrame(capstone.blind_spots(lean)))'''),
    md("""
Dropping the paired eval, the canary analysis and the shadow check makes a release 75 minutes faster and $141.50
cheaper, and saves $420 a month. It also means v13-draft's "3 days" answers, a 1 % → 2 % error rise and a model 3.1×
slower could all reach customers. That trade is for a risk owner to decide, which is why it's written down.

## Part D · The decision register

One decision per concept, in the order of the journey:
"""),
    code('''# Show the key decisions and the reasons for them.
#   Why: a reviewer can follow and challenge each one.
display(pd.DataFrame(capstone.decisions()))'''),
    md("""
## Part E · The incident playbook

When something looks wrong, what do you check first?
"""),
    code('''# Show the incident playbook.
#   Why: a fast, agreed response when something goes wrong.
display(pd.DataFrame(capstone.playbook()))
# Print what to do when some users see old answers.
#   Why: usually a mixed rollout or a stale cache.
print(capstone.triage("some users see old answers"))
# Print what to do when every pod is unready at once.
#   Why: usually a shared dependency in the readiness check.
print(capstone.triage("all pods unready at once"))'''),
    md("""
## Part F · Your design

**✏️ Exercise 2.** Pick your levers, write one sentence for a manager and save it. `deploy_design.json` is what you'd
bring to the design review.
"""),
    code('''# Your design.
#   Why: the one you'd recommend.
mine = capstone.Design()
# Print it compared with the course's design.
#   Why: see the effect of your changes.
print(capstone.compare(mine))
# Save it with your recommendation.
#   Why: a record of the decision.
path = capstone.save(mine, notes="Keep every lever on: about 4.6 h and $146 a release, $10.8k a month.")
# Print where it was saved.
#   Why: so you can find it.
print("Saved", path)''',
         '''# Your design: switch levers off here.
#   Why: the one you'd recommend.
mine = capstone.Design()                     # ✏️ switch levers off, e.g. canary_analysis=False
# Print it compared with the course's design.
#   Why: see the effect of your changes.
print(capstone.compare(mine))
# Save it with your one-sentence recommendation.
#   Why: a record of the decision.
path = capstone.save(mine, notes="")            # ✏️ your recommendation, one sentence
# Print where it was saved.
#   Why: so you can find it.
print("Saved", path)'''),
    *playground("🏁 Capstone · Your deployment platform", "Switch levers off; read the release budget and what you lose."),
    md("""
## Where next

You've followed Asha through seven tracks: the **LLM** that writes her reply, the **RAG** pipeline that finds POL-12,
the **system** that serves a million chats a day, the **agent** that opens her dispute, the **evals** that prove it
works, the **defences** that keep it safe, and now the **deployment** path that changes it safely, 12 times a week.
The decision register above is the deployment design on one page.

## Questions to take back
1. What does one release cost us in time and money, and which stage is slowest?
2. Which of the nine levers are on today, and which blind spots are we living with?
3. Which row of the incident playbook would we be least ready for?
"""),
    *quick_check(8),
]
