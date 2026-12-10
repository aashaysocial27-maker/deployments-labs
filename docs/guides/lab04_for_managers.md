# Lab 4 · Cloud · a 10-minute guide for managers

**Concepts covered:** 15 Infrastructure as Code · 16 Cloud deployment · 17 Serverless functions
**You need:** the playground link. No key needed.

## Why this matters to you
End to end the assistant is up **99.84 %**: about 69 minutes down a month, **43** of them from the LLM API. A
human-handover fallback lifts it to 99.90 %. Doubling the GPU pool costs $1,460 a month, shown on the plan before
anyone approves it.

## 1 · Availability (4 min) · concept 16
Open **☁️ 4 · Cloud** and click **Check**, then tick **Human-handover fallback** and check again.

## 2 · Plans through policy (3 min) · concept 15
Read **Three plans through the policy**: destroying the database is denied; the GPU change needs a cost owner.

## 3 · Retried events (3 min) · concept 17
Read **A retried event, three times**: ₹7,020 refunded without idempotency, ₹2,340 with it.

> **Takeaway:** infrastructure is reviewed code; your weakest dependency sets your availability.

## Questions to take back to your team
1. Could we rebuild production from code alone?
2. Which single dependency costs us the most downtime a month?
3. Which of our handlers would act twice on a duplicate event?
