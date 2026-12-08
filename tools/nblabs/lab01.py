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
    code('''from deplab import checks, package
# What: Load the course helpers: checks and packaging tools. Why: how the app is packaged decides how fast and safely it ships.'''),
    md(f"""
## Part A · An image that starts fast {concept_tag(1)}

The old image was 1.2 GB: build tools, test data and caches shipped to production. A **multi-stage build** compiles
in one stage and copies only what runs into a slim final stage: 180 MB, in four layers.
"""),
    code('''display(pd.DataFrame(package.LAYERS, columns=["layer", "MB"]))
# What: Show the layers of the container image and their sizes. Why: big layers slow every deploy and scale-up.
display(pd.DataFrame(package.image_table()))
# What: Show the image options compared. Why: pick the smallest that works.'''),
    md("""
A node with nothing cached pulls the slim image in **3 s** instead of **20 s**: new pods serve 17 s sooner at a
surge. Layers are shared, so the registry stores each one once:
"""),
    code('''print("a 3-node surge pulls", package.surge_pull(), "MB (old image:", package.surge_pull(image_mb=1200), "MB);",
      "with the base layers cached:", package.surge_pull(base_cached=True), "MB")
# What: Print how much data a 3-server scale-up pulls, for the new and old images, and with base layers cached. Why: smaller images mean servers start serving customers sooner.
print(package.registry_storage())
# What: Print the registry storage needed. Why: every version is kept, so it adds up.
display(pd.DataFrame(package.BUILD_TIMES, columns=["build", "seconds"]))
# What: Show build times. Why: slow builds slow every fix.'''),
    md("""
300 tags take **0.8 GB** with shared layers instead of 54 GB. Build caches bring a cold 240 s build down to 48 s for a
code-only change. Images are deployed **by digest** (`sha256:…`), never by a tag like `:latest`, so what was tested is
exactly what runs.

## Part B · One stack per CI job {concept_tag(2)}

Integration tests need the API, Postgres, Redis and a stand-in for the LLM. **Docker Compose** starts them together,
waits until each is healthy (`up --wait`) and tears them down after.
"""),
    code('''print(package.compose_job())
# What: Print the job that runs the app and its services together for tests. Why: test the real setup, not a guess.
display(pd.DataFrame(package.TEST_TIERS, columns=["tests", "the LLM is", "cost", "time", "catches"]))
# What: Show the test tiers: how the model is handled, cost, time and what each catches. Why: cheap tests run often; real-model tests run before release.'''),
    md("""
Each job gets its own stack (1.2 GB of RAM; 7.2 GB for 6 at peak). Shared test environments failed 1 run in 5;
isolated ones, 0 in 200. The LLM is a **cassette**: recorded answers keyed by the prompt's hash, so a changed prompt
forces a reviewed re-recording instead of silently replaying an old answer.
"""),
    code('''store = {"hash-v12": "…refund in 3 days."}
# What: A store of recorded model replies (cassettes), keyed by prompt hash. Why: tests replay recorded replies, so they're fast, free and repeatable.
print(package.cassette("hash-v12", store))
# What: Look up the reply for version 12's prompt. Why: it's recorded, so it replays.
print(package.cassette("hash-v13", store))
# What: Look up version 13's. Why: not recorded, so the test must say so instead of calling the model silently.'''),
    md(f"""
## Part C · Settings that differ only where they should {concept_tag(6)}

Dev, staging and prod use the same keys; values differ. A **schema** checks each environment's ranges; a **policy**
compares them. On 25 November someone set prod's model timeout to 5 s while staging stayed at 10 s.
"""),
    code('''display(pd.DataFrame({"dev": package.DEV, "staging": package.STAGING, "prod": package.PROD, "prod, 25 Nov": package.PROD_25_NOV}))
# What: Show the settings for dev, staging, prod, and prod as it was on 25 November. Why: a wrong setting in prod caused a real incident.'''),
    md("""
**✏️ Exercise 1 · Cross-environment policy.** Write `policy_failures(prod, staging)` returning a list of the rules
that fail, in this order and with exactly these names:

1. `"prod timeout >= staging"`: prod's `model_timeout_s` must be at least staging's
2. `"prod replicas >= 3"`: prod's `replicas_min` must be at least 3
3. `"no debug logs in prod"`: prod's `log_level` must not be `"debug"`
"""),
    code('''def policy_failures(prod, staging):
    # What: Define the rules prod settings must follow. Why: catch dangerous settings before they reach customers.
    out = []   # What: Start an empty list of failures. Why: collect every broken rule.
    if prod["model_timeout_s"] < staging["model_timeout_s"]:
        # What: Prod's timeout must not be shorter than staging's. Why: a shorter one cuts off replies that worked in testing.
        out.append("prod timeout >= staging")
    if prod["replicas_min"] < 3:
        # What: Prod must run at least 3 copies. Why: one failure must not take the service down.
        out.append("prod replicas >= 3")
    if prod["log_level"] == "debug":
        # What: Prod must not log at debug level. Why: debug logs can contain customer data.
        out.append("no debug logs in prod")
    return out   # What: Return the broken rules. Why: an empty list means it's safe to ship.

policy_failures = checks.check_policy_failures(policy_failures)
# What: Check your function. Why: the results below depend on it.
print("prod today:", policy_failures(package.PROD, package.STAGING))
# What: Check today's prod settings. Why: should pass.
print("prod on 25 Nov:", policy_failures(package.PROD_25_NOV, package.STAGING))
# What: Check the 25 November settings. Why: the bad timeout would have been caught.''',
         '''def policy_failures(prod, staging):
    # What: Define the rules prod settings must follow. Why: catch dangerous settings before they reach customers.
    raise NotImplementedError   # ✏️ check the three rules in order; append each failing rule's name
    # What: Your turn: check the three rules and list the ones that fail. Why: catch dangerous settings before they reach customers.

policy_failures = checks.check_policy_failures(policy_failures)
# What: Check your function. Why: the results below depend on it.
print("prod today:", policy_failures(package.PROD, package.STAGING))
# What: Check today's prod settings. Why: should pass.
print("prod on 25 Nov:", policy_failures(package.PROD_25_NOV, package.STAGING))
# What: Check the 25 November settings. Why: the bad timeout would have been caught.'''),
    code('''print("the full check (schema + all rules):", package.check_config({"dev": package.DEV, "staging": package.STAGING,
                                                                       "prod": package.PROD_25_NOV}))
# What: Run the full settings check: format plus all rules. Why: run on every change, automatically.
display(pd.DataFrame(package.INCIDENTS_2026, columns=["2026 incidents caused by", "count"]))
# What: Show what caused this year's incidents. Why: settings mistakes are a big share.
display(pd.DataFrame(package.POLICY_CATCHES, columns=["rule", "caught in CI"]))
# What: Show which rules would have caught them. Why: the case for the checks.
print(package.config_incidents())   # What: Print the settings-related incidents. Why: what the checks prevent.'''),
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
# What: Print the KV cache size per token. Why: decides what model fits on a machine.
print(package.laptop_fits())   # What: Print what fits on a laptop. Why: developers can test locally for free.
display(pd.DataFrame(package.BENCH_2_DEC))
# What: Show the benchmark from 2 December. Why: speed and quality of self-hosted options.
print(package.self_host_cost())   # What: Print the cost of self-hosting. Why: compare with paying per call.
display(pd.DataFrame(package.WHERE_MODELS_RUN, columns=["where", "for", "cost", "in the release eval?"]))
# What: Show where models run and for what. Why: each place must be covered by the release eval.'''),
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
