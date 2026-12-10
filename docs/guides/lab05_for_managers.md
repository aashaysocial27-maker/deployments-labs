# Lab 5 · Scale · a 10-minute guide for managers

**Concepts covered:** 18 Kubernetes basics · 19 Autoscaling · 20 GPU instances
**You need:** the playground link. No key needed.

## Why this matters to you
On 3 December a surge of **95 requests a second** wanted 34 pods; the cap held it at **30** because the LLM provider
allows 180 calls at once. More pods would only have collected errors. Right-sizing saved about **22 %** of nodes;
batching cut the reranker from 20 GPUs to **3**.

## 1 · The surge (4 min) · concept 19
Open **📈 5 · Scale** and click **Scale** at 95 req/s. Lower the cap; raise the latency.

## 2 · Right-sizing (3 min) · concept 18
Read **Right-sizing**: 7 pods per node at 0.5 vCPU, 9 at 0.4.

## 3 · GPUs (3 min) · concept 20
Read **Reranker batching** and **Self-host or API?**.

> **Takeaway:** scale on the signal that matters, to the limit your slowest dependency allows.

## Questions to take back to your team
1. Are our pods' requests set from measured use?
2. What limits our autoscaling at the top?
3. If we self-host a model, how busy are its GPUs?
