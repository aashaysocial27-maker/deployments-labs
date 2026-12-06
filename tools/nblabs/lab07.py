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
    code('''from deplab import checks, operate'''),
    md(f"""
## Part A · Three probes, three jobs {concept_tag(10)}

Kubernetes asks each pod three different questions. Each detects trouble after period × failure threshold seconds.
"""),
    code('''display(pd.DataFrame(operate.probe_table()))
print("false restarts a day across 24 pods:", operate.false_restarts_a_day())'''),
    md("""
Readiness answers "can **this pod** serve?". If it checks a dependency every pod shares, one slow dependency takes
every pod out at once. A 40-second Redis slowdown, both ways:
"""),
    code('''print("readiness checks shared Redis:", operate.redis_blip(True))
print("readiness checks only the pod:", operate.redis_blip(False))'''),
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
    return round(burn * hours / 720, 4)

budget_used = checks.check_budget_used(budget_used)
print("3 December, 16× for 12 minutes:", f"{budget_used(16, 0.2):.2%}")
display(pd.DataFrame(operate.rule_table()))''',
         '''def budget_used(burn, hours):
    raise NotImplementedError   # ✏️ burn × hours ÷ 720, rounded to 4

budget_used = checks.check_budget_used(budget_used)
print("3 December, 16× for 12 minutes:", f"{budget_used(16, 0.2):.2%}")
display(pd.DataFrame(operate.rule_table()))'''),
    code('''print("8 % of replies slow → burn rate", operate.burn_rate(0.08))
print("page? long window 16×, short window 16×:", operate.should_page(16, 16))
print("page? long window 16×, short window 0.5× (already fixed):", operate.should_page(16, 0.5))
print(operate.ALERTS)'''),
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
for change in ("flag", "prompt", "model", "schema contract step"):
    print(operate.pick_rollback(change))
print(operate.mttr())
display(pd.DataFrame(operate.three_december()))
print(operate.INCIDENTS_2026)'''),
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
