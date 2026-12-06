# Lab 1 · Package · a 10-minute guide for managers

**Concepts covered:** 1 Docker · 2 Docker Compose · 6 Environment configs · 20 Ollama for local models
**You need:** the playground link. No key needed.

## Why this matters to you
Config caused **5 of 14** incidents in 2026, as many as code. A slim image starts new pods **17 s sooner** at a surge.
Running a model on a laptop is free, but it passed **43/50** smoke cases against **48/50** for production.

## 1 · Image size (3 min) · concept 1
Open **📦 1 · Package**, move **Image size** from 180 to 1,200 MB and click **Check**: pull time goes from 3 s to 20 s.

## 2 · The 25 November timeout (4 min) · concept 6
Set **Prod model timeout** to 5 and click **Check**: `prod timeout >= staging` fails, in CI, before it ships. Try
debug logging in prod too.

## 3 · A model on a laptop (3 min) · concept 20
Read **An 8B model on a laptop** and **Self-hosting maths**: it fits in 5 GB; it's for fast iteration, not for
release evals.

> **Takeaway:** one image, deployed by digest; settings that differ only where a rule says they may.

## Questions to take back to your team
1. How long does a new node take to start one of our pods?
2. Which config differences between staging and prod are deliberate, and are they checked?
3. Do our release evals run on the model customers actually get?
