# Facilitator guide

How to run the Deployment labs with a group: what to set up, three agendas, what to say at each lab, where people
get stuck, and where the labs' numbers differ from the decks. This is the seventh track, after the
[LLM Concepts labs](https://github.com/aashaysocial27-maker/llm-concepts-labs), the
[RAG Concepts labs](https://github.com/aashaysocial27-maker/rag-concepts-labs), the
[AI System Design labs](https://github.com/aashaysocial27-maker/ai-system-design-labs), the
[AI Agents labs](https://github.com/aashaysocial27-maker/ai-agents-labs), the
[Evals labs](https://github.com/aashaysocial27-maker/Evals-labs) and the
[AI Security labs](https://github.com/aashaysocial27-maker/ai-security-labs). People who did those will recognise the
keys, the playground, the spending cap and Asha.

## Who it's for

| Group | Uses | Needs |
|---|---|---|
| **Engineers, platform, ML engineers** | the Colab notebooks (Labs 0-7, then the capstone) | a Google account; Python helps |
| **Managers, product owners, engineering leads** | the playground and the 10-15 minute guides in `docs/guides/` | a browser and the link you share |
| **Mixed rooms** | engineers drive the notebooks; managers follow the same step in the playground | both of the above |

Everything runs free with no key. Pipelines, scanners, registries, clusters, canaries and alerts are **small offline
simulators** with the decks' illustrative numbers, so every number is the same on every run and can be checked. No
lab needs Docker, a cloud account or a cluster. With a Claude key, pick a Claude model in Lab 2 (notebook or
playground) and Claude answers Asha with prompt v12 or v13; the eval gate's critical case grades the live answer.
Nothing else needs a key.

## The back-link rule

Each lab opens with a **"⬅ From earlier tracks"** box: one line per earlier concept the lab *uses*, linked to the LLM,
RAG, System Design, Agents, Evals or AI Security notebook that teaches it. Nothing is re-taught. Concepts new in this
track (Docker, Docker Compose, infrastructure as code, rolling deployments) have no box.

## The story

Sam's **PR #4412** changes the refund prompt from v12 ("3 days") to v13 ("within 5 working days, POL-12 §3"). Kiran
runs the platform, Meera the reranker, Neha the scans. On **3 December** reranker v8 (more accurate, 3.1× slower) is
promoted at 14:00 and rolled back by alias at 14:10; recovered at 14:14. Asha is one of a million customers a day.

## Before the day (about 1 hour, a week ahead)

1. **Open Lab 0** in Colab and run it. Note anything your network blocks (GitHub, the API hosts).
2. **Decide on keys:** none is needed. For a live answer in Lab 2, each participant brings a Claude key with a limit
   set, or you lend one per table.
3. **The spending cap** is $2 a Python session; change it with `providers.set_budget(...)`. Two answers cost well
   under 1¢.
4. **Start the playground** for the managers: run the "See it in the playground" cell of any lab in Colab and share
   the public link.
5. Share `docs/quizzes.md` (answers in `docs/quiz_answers.md`) and `docs/concepts.md`.
6. Ask people to bring one recent release or incident from their own team; it makes Labs 6 and 7 concrete.

## Agendas

### Half day (3½ hours): managers and mixed rooms, in the playground

| Time | What | Notes |
|---|---|---|
| 0:00 | **Lab 0**: one change, two answers | Ask how many changes a week the room ships, and how many go wrong |
| 0:20 | **Lab 1**: the 25 November timeout | Set prod's timeout to 5 s and watch the policy fail |
| 0:40 | **Lab 2**: the eval gate | v13-draft: p = 0.12, but 14 critical failures → BLOCK |
| 1:10 | **Lab 3**: v8 vs v8.1 | Real gain, wrong latency; the shadow check |
| 1:30 | Break | |
| 1:45 | **Lab 5**: the surge | 95 req/s wanted 34 pods; why the cap is 30 |
| 2:10 | **Lab 6**: canary sizing | 1 % takes 5 hours to decide; 10 % takes 32 minutes |
| 2:35 | **Lab 7**: 3 December | Shared Redis in readiness; MTTR 12 minutes, half of it deciding |
| 3:00 | **Capstone** and questions to take back | |

### Two days: engineers, in the notebooks

| Day | Morning | Afternoon |
|---|---|---|
| 1 | Labs 0-2 (package, automate) | Labs 3-4 (models, cloud) |
| 2 | Labs 5-6 (scale, release) | Lab 7, then the capstone; each table presents its design |

### One week, one lab a day (about 90 minutes each)

Labs 0+1, 2, 3, 4, 5, 6, 7, capstone. Ask people to trace one of their own changes through the seven steps as they
go.

## What to say at each lab

| Lab | Open with | The moment |
|---|---|---|
| 0 | "A one-sentence prompt change reaches a million people." | v12 fails the critical case; v13 passes |
| 1 | "Make it run the same everywhere." | prod timeout 5 s < staging 10 s, caught in CI |
| 2 | "The pipeline checks what nobody can check by hand." | 600 tests at 0.1 % → a run fails 45 % of the time |
| 3 | "A model version is more than its score." | 6 pooled sd: real; 3.1× slower: held |
| 4 | "Infrastructure is code, reviewed like code." | 99.84 %: the LLM API costs 43 of 69 minutes |
| 5 | "Scale to what the slowest dependency can take." | 34 wanted, 30 allowed: queue, don't scale |
| 6 | "Expose it a little at a time, and know when you know." | 7,750 requests per arm; 1 % is a smoke test |
| 7 | "Notice fast, go back faster." | Readiness on shared Redis: every pod out at once |
| Capstone | "Deployment is a budget line and a set of signed trades." | Three safety levers off: 75 min and $141.50 saved, three blind spots |

## Where people get stuck

- **"Where's the real Docker / Kubernetes?"** The labs model the numbers behind the decisions (pull time, packing,
  Little's law, sample sizes) so they run anywhere in seconds. Point engineers to their own cluster for the commands.
- **McNemar** looks like magic. Say: of the cases whose result changed, would this many regressions be surprising if
  the change did nothing? Critical cases are checked before any statistics.
- **Pooled sd** confuses people who compare means only. Show the 0.005 "gain" that is 0.9 sd.
- **Little's law** comes up three times (functions, pods, sample timing). Say it once and point back each time.
- **Burn rate** sounds abstract. Say: 1× spends exactly the month's budget in a month; 14.4× spends 2 % in an hour.

## Where the labs' numbers differ from the decks

The labs compute every number; most match the decks exactly. These don't, and why:

| Where | Deck | Labs | Why |
|---|---|---|---|
| Lab 2, prompt bundle hashes | `7c1e9a02…` | computed from the bundle (e.g. `ef5acf17…` for v13) | real sha256 of the labs' bundle |
| Lab 2, v13 McNemar p | 0.0065 | 0.999 (one-sided for regressions) | the deck tests for improvement; the gate tests for harm. Both say PASS |
| Lab 5, load growth during the scaling lag | +34 % | +28 % | a linear model over 85 s; the deck adds a safety margin |
| Lab 5, PDB 80 % of 8 pods | "2 of 8 may move" | 1 | Kubernetes rounds minAvailable up (7 must stay) |
| Lab 6, canary sample sizes | 7,750 and 2,320 | 7,748 and 2,316 in the exercise; 7,750 and 2,320 in the engine | the engine rounds up to tens, as the deck does |
| Lab 6, Asha's flag bucket | 1,712 | 1,004 | computed by sha256 of the flag and user |
| Capstone, review time | ≈ 2 h (review wait 126 min) | 125 min | so the stages add up to the deck's 4.6 h |
| Capstone, one release | ≈ $150 | $145.90 | the stages add up exactly |
