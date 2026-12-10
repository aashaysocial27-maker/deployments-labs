# The 27 Deployment concepts and the earlier concepts they build on

Generated from `deplab/concepts.py`.

## By step

| # | Concept | Lab | Chain | In one line |
|---|---|---|---|---|
| 1 | Docker | 1 · Package | Container | Pack the app, its libraries and its settings into one image that runs the same everywhere |
| 2 | Docker Compose | 1 · Package | Container | Start several containers together (app, database, cache, local model) with one file and one command |
| 3 | Environment configs | 1 · Package | Container | The same image behaves differently in dev, staging and production because only the settings change |
| 4 | Ollama for local models | 1 · Package | Container | Run open models on your own laptop or server, with no data leaving the machine |
| 5 | CI/CD pipelines | 2 · Automate | Pipeline | Every change is built, tested and delivered by the same automatic steps |
| 6 | GitHub Actions | 2 · Automate | Pipeline | GitHub's built-in automation: YAML workflows that run on every push or pull request |
| 7 | Dependency scanning | 2 · Automate | Supply chain | Check the libraries your code imports against lists of known vulnerabilities |
| 8 | Container image scanning | 2 · Automate | Supply chain | Scan the finished container for vulnerable system packages and leaked secrets |
| 9 | Prompt versioning | 2 · Automate | Pipeline | Treat prompts like code: numbered, reviewed, tested and traceable |
| 10 | Eval gates in CI | 2 · Automate | Pipeline | Run an evaluation suite in the pipeline and block releases that make answers worse |
| 11 | Pipeline orchestration with Airflow | 3 · Models | Model | Run multi-step data and training jobs on a schedule, in the right order, with retries |
| 12 | Experiment tracking with MLflow | 3 · Models | Model | Record every training run: its settings, data, scores and the files it produced |
| 13 | Model versioning | 3 · Models | Model | Give every trained model a fixed number, so 'the model' always means one exact file |
| 14 | Model registry | 3 · Models | Model | A catalogue of model versions and which one is approved for staging or production |
| 15 | Infrastructure as Code | 4 · Cloud | Infra | Describe servers, networks and databases in code files that build the cloud for you |
| 16 | Cloud deployment | 4 · Cloud | Infra | Run the containers on a cloud provider's managed services (AWS, GCP, Azure) instead of your own hardware |
| 17 | Serverless functions | 4 · Cloud | Infra | Small functions that run only when triggered; no servers to manage, pay per call |
| 18 | Kubernetes basics | 5 · Scale | Scale | A system that keeps the right number of containers running, healthy and reachable |
| 19 | Autoscaling | 5 · Scale | Scale | Add copies when traffic rises and remove them when it falls, automatically |
| 20 | GPU instances | 5 · Scale | Scale | Machines with graphics processors to run models: powerful, expensive and slow to start |
| 21 | Rolling deployments | 6 · Release | Release | Replace old copies with new ones a few at a time, so the service never stops |
| 22 | Blue/green deployments | 6 · Release | Release | Run the new version beside the old one, then switch all traffic at once, and back if needed |
| 23 | Canary releases | 6 · Release | Release | Send a small share of real traffic to the new version first, and watch before going further |
| 24 | Feature flags | 6 · Release | Release | Switch features on or off at run time, for chosen users, without deploying again |
| 25 | Health checks | 7 · Operate | Recovery | Small endpoints that tell the platform whether a copy is alive and ready for traffic |
| 26 | Alerts and dashboards | 7 · Operate | Recovery | Graphs that show how the service is doing, and alerts that wake someone when it isn't |
| 27 | Rollbacks | 7 · Operate | Recovery | Go back to the last good version quickly when a release causes trouble |

## Chains

- **Container** (1 → 2 → 3 → 4): Package the app once, so it runs the same on a laptop, in CI and in the cloud
- **Pipeline** (5 → 6 → 9 → 10): Every change goes through the same automatic steps before it reaches customers
- **Supply chain** (7 → 8): Ship nothing you haven't checked: the libraries you import and the image you build
- **Model** (11 → 12 → 13 → 14): Train, record, number and store models so you always know what is running
- **Infra** (15 → 16 → 17): Describe the cloud in code, then run each job on the kind of compute that suits it
- **Scale** (18 → 19 → 20): Run many copies, add more when busy, and give model servers the hardware they need
- **Release** (21 → 22 → 23 → 24): Swap old for new without downtime, and limit who sees the new version
- **Recovery** (25 → 26 → 27): Notice trouble quickly and get back to a good version fast

