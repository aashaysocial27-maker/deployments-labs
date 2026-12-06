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
    code('''from deplab import capstone, checks, concepts'''),
    md("""
## Part A · One release, PR to 100 %
"""),
    code('''rel = capstone.release()
display(pd.DataFrame(rel))'''),
    md("""
About **4.6 hours** and **$146**. Review is the slowest stage; the full paired eval is the most expensive, but it runs
during review, so it adds cost and no time.

**✏️ Exercise 1 · Within budget?** Write `release_ok(stage_minutes, stage_dollars, max_hours=5.0, max_dollars=150.0)`:
`True` when the minutes add up to at most `max_hours × 60` **and** the dollars to at most `max_dollars`.
"""),
    code('''def release_ok(stage_minutes, stage_dollars, max_hours=5.0, max_dollars=150.0):
    return sum(stage_minutes) <= max_hours * 60 and sum(stage_dollars) <= max_dollars

release_ok = checks.check_release_ok(release_ok)
print("this release is within budget:", release_ok([r["minutes"] for r in rel[:-1]], [r["$"] for r in rel[:-1]]))''',
         '''def release_ok(stage_minutes, stage_dollars, max_hours=5.0, max_dollars=150.0):
    raise NotImplementedError   # ✏️ sum(minutes) ≤ max_hours × 60 and sum(dollars) ≤ max_dollars

release_ok = checks.check_release_ok(release_ok)
print("this release is within budget:", release_ok([r["minutes"] for r in rel[:-1]], [r["$"] for r in rel[:-1]]))'''),
    md("""
## Part B · The platform, a month
"""),
    code('''display(pd.DataFrame(capstone.monthly()))'''),
    md("""
About **$10,800** a month. The LLM API is the biggest line, then the API pods and the GPUs.

## Part C · Levers and what they cost you

Four levers only save money; switching them off loses nothing but money:
"""),
    code('''for lever in ("right_sizing", "autoscaling", "gpu_batching", "artefact_retention"):
    print(f"{lever:20} off →", capstone.compare(capstone.Design(**{lever: False}))["$ a month (yours)"], "$ a month")'''),
    md("""
Autoscaling off costs about $1,130 a month (sizing for peak all day); batching off about $760. Five levers are safety
checks: switching them off saves time or money and opens a blind spot.
"""),
    code('''lean = capstone.Design(paired_eval_gate=False, canary_analysis=False, shadow_check=False)
print(capstone.compare(lean))
display(pd.DataFrame(capstone.blind_spots(lean)))'''),
    md("""
Dropping the paired eval, the canary analysis and the shadow check makes a release 75 minutes faster and $141.50
cheaper, and saves $420 a month. It also means v13-draft's "3 days" answers, a 1 % → 2 % error rise and a model 3.1×
slower could all reach customers. That trade is for a risk owner to decide, which is why it's written down.

## Part D · The decision register

One decision per concept, in the order of the journey:
"""),
    code('''display(pd.DataFrame(capstone.decisions()))'''),
    md("""
## Part E · The incident playbook

When something looks wrong, what do you check first?
"""),
    code('''display(pd.DataFrame(capstone.playbook()))
print(capstone.triage("some users see old answers"))
print(capstone.triage("all pods unready at once"))'''),
    md("""
## Part F · Your design

**✏️ Exercise 2.** Pick your levers, write one sentence for a manager and save it. `deploy_design.json` is what you'd
bring to the design review.
"""),
    code('''mine = capstone.Design()
print(capstone.compare(mine))
path = capstone.save(mine, notes="Keep every lever on: about 4.6 h and $146 a release, $10.8k a month.")
print("Saved", path)''',
         '''mine = capstone.Design()                     # ✏️ switch levers off, e.g. canary_analysis=False
print(capstone.compare(mine))
path = capstone.save(mine, notes="")            # ✏️ your recommendation, one sentence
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
