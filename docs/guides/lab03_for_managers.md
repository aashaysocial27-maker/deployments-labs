# Lab 3 · Models · a 10-minute guide for managers

**Concepts covered:** 11 Airflow · 12 MLflow · 13 Model versioning · 14 Model registry
**You need:** the playground link. No key needed.

## Why this matters to you
On 3 December reranker v8 was **really more accurate** (6 pooled standard deviations) and **3.1× slower**. Replies
slowed from 1.9 s towards 6.4 s until the alias was rolled back 10 minutes later.

## 1 · Is the gain real? (3 min) · concept 12
Open **🧪 3 · Models** and click **Compare and promote**: 0.030 is 6 sd. Change the new mean to 0.785: noise.

## 2 · The shadow check (4 min) · concept 13
Switch **Candidate** between v8 (3.1×, held) and v8.1 (1.2×, promoted). Read **What each version costs**.

## 3 · The registry (3 min) · concepts 14, 11
Read **Registry: 3 December**: a promotion without evidence is refused; the rollback moves the alias to `previous`.

> **Takeaway:** a model version has a score, a latency and a cost; promotion needs evidence for all three.

## Questions to take back to your team
1. When a model's score improves, how much of that is noise?
2. Does a new model version have a latency and cost limit?
3. Which model version is serving now, and how fast can we go back?
