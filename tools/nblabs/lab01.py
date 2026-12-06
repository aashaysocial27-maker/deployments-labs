"""Lab 1 · Package: Docker (1), Docker Compose (2), environment configs (6), Ollama for local models (20)."""
from nbcommon import SETUP, code, colab_badge, concept_header, concept_tag, md, playground, quick_check

NAME = "01_package"

CELLS = [
    md(f"""
# Lab 1 · Package

{colab_badge(NAME)}

**Time:** about 60 minutes · **Level:** beginner · **Runs:** free, no key needed

Before PR #4412 can go anywhere it has to become something that runs the same on Sam's laptop, in CI and in
production: an **image**, started the same way everywhere, with settings that differ only where they should.
"""),
    concept_header(1),
    md("## Setup"),
    code(SETUP),
    code('''from deplab import checks, package'''),
    md(f"""
## Part A · An image that starts fast {concept_tag(1)}

The old image was 1.2 GB: build tools, test data and caches shipped to production. A **multi-stage build** compiles
in one stage and copies only what runs into a slim final stage: 180 MB, in four layers.
"""),
    code('''display(pd.DataFrame(package.LAYERS, columns=["layer", "MB"]))
display(pd.DataFrame(package.image_table()))'''),
    md("""
A node with nothing cached pulls the slim image in **3 s** instead of **20 s**: new pods serve 17 s sooner at a
surge. Layers are shared, so the registry stores each one once:
"""),
    code('''print("a 3-node surge pulls", package.surge_pull(), "MB (old image:", package.surge_pull(image_mb=1200), "MB);",
      "with the base layers cached:", package.surge_pull(base_cached=True), "MB")
print(package.registry_storage())
display(pd.DataFrame(package.BUILD_TIMES, columns=["build", "seconds"]))'''),
    md("""
300 tags take **0.8 GB** with shared layers instead of 54 GB. Build caches bring a cold 240 s build down to 48 s for a
code-only change. Images are deployed **by digest** (`sha256:…`), never by a tag like `:latest`, so what was tested is
exactly what runs.

## Part B · One stack per CI job {concept_tag(2)}

Integration tests need the API, Postgres, Redis and a stand-in for the LLM. **Docker Compose** starts them together,
waits until each is healthy (`up --wait`) and tears them down after.
"""),
    code('''print(package.compose_job())
display(pd.DataFrame(package.TEST_TIERS, columns=["tests", "the LLM is", "cost", "time", "catches"]))'''),
    md("""
Each job gets its own stack (1.2 GB of RAM; 7.2 GB for 6 at peak). Shared test environments failed 1 run in 5;
isolated ones, 0 in 200. The LLM is a **cassette**: recorded answers keyed by the prompt's hash, so a changed prompt
forces a reviewed re-recording instead of silently replaying an old answer.
"""),
    code('''store = {"hash-v12": "…refund in 3 days."}
print(package.cassette("hash-v12", store))
print(package.cassette("hash-v13", store))'''),
    md(f"""
## Part C · Settings that differ only where they should {concept_tag(6)}

Dev, staging and prod use the same keys; values differ. A **schema** checks each environment's ranges; a **policy**
compares them. On 25 November someone set prod's model timeout to 5 s while staging stayed at 10 s.
"""),
    code('''display(pd.DataFrame({"dev": package.DEV, "staging": package.STAGING, "prod": package.PROD, "prod, 25 Nov": package.PROD_25_NOV}))'''),
    md("""
**✏️ Exercise 1 · Cross-environment policy.** Write `policy_failures(prod, staging)` returning a list of the rules
that fail, in this order and with exactly these names:

1. `"prod timeout >= staging"`: prod's `model_timeout_s` must be at least staging's
2. `"prod replicas >= 3"`: prod's `replicas_min` must be at least 3
3. `"no debug logs in prod"`: prod's `log_level` must not be `"debug"`
"""),
    code('''def policy_failures(prod, staging):
    out = []
    if prod["model_timeout_s"] < staging["model_timeout_s"]:
        out.append("prod timeout >= staging")
    if prod["replicas_min"] < 3:
        out.append("prod replicas >= 3")
    if prod["log_level"] == "debug":
        out.append("no debug logs in prod")
    return out

policy_failures = checks.check_policy_failures(policy_failures)
print("prod today:", policy_failures(package.PROD, package.STAGING))
print("prod on 25 Nov:", policy_failures(package.PROD_25_NOV, package.STAGING))''',
         '''def policy_failures(prod, staging):
    raise NotImplementedError   # ✏️ check the three rules in order; append each failing rule's name

policy_failures = checks.check_policy_failures(policy_failures)
print("prod today:", policy_failures(package.PROD, package.STAGING))
print("prod on 25 Nov:", policy_failures(package.PROD_25_NOV, package.STAGING))'''),
    code('''print("the full check (schema + all rules):", package.check_config({"dev": package.DEV, "staging": package.STAGING,
                                                                       "prod": package.PROD_25_NOV}))
display(pd.DataFrame(package.INCIDENTS_2026, columns=["2026 incidents caused by", "count"]))
display(pd.DataFrame(package.POLICY_CATCHES, columns=["rule", "caught in CI"]))
print(package.config_incidents())'''),
    md("""
The 5 s timeout fails `prod timeout >= staging`, in CI, before it ships. Config caused 5 of 2026's 14 incidents, as many
as code; with schema and policy checks, config incidents fell about 70 %. Secrets are **references** (`vault:llm/prod`),
never values, so the files can be reviewed and diffed safely.
"""),
    md(f"""
## Part D · A model on a laptop {concept_tag(20)}

Developers run an 8B model with **Ollama** to try prompts without a key or a bill. Will it fit? Weights at 4 bits
plus the KV cache for an 8k-token conversation:
"""),
    code('''print("KV cache per token:", package.kv_bytes_per_token(), "bytes")
print(package.laptop_fits())
display(pd.DataFrame(package.BENCH_2_DEC))
print(package.self_host_cost())
display(pd.DataFrame(package.WHERE_MODELS_RUN, columns=["where", "for", "cost", "in the release eval?"]))'''),
    md("""
2 × 32 layers × 8 KV heads × 128 dimensions × 2 bytes = **128 KB a token**; 8k tokens ≈ **1 GB**, plus 4 GB of weights:
it fits an 8 GB laptop GPU. But on the 2 December smoke set the local model passed **43/50** against **48/50** for the
production model. Local models are for fast iteration; release evals run on the model customers get. Self-hosting a
GPU at $730 a month only costs $0.62 per million tokens if it's busy 30 % of the time.
"""),
    *playground("📦 1 · Package", "Change the image size, or set prod's timeout to 5 s, and watch the policy fail."),
    md("""
## Questions to take back
1. How big are our production images, and how long does a new node take to start one?
2. Do we deploy by digest, and could we say exactly which image served a given request last week?
3. Which config differences between staging and prod are deliberate, and is that written down as a check?
"""),
    *quick_check(1),
]
