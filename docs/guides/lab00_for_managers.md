# Lab 0 · From security to deployment · a 15-minute guide for managers

**Concepts covered:** the bridge from the AI Security track
**You need:** the playground link. No key needed.

## Why this matters to you
Your team will change the assistant about **12 times a week**. A one-sentence prompt change alters what a million
customers a day hear. With a 4 % change failure rate, about **one change every two weeks** goes wrong; what matters is
how fast you notice and go back (here, a median of 18 minutes).

## 1 · One change, two answers (5 min)
Open **🌉 0 · From security to deployment** and click **Show PR #4412**. v12 tells Asha "3 days" and fails the critical
case; v13 says "within 5 working days (POL-12 §3)" and passes.

## 2 · The path from merge to every customer (5 min)
Read **One change, merge to every customer**: package, automate, models, cloud, scale, release, operate. Each later
lab is one row.

## 3 · What changes from the Security track (5 min)
Read the comparison table. The question moves from "can someone break it?" to "can we change it safely, every day?".

> **Takeaway:** prompts, configs and models are changes like code: tested, released gradually, reversible.

## Questions to take back to your team
1. How many production changes do we ship a week, and what share need a fix?
2. Is a prompt change treated like a code change in our pipeline?
3. How long did our last rollback take, from alert to recovered?
