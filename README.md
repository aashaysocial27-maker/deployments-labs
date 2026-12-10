# Deployment Labs

Hands-on labs for the **27 Deployment concepts** in the Deployment decks: seven Colab notebooks, one per step from
packaging a change to operating it in production, a capstone that puts them together, and the **Deployment
Playground**, an app where you break a config policy, run an eval gate, shadow a slow model, scale to a surge, size a
canary and roll back, and watch what each step costs and catches.

It's the seventh track:

1. [LLM Concepts labs](https://github.com/aashaysocial27-maker/llm-concepts-labs): what a model does with the text
   it's given.
2. [RAG Concepts labs](https://github.com/aashaysocial27-maker/rag-concepts-labs): how to give it the **right** text.
3. [AI System Design labs](https://github.com/aashaysocial27-maker/ai-system-design-labs): how to serve that to **a
   million chat turns a day**.
4. [AI Agents labs](https://github.com/aashaysocial27-maker/ai-agents-labs): how the assistant stops answering and
   starts **doing**.
5. [Evals labs](https://github.com/aashaysocial27-maker/Evals-labs): how to **prove** it all works.
6. [AI Security labs](https://github.com/aashaysocial27-maker/ai-security-labs): how to keep it working when someone
   is **trying to break it**.
7. **Deployment** (this one): how to **change it safely**, about 12 times a week.

| Lab | Step | Concepts | Notebook | Manager guide |
|---|---|---|---|---|
| 0 | From security to deployment | the bridge: one change, two answers, DORA, what changes, the journey | [open in Colab](https://colab.research.google.com/github/aashaysocial27-maker/deployments-labs/blob/main/notebooks/00_from_security_to_deployment.ipynb) | [15 minutes](docs/guides/lab00_for_managers.md) |
| 1 | Package | 1 Docker · 2 Docker Compose · 3 Environment configs · 4 Ollama for local models | [open in Colab](https://colab.research.google.com/github/aashaysocial27-maker/deployments-labs/blob/main/notebooks/01_package.ipynb) | [guide](docs/guides/lab01_for_managers.md) |
| 2 | Automate | 5 CI/CD pipelines · 6 GitHub Actions · 7 Dependency scanning · 8 Container image scanning · 9 Prompt versioning · 10 Eval gates in CI | [open in Colab](https://colab.research.google.com/github/aashaysocial27-maker/deployments-labs/blob/main/notebooks/02_automate.ipynb) | [guide](docs/guides/lab02_for_managers.md) |
| 3 | Models | 11 Pipeline orchestration with Airflow · 12 Experiment tracking with MLflow · 13 Model versioning · 14 Model registry | [open in Colab](https://colab.research.google.com/github/aashaysocial27-maker/deployments-labs/blob/main/notebooks/03_models.ipynb) | [guide](docs/guides/lab03_for_managers.md) |
| 4 | Cloud | 15 Infrastructure as Code · 16 Cloud deployment · 17 Serverless functions | [open in Colab](https://colab.research.google.com/github/aashaysocial27-maker/deployments-labs/blob/main/notebooks/04_cloud.ipynb) | [guide](docs/guides/lab04_for_managers.md) |
| 5 | Scale | 18 Kubernetes basics · 19 Autoscaling · 20 GPU instances | [open in Colab](https://colab.research.google.com/github/aashaysocial27-maker/deployments-labs/blob/main/notebooks/05_scale.ipynb) | [guide](docs/guides/lab05_for_managers.md) |
| 6 | Release | 21 Rolling deployments · 22 Blue/green deployments · 23 Canary releases · 24 Feature flags | [open in Colab](https://colab.research.google.com/github/aashaysocial27-maker/deployments-labs/blob/main/notebooks/06_release.ipynb) | [guide](docs/guides/lab06_for_managers.md) |
| 7 | Operate | 25 Health checks · 26 Alerts and dashboards · 27 Rollbacks | [open in Colab](https://colab.research.google.com/github/aashaysocial27-maker/deployments-labs/blob/main/notebooks/07_operate.ipynb) | [guide](docs/guides/lab07_for_managers.md) |
| 8 | **Capstone** | the deployment platform: release budget, monthly plan, decision register, incident playbook | [open in Colab](https://colab.research.google.com/github/aashaysocial27-maker/deployments-labs/blob/main/notebooks/08_capstone.ipynb) | [reading guide](docs/guides/capstone_for_managers.md) |

Running it for a group? See the [facilitator guide](docs/facilitator_guide.md), the [quick checks](docs/quizzes.md)
([answers](docs/quiz_answers.md)) and the [concept list](docs/concepts.md).

Each notebook has ✏️ exercises with automatic checks (a reference answer steps in if yours isn't right yet, so
**Run all** always works); solved versions are in `notebooks/solutions/`. Every lab runs free with no key.

## The story

Error analysis found the HelpDesk assistant telling customers that refunds take "3 days". Policy POL-12 §3 says
**within 5 working days**. On 1 December Sam opens **PR #4412**: refund prompt v13. It has to reach a million replies
a day without breaking anything: Kiran runs the platform, Meera the reranker model, Neha the scans. When Asha next asks
about her double ₹2,340 PowerCo debit, she should hear v13.

On **3 December** something does break: reranker v8, more accurate but 3.1× slower, is promoted at 14:00; replies
slow; a burn-rate page fires at 14:04; Kiran moves the model alias back at 14:10; it's recovered by 14:14.

Each lab follows PR #4412 (and that incident) through one step: the image and its settings, the pipeline and its
gates, the model registry, the cloud underneath, scaling, the gradual release and the rollback.

## How the tracks link: back-links, not repeats

Students go LLM → RAG → System Design → Agents → Evals → Security → Deployment, so each lab names the earlier concepts
it **uses**, and only those:

- A **"⬅ From earlier tracks"** box opens every lab: one line per earlier concept, linked to the notebook that teaches
  it. For example, in Lab 2: *Deploy 10 uses Evals 19 · Regression evals in CI* (the paired regression test from Evals
  is the gate's verdict). Nothing is taught twice: click to revisit, or skip if you remember.
- Concepts that are new in this track (Docker, Docker Compose, infrastructure as code, rolling deployments) have no
  back-links.
- The playground shows the same box on every tab.
- [docs/concepts.md](docs/concepts.md) has the whole map: every Deployment concept and the earlier concepts it builds
  on.
- The capstone saves its design to `deploy_design.json`.

## What runs

| Choice | Cost | Notes |
|---|---|---|
| Offline simulators | free | Pipelines, scans, registries, clusters, canaries and alerts are small Python models with the decks' illustrative numbers, so every run gives the same numbers. Asha's answers are recorded (a "cassette", as in Lab 1). |
| Claude Haiku 5.5, Sonnet 5.5, Opus 5.5 | per token | Key: `ANTHROPIC_API_KEY`. Optional: pick a Claude model to answer Asha with prompt v12 or v13 (Lab 2, notebook or playground) and the eval gate's critical case grades the live answer. Well under 1¢. |
| OpenAI, Google Gemini, xAI Grok | per token | Keys: `OPENAI_API_KEY`, `GEMINI_API_KEY`, `XAI_API_KEY`, shared with the earlier tracks; not needed here. |

**Keys:** save them in Colab's 🔑 Secrets under the names above, or don't: when you pick a model without a key, the
notebook asks for it (hidden input) and the playground opens its 🔑 panel. Keys typed in the playground stay in your
browser tab, in memory only. **Cost:** real API calls stop once a Python session has spent $2
(`providers.set_budget(5)` to change it).

## The playground

```python
from deplab.playground import launch
launch()        # in Colab: a public link you can share while the notebook runs
```

- **🌉 0**: PR #4412's two answers; the anatomy of one change; the journey.
- **📦 1 · Package**: image size and pull time; break the config policy; an 8B model on a laptop.
- **⚙️ 2 · Automate**: v12 or v13 (offline or Claude); the eval gate; flaky tests; the scan funnel; admission.
- **🧪 3 · Models**: is the gain real; shadow v8 or v8.1; the registry on 3 December.
- **☁️ 4 · Cloud**: end-to-end availability with a fallback; plans through policy; idempotent retries.
- **📈 5 · Scale**: pods for any load, the LLM-quota cap, GPU memory and batching.
- **🚦 6 · Release**: rolling waves, canary sample sizes, v13's canary, feature-flag buckets.
- **🩺 7 · Operate**: probes and a Redis blip, burn rates, the rollback tool, 3 December minute by minute.
- **🏁 Capstone**: pick your levers; release budget, monthly plan, what you lose and the playbook.

## Layout

```
deplab/            one module per step: package, automate, models, cloud, scale, release, operate; world (PR #4412
                   and the 3 December incident), bridge (Lab 0), capstone, concepts (with the back-links), checks for
                   the exercises, quiz, and the playground
llmlab/, raglab/,  shared with the earlier tracks: keys, models, providers, the earlier concept lists
sdlab/, agentlab/,
evallab/, seclab/
notebooks/         learner notebooks (with ✏️ TODOs) and solutions/
tools/             build_notebooks.py (notebooks are built from tools/nblabs/), run_notebooks.py
docs/              guides for managers, facilitator guide, quick checks, the concept list
tests/
```

On a laptop: `pip install -r requirements-dev.txt`, then `pytest -q` and `python tools/run_notebooks.py`.

ExampleBank, PowerCo, the people and every number here are fictional or illustrative. The tools named (Docker,
GitHub Actions, Terraform, Kubernetes, KEDA, MLflow, Airflow, Ollama, vLLM, Argo Rollouts, OpenFeature) are real.
Model prices are from Anthropic's documentation in December 2026 and change: check https://claude.com/pricing.
