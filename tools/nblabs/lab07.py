"""Lab 7 · Operate: health checks (10), alerts and dashboards (11), rollbacks (13)."""
from nbcommon import SETUP, code, colab_badge, concept_header, concept_tag, md, playground, quick_check

NAME = "07_operate"

CELLS = [
    md(f"""
# Lab 7 · Operate

{colab_badge(NAME)}

**Time:** about 60 minutes · **Level:** intermediate · **Runs:** free, no key needed

Releases go wrong sometimes. What matters is how fast you notice and how fast you go back. On 3 December the reranker
incident went from page to recovered in 10 minutes. This lab shows the probes, alerts and rollback tool that made that
possible.
"""),
    concept_header(7),
    md("## Setup"),
    code(SETUP),
    code('''from deplab import checks, operate
# What: Load the course helpers: checks and operations tools. Why: once live, the service must be watched and fixed fast.'''),
    md(f"""
## Part A · Three probes, three jobs {concept_tag(10)}

Kubernetes asks each pod three different questions. Each detects trouble after period × failure threshold seconds.
"""),
    code('''display(pd.DataFrame(operate.probe_table()))
# What: Show the health checks (probes) and what each does. Why: wrong probes restart healthy servers or keep broken ones.
print("false restarts a day across 24 pods:", operate.false_restarts_a_day())
# What: Print false restarts a day across 24 pods. Why: each restart drops customers mid-chat.'''),
    md("""
Readiness answers "can **this pod** serve?". If it checks a dependency every pod shares, one slow dependency takes
every pod out at once. A 40-second Redis slowdown, both ways:
"""),
    code('''print("readiness checks shared Redis:", operate.redis_blip(True))
# What: Print what happens in a cache blip when the readiness check includes the shared cache. Why: one shared blip can take every pod out at once.
print("readiness checks only the pod:", operate.redis_blip(False))
# What: Print the same when it checks only the pod itself. Why: the service keeps running.'''),
    md("""
Shared check: **all 18 pods unready, an outage**. Local check: only pod q8 is out for about 30 s; the rest shed
excess load with 429. Liveness checks only that the process answers; a liveness probe that checks dependencies
restarts healthy pods in waves.

## Part B · Alerts on the error budget """ + concept_tag(11) + """

The SLO: 99.5 % of replies under 3 s, over 30 days (720 hours). The other 0.5 % is the **error budget**. The **burn
rate** is how fast you spend it: 1× uses exactly the budget in 30 days.

**✏️ Exercise 1 · Budget spent.** Write `budget_used(burn, hours)`: burn × hours ÷ 720, rounded to 4 places.
"""),
    code('''def budget_used(burn, hours):
    # What: Define how much of the monthly error budget an incident uses. Why: the budget says how much failure the promise allows.
    return round(burn * hours / 720, 4)
    # What: Burn rate times hours, divided by the 720 hours in a month. Why: the share of the month's allowance used.

budget_used = checks.check_budget_used(budget_used)   # What: Check your function. Why: the numbers below depend on it.
print("3 December, 16× for 12 minutes:", f"{budget_used(16, 0.2):.2%}")
# What: Print the 3 December incident's share. Why: 16 times too fast for 12 minutes.
display(pd.DataFrame(operate.rule_table()))   # What: Show the alert rules. Why: when to wake someone up.''',
         '''def budget_used(burn, hours):
    # What: Define how much of the monthly error budget an incident uses. Why: the budget says how much failure the promise allows.
    raise NotImplementedError   # ✏️ burn × hours ÷ 720, rounded to 4
    # What: Your turn: work out the share of the error budget used. Why: the budget says how much failure the promise allows.

budget_used = checks.check_budget_used(budget_used)   # What: Check your function. Why: the numbers below depend on it.
print("3 December, 16× for 12 minutes:", f"{budget_used(16, 0.2):.2%}")
# What: Print the 3 December incident's share. Why: 16 times too fast for 12 minutes.
display(pd.DataFrame(operate.rule_table()))   # What: Show the alert rules. Why: when to wake someone up.'''),
    code('''print("8 % of replies slow → burn rate", operate.burn_rate(0.08))
# What: Print the burn rate when 8% of replies are slow. Why: how fast the budget is being used.
print("page? long window 16×, short window 16×:", operate.should_page(16, 16))
# What: Print whether to page someone when both windows are high. Why: a real, ongoing problem.
print("page? long window 16×, short window 0.5× (already fixed):", operate.should_page(16, 0.5))
# What: Print it when the short window has recovered. Why: don't wake someone for a problem already fixed.
print(operate.ALERTS)   # What: Print the alert setup. Why: the agreed rules.'''),
    md("""
A 14.4× burn for an hour spends 2 % of the month's budget: page someone. 3 December burned 16× for 12 minutes,
**0.44 %**. Requiring both a long and a short window to burn means pages arrive fast and stop once it's fixed. Moving
from threshold alerts to burn-rate alerts took pages from 160 to 3 a month, and precision from 12 % to 85 %. Each
deploy, flag, prompt and alias change is an **annotation** on the dashboards, which is how the 14:04 page pointed
straight at the v8 promotion.

## Part C · One rollback tool """ + concept_tag(13) + """

Every kind of change has its own undo, and one tool knows them all. Some changes can't be undone; they're labelled
before they ship.
"""),
    code('''display(pd.DataFrame(operate.rollback_table()))
# What: Show the rollback options and how fast each is. Why: the fastest safe undo limits the damage.
for change in ("flag", "prompt", "model", "schema contract step"):
    # What: Try four kinds of change. Why: each is undone differently.
    print(operate.pick_rollback(change))
    # What: Print the right rollback for each. Why: flags and prompts undo in seconds; schema changes take steps.
print(operate.mttr())   # What: Print the average time to recover. Why: a key DORA measure.
display(pd.DataFrame(operate.three_december()))
# What: Show the 3 December incident timeline. Why: a real case to learn from.
print(operate.INCIDENTS_2026)   # What: Print this year's incidents. Why: the trend to improve on.'''),
    md("""
A flag goes back in 2 s, a prompt in 30 s, a model alias in 2 min, an image in 3 min. MTTR on 3 December was 12
minutes, and half of it was **deciding**: annotations and a single tool shrink that part most. In 2026, 9 of 14
incidents were rolled back (median 11 min), and MTTR fell from 31 to 18 minutes over four quarters. Rollback drills
keep the tool working.
"""),
    *playground("🩺 7 · Operate", "Put shared Redis in readiness, change the burn rate, and pick what to roll back."),
    md("""
## Questions to take back
1. Do our readiness probes check anything shared by every pod?
2. How many pages did on-call get last month, and how many needed a human?
3. For each kind of change we ship, how long does going back take, and which can't be undone?
"""),
    *quick_check(7),
]
