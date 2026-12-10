"""Lab 4 · Cloud: infrastructure as code (15), high availability (16), serverless (17)."""
from nbcommon import SETUP, code, colab_badge, concept_header, concept_tag, md, playground, quick_check

NAME = "04_cloud"

CELLS = [
    md(f"""
# Lab 4 · Cloud

{colab_badge(NAME)}

**Time:** about 60 minutes · **Level:** intermediate · **Runs:** free, no key needed

The image needs somewhere to run: a cluster across three zones in Mumbai, a database, a queue and 180 cloud
resources in all. Nobody clicks them into existence; they're code, reviewed like code.
"""),
    concept_header(4),
    md("## Setup"),
    code(SETUP),
    code('''from deplab import checks, cloud
# What: Load the course helpers: checks and cloud tools. Why: the cloud setup is code too, and needs the same care.'''),
    md(f"""
## Part A · Infrastructure as code {concept_tag(15)}

**Terraform** describes the resources; `plan` shows what will change; `apply` changes it, from CI only. One state
file for everything is slow to plan and dangerous to apply, so Kiran split it into six stacks.
"""),
    code('''display(pd.DataFrame(cloud.STACKS.items(), columns=["stack", "resources"]))
# What: Show each infrastructure stack and its resources. Why: small stacks limit what one change can break.
print(cloud.blast_radius())   # What: Print the worst one change could break (blast radius). Why: keep it small.
print(cloud.cost_diff())   # What: Print the cost change from a plan. Why: see the bill before applying.'''),
    md("""
Plans run in 8 s instead of 40, and a bad apply can touch at most 41 resources instead of 180. Every plan carries a
**cost diff**: doubling the GPU pool adds $1,460 a month, and someone has to say yes. **Policy as code** (conftest)
reads the plan before anyone approves it:
"""),
    code('''for name, plan in [("destroys the database", {"delete": ["aws_db_instance.main"]}),
                   ("GPU pool 2 → 4", {"monthly_delta": 1_460}),
                   ("opens SSH to the internet", {"create": ["aws_security_group_rule.ssh_0.0.0.0/0"]}),
                   ("adds a log bucket", {"create": ["aws_s3_bucket.logs"]})]:
    # What: Four planned changes: deleting the database, doubling GPUs, opening SSH to the internet, and adding a log bucket. Why: some changes must be blocked or reviewed automatically.
    print(f"{name:28} → {cloud.plan_policy(plan)}")
    # What: Print the policy decision for each. Why: dangerous changes stop before they run.
print("140 infra PRs:", cloud.POLICY_140)
# What: Print the results across 140 infrastructure changes. Why: what the policy caught in practice.'''),
    md(f"""
## Part B · How available is it, end to end? {concept_tag(16)}

Parts that are **all needed** (in series) multiply. Redundant copies, **any one enough** (in parallel), fail only
together: 1 − (1 − a)ⁿ. Three zones at 99.5 % each are 1 − 0.005³ ≈ 99.99999 %.

**✏️ Exercise 1 · End to end.** Write `end_to_end(parts)`: multiply the parts together; a tuple `(a, n)` means n
copies of availability a, any one enough. Round to 4 places.
"""),
    code('''def end_to_end(parts):
    # What: Define the availability of a chain of parts. Why: the service is only up when every part is.
    out = 1.0   # What: Start at 100%. Why: each part can only lower it.
    for p in parts:   # What: Go through each part. Why: all must be up.
        out *= 1 - (1 - p[0]) ** p[1] if isinstance(p, tuple) else p
        # What: Multiply by its availability; for copies, by the chance not all are down. Why: copies raise a part's availability sharply.
    return round(out, 4)   # What: Return it, to 4 places. Why: the service's availability.

end_to_end = checks.check_end_to_end(end_to_end)   # What: Check your function. Why: the result below depends on it.
display(pd.DataFrame(cloud.PARTS, columns=["part", "availability (or copies)"]))
# What: Show each part's availability. Why: the weakest link stands out.
print("end to end:", end_to_end([(0.995, 3), 0.9995, 0.999, 0.9999]))
# What: Print the end-to-end availability. Why: lower than any single part.''',
         '''def end_to_end(parts):
    # What: Define the availability of a chain of parts. Why: the service is only up when every part is.
    raise NotImplementedError   # ✏️ multiply; a tuple (a, n) → 1 − (1 − a) ** n; round to 4
    # What: Your turn: multiply the parts' availabilities, handling copies. Why: the service is only up when every part is.

end_to_end = checks.check_end_to_end(end_to_end)   # What: Check your function. Why: the result below depends on it.
display(pd.DataFrame(cloud.PARTS, columns=["part", "availability (or copies)"]))
# What: Show each part's availability. Why: the weakest link stands out.
print("end to end:", end_to_end([(0.995, 3), 0.9995, 0.999, 0.9999]))
# What: Print the end-to-end availability. Why: lower than any single part.'''),
    code('''print("without a fallback:", cloud.availability())
# What: Print the availability without a fallback. Why: the baseline.
print("with a human-handover fallback:", cloud.availability(fallback=True))
# What: Print it with a handover to a person as a fallback. Why: customers still get help when the AI is down.'''),
    md("""
**99.84 %**: about 69 minutes down a month, 43 of them from the LLM API, 22 from Postgres. The zones are no longer
the problem; the single external dependency is. A fallback that hands customers to a human queue when the LLM is down
lifts it to **99.90 %**. Game days (planned failure drills) check that the fallback actually works.

## Part C · Functions for spiky events """ + concept_tag(17) + """

Dispute events (PowerCo's refund confirmations) arrive in bursts and go through a queue to a function. How many run at
once? **Little's law**: in flight = arrival rate × time each takes.
"""),
    code('''for rate, secs in [(12, 1.5), (60, 1.5), (60, 3.0), (20, 2.5)]:
    # What: Try four event rates and durations. Why: size serverless functions.
    print(f"{rate:3} events/s × {secs} s = {cloud.concurrency(rate, secs)} running at once")
    # What: Print how many run at once. Why: limits and costs depend on it.
print(cloud.serverless_cost())   # What: Print the serverless cost. Why: compare with always-on servers.'''),
    md("""
12 a second at 1.5 s is 18 concurrent; a surge of 60 is 90; if the LLM slows to 3 s, it doubles to 180. Reserved
concurrency and the queue absorb it. A queue delivers **at least once**, so the handler must be idempotent:
"""),
    code('''print(cloud.retries())
# What: Print the retry policy and what it causes. Why: careless retries multiply load during an outage.'''),
    md("""
Without idempotency, three deliveries refund ₹7,020. A conditional write on the event ID (write only if it doesn't
exist yet) makes the second and third do nothing: ₹2,340, once.
"""),
    *playground("☁️ 4 · Cloud", "Add the fallback, change the event rate, and read three plans through the policy."),
    md("""
## Questions to take back
1. Could we rebuild our production infrastructure from code alone? How long would it take?
2. What is our end-to-end availability, and which single dependency costs us the most minutes a month?
3. Which of our event handlers would do something twice if an event were delivered twice?
"""),
    *quick_check(4),
]
