# Lab 7 · Operate · a 10-minute guide for managers

**Concepts covered:** 25 Health checks · 26 Alerts and dashboards · 27 Rollbacks
**You need:** the playground link. No key needed.

## Why this matters to you
3 December: page at 14:04, rollback at 14:10, recovered at 14:14. MTTR was **12 minutes**, and **6** of them were
deciding what to do. Burn-rate alerts cut pages from **160 to 3** a month. MTTR fell from 31 to 18 minutes over 2026.

## 1 · A Redis blip (3 min) · concept 25
Open **🩺 7 · Operate**, tick **Readiness checks the shared Redis** and click **Check**: every pod out at once.

## 2 · Burn rates (4 min) · concept 26
Set burn 14.4 for 1 hour: 2 % of the month's budget. Read the alert rules.

## 3 · Rollback (3 min) · concept 27
Pick what changed: a flag goes back in 2 s, a model alias in 2 minutes; a schema contract step can't.

> **Takeaway:** notice fast, decide fast, go back with one tool.

## Questions to take back to your team
1. Do our readiness probes check anything every pod shares?
2. How many pages did on-call get last month, and how many needed a human?
3. For each kind of change, how long does going back take?