## Bridge from the LLM, RAG, System Design, AI Agents, Evals and AI Security tracks

| Deployment concept | Builds on | How |
|---|---|---|
| 1 · Docker | new in this track | |
| 2 · Docker Compose | new in this track | |
| 3 · Environment configs | [Security 19 · Secrets management](https://colab.research.google.com/github/aashaysocial27-maker/ai-security-labs/blob/main/notebooks/06_secrets_and_trust.ipynb) (Security Lab 6) | secrets appear in config only as vault references, never as values |
| 3 · Environment configs | [SD 20 · Timeouts](https://colab.research.google.com/github/aashaysocial27-maker/ai-system-design-labs/blob/main/notebooks/06_survive_failure.ipynb) (SD Lab 6) | timeouts are settings, so 'prod timeout ≥ staging' becomes a policy rule |
| 4 · Ollama for local models | [LLM 5 · Open vs closed models](https://colab.research.google.com/github/aashaysocial27-maker/llm-concepts-labs/blob/main/notebooks/01_choose_the_model.ipynb) (LLM Lab 1) | open-weight models are the ones you can run on your own machine |
| 4 · Ollama for local models | [LLM 23 · Quantization](https://colab.research.google.com/github/aashaysocial27-maker/llm-concepts-labs/blob/main/notebooks/07_improve_and_customise.ipynb) (LLM Lab 7) | a 4-bit quantized 8B model fits a laptop GPU |
| 4 · Ollama for local models | [LLM 16 · KV cache](https://colab.research.google.com/github/aashaysocial27-maker/llm-concepts-labs/blob/main/notebooks/04_model_reads_it.ipynb) (LLM Lab 4) | the KV cache sets how much memory each conversation needs |
| 5 · CI/CD pipelines | [Evals 19 · Regression evals in CI](https://colab.research.google.com/github/aashaysocial27-maker/Evals-labs/blob/main/notebooks/05_run_reliably.ipynb) (Evals Lab 5) | regression evals are one stage of the pipeline, run on every change |
| 6 · GitHub Actions | [Security 19 · Secrets management](https://colab.research.google.com/github/aashaysocial27-maker/ai-security-labs/blob/main/notebooks/06_secrets_and_trust.ipynb) (Security Lab 6) | the deploy job gets short-lived cloud credentials by OIDC instead of stored keys |
| 7 · Dependency scanning | [Security 1 · OWASP Top 10 for LLMs](https://colab.research.google.com/github/aashaysocial27-maker/ai-security-labs/blob/main/notebooks/01_threats.ipynb) (Security Lab 1) | supply chain is on the OWASP list; this is its control for libraries |
| 8 · Container image scanning | [Security 19 · Secrets management](https://colab.research.google.com/github/aashaysocial27-maker/ai-security-labs/blob/main/notebooks/06_secrets_and_trust.ipynb) (Security Lab 6) | an image scan also looks for keys baked into layers |
| 9 · Prompt versioning | [LLM 6 · System prompts](https://colab.research.google.com/github/aashaysocial27-maker/llm-concepts-labs/blob/main/notebooks/02_build_the_prompt.ipynb) (LLM Lab 2) | the system prompt is the artefact being versioned |
| 9 · Prompt versioning | [Evals 20 · Prompt drift checks](https://colab.research.google.com/github/aashaysocial27-maker/Evals-labs/blob/main/notebooks/05_run_reliably.ipynb) (Evals Lab 5) | a prompt edited outside the pipeline is prompt drift |
| 10 · Eval gates in CI | [Evals 3 · Golden datasets](https://colab.research.google.com/github/aashaysocial27-maker/Evals-labs/blob/main/notebooks/01_test_set.ipynb) (Evals Lab 1) | the gate runs the golden set on every prompt or model change |
| 10 · Eval gates in CI | [Evals 6 · LLM as a judge](https://colab.research.google.com/github/aashaysocial27-maker/Evals-labs/blob/main/notebooks/02_score.ipynb) (Evals Lab 2) | an LLM judge grades the answers |
| 10 · Eval gates in CI | [Evals 19 · Regression evals in CI](https://colab.research.google.com/github/aashaysocial27-maker/Evals-labs/blob/main/notebooks/05_run_reliably.ipynb) (Evals Lab 5) | the paired regression test from Evals is the gate's verdict |
| 11 · Pipeline orchestration with Airflow | [SD 24 · Async job pipelines](https://colab.research.google.com/github/aashaysocial27-maker/ai-system-design-labs/blob/main/notebooks/07_scale_and_spend.ipynb) (SD Lab 7) | a DAG is an async job pipeline with a schedule and retries |
| 11 · Pipeline orchestration with Airflow | [RAG 1 · Data collection & ingestion](https://colab.research.google.com/github/aashaysocial27-maker/rag-concepts-labs/blob/main/notebooks/01_collect_and_parse.ipynb) (RAG Lab 1) | the nightly embeddings refresh is the ingestion pipeline on a timer |
| 12 · Experiment tracking with MLflow | [Evals 17 · Repeat runs for flaky results](https://colab.research.google.com/github/aashaysocial27-maker/Evals-labs/blob/main/notebooks/05_run_reliably.ipynb) (Evals Lab 5) | repeat runs with seeds separate a real gain from noise |
| 12 · Experiment tracking with MLflow | [RAG 21 · MRR & nDCG](https://colab.research.google.com/github/aashaysocial27-maker/rag-concepts-labs/blob/main/notebooks/07_measure.ipynb) (RAG Lab 7) | nDCG@5 is the reranker's score |
| 13 · Model versioning | [RAG 16 · Reranking](https://colab.research.google.com/github/aashaysocial27-maker/rag-concepts-labs/blob/main/notebooks/05_retrieve_and_rank.ipynb) (RAG Lab 5) | the reranker is the model being versioned |
| 13 · Model versioning | [Evals 26 · P95 latency](https://colab.research.google.com/github/aashaysocial27-maker/Evals-labs/blob/main/notebooks/07_cost_and_speed.ipynb) (Evals Lab 7) | p95 latency is checked like accuracy before promotion |
| 14 · Model registry | [Evals 28 · A/B testing models](https://colab.research.google.com/github/aashaysocial27-maker/Evals-labs/blob/main/notebooks/08_experiment.ipynb) (Evals Lab 8) | a challenger model earns production through a controlled comparison |
| 15 · Infrastructure as Code | new in this track | |
| 16 · Cloud deployment | [SD 22 · Model fallbacks](https://colab.research.google.com/github/aashaysocial27-maker/ai-system-design-labs/blob/main/notebooks/06_survive_failure.ipynb) (SD Lab 6) | the LLM API sets the availability ceiling, so a fallback is designed in |
| 16 · Cloud deployment | [SD 2 · Load balancing](https://colab.research.google.com/github/aashaysocial27-maker/ai-system-design-labs/blob/main/notebooks/01_arrive.ipynb) (SD Lab 1) | a load balancer spreads requests across zones |
| 17 · Serverless functions | [SD 24 · Async job pipelines](https://colab.research.google.com/github/aashaysocial27-maker/ai-system-design-labs/blob/main/notebooks/07_scale_and_spend.ipynb) (SD Lab 7) | a queue in front, functions behind: an async job pipeline |
| 17 · Serverless functions | [SD 19 · Provider rate limits](https://colab.research.google.com/github/aashaysocial27-maker/ai-system-design-labs/blob/main/notebooks/06_survive_failure.ipynb) (SD Lab 6) | the LLM's rate limit caps how many functions may run at once |
| 18 · Kubernetes basics | [SD 2 · Load balancing](https://colab.research.google.com/github/aashaysocial27-maker/ai-system-design-labs/blob/main/notebooks/01_arrive.ipynb) (SD Lab 1) | a Service load-balances across the pods that are ready |
| 19 · Autoscaling | [SD 12 · Throughput vs latency](https://colab.research.google.com/github/aashaysocial27-maker/ai-system-design-labs/blob/main/notebooks/04_serve_the_model.ipynb) (SD Lab 4) | Little's law: requests in flight = arrival rate × latency |
| 19 · Autoscaling | [SD 23 · Load shedding](https://colab.research.google.com/github/aashaysocial27-maker/ai-system-design-labs/blob/main/notebooks/06_survive_failure.ipynb) (SD Lab 6) | at the maximum, shed or queue instead of overwhelming dependencies |
| 20 · GPU instances | [SD 13 · Inference serving with vLLM](https://colab.research.google.com/github/aashaysocial27-maker/ai-system-design-labs/blob/main/notebooks/04_serve_the_model.ipynb) (SD Lab 4) | vLLM serves the model on the GPU |
| 20 · GPU instances | [SD 14 · Continuous batching](https://colab.research.google.com/github/aashaysocial27-maker/ai-system-design-labs/blob/main/notebooks/04_serve_the_model.ipynb) (SD Lab 4) | continuous batching sets how many tokens a second one GPU delivers |
| 20 · GPU instances | [SD 26 · GPU vs API cost](https://colab.research.google.com/github/aashaysocial27-maker/ai-system-design-labs/blob/main/notebooks/07_scale_and_spend.ipynb) (SD Lab 7) | GPU vs API cost decides whether to self-host |
| 20 · GPU instances | [LLM 16 · KV cache](https://colab.research.google.com/github/aashaysocial27-maker/llm-concepts-labs/blob/main/notebooks/04_model_reads_it.ipynb) (LLM Lab 4) | KV cache memory sets how many conversations fit |
| 21 · Rolling deployments | new in this track | |
| 22 · Blue/green deployments | [RAG 8 · HNSW indexes](https://colab.research.google.com/github/aashaysocial27-maker/rag-concepts-labs/blob/main/notebooks/03_embed_and_index.ipynb) (RAG Lab 3) | the HNSW index is rebuilt in green while blue serves |
| 22 · Blue/green deployments | [RAG 20 · Recall@k](https://colab.research.google.com/github/aashaysocial27-maker/rag-concepts-labs/blob/main/notebooks/07_measure.ipynb) (RAG Lab 7) | recall@k on replayed queries decides the switch |
| 23 · Canary releases | [Evals 28 · A/B testing models](https://colab.research.google.com/github/aashaysocial27-maker/Evals-labs/blob/main/notebooks/08_experiment.ipynb) (Evals Lab 8) | a canary is an A/B test with a sample size and an abort rule |
| 23 · Canary releases | [Evals 6 · LLM as a judge](https://colab.research.google.com/github/aashaysocial27-maker/Evals-labs/blob/main/notebooks/02_score.ipynb) (Evals Lab 2) | online eval: the judge grades sampled canary replies |
| 24 · Feature flags | [Evals 27 · A/B testing prompts](https://colab.research.google.com/github/aashaysocial27-maker/Evals-labs/blob/main/notebooks/08_experiment.ipynb) (Evals Lab 8) | experiment flags assign users to prompt variants by stable hashing |
| 25 · Health checks | [SD 21 · Circuit breakers](https://colab.research.google.com/github/aashaysocial27-maker/ai-system-design-labs/blob/main/notebooks/06_survive_failure.ipynb) (SD Lab 6) | circuit breakers guard dependencies, so the probe stays local |
| 25 · Health checks | [SD 23 · Load shedding](https://colab.research.google.com/github/aashaysocial27-maker/ai-system-design-labs/blob/main/notebooks/06_survive_failure.ipynb) (SD Lab 6) | load shedding with 429 when too many requests are in flight |
| 26 · Alerts and dashboards | [Evals 26 · P95 latency](https://colab.research.google.com/github/aashaysocial27-maker/Evals-labs/blob/main/notebooks/07_cost_and_speed.ipynb) (Evals Lab 7) | p95 latency is the indicator behind the burn-rate page |
| 26 · Alerts and dashboards | [Evals 21 · Tracing](https://colab.research.google.com/github/aashaysocial27-maker/Evals-labs/blob/main/notebooks/06_trace.ipynb) (Evals Lab 6) | traces explain what the dashboard shows |
| 27 · Rollbacks | [Security 22 · Audit logging](https://colab.research.google.com/github/aashaysocial27-maker/ai-security-labs/blob/main/notebooks/07_operate.ipynb) (Security Lab 7) | the audit log records every change, so the rollback tool knows what to undo |
