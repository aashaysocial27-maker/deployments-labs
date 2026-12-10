# Lab 2 · Automate · a 15-minute guide for managers

**Concepts covered:** 5 CI/CD pipelines · 6 GitHub Actions · 7 Dependency scanning · 8 Container image scanning · 9 Prompt versioning · 10 Eval gates in CI
**You need:** the playground link. No key needed.

## Why this matters to you
The pipeline takes **8.5 minutes** on its critical path. Of 60 dependency advisories, **1** blocks the release; triage
fell from 15 to 3 hours a month. The eval gate blocked v13's draft for **14 critical failures** even though its
statistics looked fine.

## 1 · The eval gate (5 min) · concepts 9, 10
Open **⚙️ 2 · Automate**. Set **Prompt version** to v12 and click **Run the pipeline**: the critical case fails. Set
b = 12, c = 6, critical = 14: BLOCK. Set critical to 0: RERUN. Set b = 2, c = 12: PASS. With a Claude key, pick a
Claude model to hear a live answer.

## 2 · Flaky tests (3 min) · concept 5
Set **Flaky rate** to 0.001 with 600 tests: a run fails 45 % of the time for no reason.

## 3 · Scans and admission (5 min) · concepts 7, 8, 6
Read the funnel (60 → 1), the priority table (PyYAML is P0) and admission: the laptop build and `:latest` are
refused.

> **Takeaway:** the pipeline gates every change, and the eval gate checks critical cases before statistics.

## Questions to take back to your team
1. What is our pipeline's critical path, and how often do runs fail for flaky reasons?
2. How many of our open advisories are reachable and exploited?
3. Does a prompt change pass the same gate as code, critical cases first?
