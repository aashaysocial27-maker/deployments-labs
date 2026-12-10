# Lab 6 · Release · a 10-minute guide for managers

**Concepts covered:** 21 Rolling deployments · 22 Blue/green deployments · 23 Canary releases · 24 Feature flags
**You need:** the playground link. No key needed.

## Why this matters to you
Telling a 1 % error rate from 1.5 % takes about **7,750 requests per arm**: 5 hours at a 1 % canary, 32 minutes at
10 %. That's why the first step is a smoke test and the decision is made at 10 %. Prompt v13 went 1 % → 10 % → 50 % →
100 %.

## 1 · Rolling waves (2 min) · concept 21
Open **🚦 6 · Release**, change **maxSurge** and click **Release**: 12 pods in 10, 3.3 or 1.7 minutes.

## 2 · Canary sizing (5 min) · concept 23
Change the two error rates; read **Time to decide at each step** and **Prompt v13's canary**.

## 3 · Flags (3 min) · concepts 24, 22
Try other user names and percentages: the same user always gets the same answer. Read the blue/green swap.

> **Takeaway:** expose a change a little at a time, and wait for enough traffic to know.

## Questions to take back to your team
1. Can two versions of our service run side by side safely?
2. Do our canaries decide by timer or by enough traffic?
3. How many feature flags are live, and which can go?
