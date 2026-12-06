# Capstone · Your deployment platform · a 15-minute reading guide for managers

**Concepts covered:** all 27, as one design
**You need:** the playground link. No key needed.

## Why this matters to you
One release, PR to 100 %, takes about **4.6 hours** and **$146**. The platform costs about **$10,800 a month**. Every
lever that saves time or money has a price: what you stop catching.

## 1 · The release budget and the monthly plan (5 min)
Open **🏁 Capstone · Your deployment platform** and click **Evaluate my design**. Review is the slowest stage; the
full paired eval the most expensive, but it runs during review.

## 2 · Levers (5 min)
Untick **autoscaling**: about $1,130 a month more and nothing gained. Untick **paired_eval_gate**,
**canary_analysis** and **shadow_check**: 75 minutes and $141.50 saved per release, and three blind spots, including
the "3 days" answer and a 3.1× slower model.

## 3 · The playbook (5 min)
Type a symptom ("some users see old answers", "pods pending for minutes") and read where to look first. The decision
register lists one decision per concept.

> **Takeaway:** safety levers are trades for a risk owner to sign, not for an engineer to switch off quietly.

## Questions to take back to your team
1. What does one release cost us in time and money, and which stage is slowest?
2. Which of the nine levers are on today, and which blind spots are we living with?
3. Which row of the incident playbook would we be least ready for?
