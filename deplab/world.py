"""The change and the people who ship it: prompt v13 (PR #4412) and the 3 December reranker incident.

ExampleBank, PowerCo, the people, IDs and numbers are invented for teaching; prices are illustrative. The tools
named (Docker, GitHub Actions, Kubernetes, Terraform, MLflow, Airflow, Ollama, Trivy, KEDA, Argo Rollouts, vLLM)
are real and widely used.
"""
from __future__ import annotations

PEOPLE = [("Sam", "developer: wrote the fix"), ("Kiran", "platform engineer: pipelines, cluster"),
          ("Meera", "ML engineer: the reranker model"), ("Neha", "security lead: scans"),
          ("Asha", "customer: 1 of 1 M a day")]

PR = {"number": 4412, "author": "Sam", "opened": "1 December",
      "title": "Refund prompt v13: say refunds for confirmed disputes arrive within 5 working days (POL-12 §3)",
      "fixes": "the '3 days' answer found in error analysis"}

ASHA = "PowerCo charged my electricity bill twice, ₹2,340 each. When will I get my money back?"

PROMPT_V12 = ("You are ExampleBank HelpDesk. Be brief and kind. For a duplicate debit, open a dispute and tell the "
              "customer the refund usually arrives in 3 days.")
PROMPT_V13 = ("You are ExampleBank HelpDesk. Be brief and kind. For a duplicate debit, open a dispute and tell the "
              "customer the refund arrives within 5 working days (POL-12 §3). Quote the dispute ID.")

# What each prompt version answers (recorded: the 'cassette' the integration tests replay)
CASSETTE = {
    "v12": "I've opened dispute DR-4471 for the second ₹2,340 PowerCo debit. You'll get your refund in 3 days.",
    "v13": "I've opened dispute DR-4471 for the second ₹2,340 PowerCo debit. The refund arrives within 5 working "
           "days (POL-12 §3).",
}
FINAL = CASSETTE["v13"]
POD = "helpdesk-api-7f9c (one of 18)"
IMAGE = "helpdesk-api:1.13.0"
DIGEST = "sha256:4be1…"
COMMIT = "4f2e91c"

# One change, from merge to every customer (the decks' anatomy slide)
ANATOMY = [
    (1, "Package", "image helpdesk-api:1.13.0 built from the Dockerfile; settings per environment", "1.5 min"),
    (2, "Automate", "GitHub Actions: 380 tests, dependency + image scans, prompt v13 detected, eval gate 96 %", "7.5 min"),
    (3, "Models", "reranker model loaded from the registry alias 'production'", "at start-up"),
    (4, "Cloud", "deployed to staging, then production, on a Terraform-built cluster in Mumbai", "30 min"),
    (5, "Scale", "Kubernetes rolls pods one at a time; autoscaling adds more at peaks", "≈ 6 min"),
    (6, "Release", "prompt v13 canary 1 % → 10 % → 50 % → 100 %, feature flag for the new dispute flow", "≈ 8 h"),
    (7, "Operate", "health checks, dashboards and alerts watch it; rollback ready", "always on"),
]

# 3 December: the reranker incident
INCIDENT = [("14:00", "reranker v8 promoted to 'production' in the registry (no shadow check yet)"),
            ("14:02", "p95 reply time climbs from 1.9 s towards 6.4 s; 8 % of replies over 3 s"),
            ("14:04", "fast-burn page (14.4× over 5 min and 1 h); the dashboard annotation shows the v8 promotion"),
            ("14:10", "Kiran rolls the alias back to 'previous' (v7)"),
            ("14:13", "all 12 reranker pods converged to v7"),
            ("14:14", "burn rate back below 1×: recovered")]

SCALE = {"replies a day": 1_000_000, "average req/s": 12, "peak req/s": 40, "3 Dec surge req/s": 95,
         "p95 reply (s)": 1.9, "SLO": "99.5 % of replies < 3 s", "PRs a day": 25, "pipeline runs a day": 30,
         "production deploys a week": 12, "cloud resources": 180, "platform $ a month": 9_800}
