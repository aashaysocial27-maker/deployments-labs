"""Lab 0 · From security to deployment: the assistant is built and defended; now change it safely, every day."""
from nbcommon import SECURITY_REPO, SETUP, code, colab_badge, md, playground, quick_check

NAME = "00_from_security_to_deployment"

CELLS = [
    md(f"""
# Lab 0 · From security to deployment

{colab_badge(NAME)}

**Time:** about 30 minutes · **Level:** beginner · **Runs:** free, no key needed

Over six tracks you built the HelpDesk assistant, proved it answers correctly and, in the
[AI Security track]({SECURITY_REPO}), defended it. This track asks the question every team meets next: **how do we
change it safely, about 12 times a week, for a million customers a day?**

One change runs through the whole track. Error analysis found the assistant telling customers refunds take
"3 days". Policy POL-12 §3 says **within 5 working days**. Sam opens **PR #4412**: refund prompt v13. Kiran (platform),
Meera (ML), Neha (security) and the pipeline will carry it from merge to Asha's next question.
"""),
    md("## Setup"),
    code(SETUP),
    code('''from deplab import bridge, checks, concepts, world
# What: Load the course helpers: the bridge, checks, concepts and the bank's pretend world. Why: they let you practise shipping changes safely, with no real customers.
from IPython.display import HTML, display
# What: Load tools to show web content in the notebook. Why: the concept map is drawn as a web page.
display(HTML(concepts.map_html()))
# What: Show the map linking each deployment concept to the earlier tracks. Why: build on what learners already know.'''),
    md("""
## Part A · One change, two answers

The same question, before and after the PR. The "critical case" is the eval check that the refund time matches
POL-12 §3.
"""),
    code('''for k, v in bridge.one_change().items():
    # What: Go through one change, from edit to customers, part by part. Why: a one-line prompt change still has to travel the whole path.
    print(f"{k}:\\n   {v}\\n")   # What: Print each part. Why: see every step it passes through.'''),
    md("""
v12 fails the critical case; v13 passes it. A one-sentence change to a prompt alters what a million customers a day
hear, so it goes through the same path as code: tested, released gradually, ready to roll back.

## Part B · Anatomy of one change

From merge to every customer, the seven steps of this track:
"""),
    code('''display(pd.DataFrame(bridge.anatomy()))   # What: Show the parts of a deployment. Why: each one can fail.
display(pd.DataFrame(bridge.scale()))   # What: Show the scale it runs at. Why: small mistakes affect many customers.'''),
    md("""
## Part C · Speed and stability, as numbers

Teams measure delivery with four numbers (DORA): **deploys a week**, **lead time**, **change failure rate** and
**time to recover**. ExampleBank ships 12 changes a week, and 4 % of them need fixing.

**✏️ Exercise 1 · Failed changes a week.** Write `failed_per_week(deploys, change_failure_rate)`: deploys × change
failure rate, rounded to 2 places.
"""),
    code('''def failed_per_week(deploys, change_failure_rate):
    # What: Define how many changes a week fail. Why: the number customers actually feel.
    return round(deploys * change_failure_rate, 2)
    # What: Deploys a week times the share that fail. Why: shipping more often needs a lower failure rate.

failed_per_week = checks.check_failed_per_week(failed_per_week)
# What: Check your function. Why: the number below depends on it.
print("failed changes a week:", failed_per_week(12, 0.04))
# What: Print the failures for 12 deploys at 4%. Why: about one bad change every two weeks.''',
         '''def failed_per_week(deploys, change_failure_rate):
    # What: Define how many changes a week fail. Why: the number customers actually feel.
    raise NotImplementedError   # ✏️ deploys × rate, rounded to 2 places
    # What: Your turn: work out the failed changes a week. Why: the number customers actually feel.

failed_per_week = checks.check_failed_per_week(failed_per_week)
# What: Check your function. Why: the number below depends on it.
print("failed changes a week:", failed_per_week(12, 0.04))
# What: Print the failures for 12 deploys at 4%. Why: about one bad change every two weeks.'''),
    md("""
About **0.48** a week: roughly one bad change every two weeks. Each one is caught by an alert, rolled back and
fixed; the median time to recover is 18 minutes. Fast and safe come together: small, frequent changes are easier to
test and to undo.

## Part D · What changes from the Security track
"""),
    code('''display(pd.DataFrame(bridge.what_changes()))
# What: Show what changes when an AI app is deployed instead of normal code. Why: prompts and models change behaviour without a code change.'''),
    md("""
## Part E · The journey

Where PR #4412 goes in each lab, and which concepts it meets:
"""),
    code('''display(pd.DataFrame(bridge.journey()))
# What: Show the journey through the course's labs. Why: see where each skill is built.'''),
    *playground("🌉 0 · From security to deployment", "Press the button to see PR #4412's two answers and its path."),
    md("""
## Questions to take back
1. How many production changes do we ship a week, and what share of them need a fix?
2. Is a prompt change treated like a code change in our pipeline: tested, gated and reversible?
3. How long did our last rollback take, from the alert to recovered?
"""),
    *quick_check(0),
]
