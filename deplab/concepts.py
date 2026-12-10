"""The 27 Deployment concepts, the 7 steps and 8 chains of the Deployment decks, and the back-links: for each
concept, only the earlier concepts (LLM, RAG, System Design, AI Agents, Evals, AI Security) it uses, one line each.

Numbers follow the Deployment decks (Beginner's, Intermediate, Advanced). "Deploy 23" is concept 23 of this track;
"LLM 16", "RAG 16", "SD 12", "Agents 4", "Evals 19" and "Security 19" are concepts in the earlier tracks.
"""
from __future__ import annotations

import html

from agentlab import concepts as agents
from evallab import concepts as evals
from llmlab import concepts as llm
from raglab import concepts as rag
from sdlab import concepts as sd
from seclab import concepts as security

# id: (title, step, one line)
CONCEPTS = {
    1: ("Docker", 1, "Pack the app, its libraries and its settings into one image that runs the same everywhere"),
    2: ("Docker Compose", 1, "Start several containers together (app, database, cache, local model) with one file and one command"),
    3: ("Environment configs", 1, "The same image behaves differently in dev, staging and production because only the settings change"),
    4: ("Ollama for local models", 1, "Run open models on your own laptop or server, with no data leaving the machine"),
    5: ("CI/CD pipelines", 2, "Every change is built, tested and delivered by the same automatic steps"),
    6: ("GitHub Actions", 2, "GitHub's built-in automation: YAML workflows that run on every push or pull request"),
    7: ("Dependency scanning", 2, "Check the libraries your code imports against lists of known vulnerabilities"),
    8: ("Container image scanning", 2, "Scan the finished container for vulnerable system packages and leaked secrets"),
    9: ("Prompt versioning", 2, "Treat prompts like code: numbered, reviewed, tested and traceable"),
    10: ("Eval gates in CI", 2, "Run an evaluation suite in the pipeline and block releases that make answers worse"),
    11: ("Pipeline orchestration with Airflow", 3, "Run multi-step data and training jobs on a schedule, in the right order, with retries"),
    12: ("Experiment tracking with MLflow", 3, "Record every training run: its settings, data, scores and the files it produced"),
    13: ("Model versioning", 3, "Give every trained model a fixed number, so 'the model' always means one exact file"),
    14: ("Model registry", 3, "A catalogue of model versions and which one is approved for staging or production"),
    15: ("Infrastructure as Code", 4, "Describe servers, networks and databases in code files that build the cloud for you"),
    16: ("Cloud deployment", 4, "Run the containers on a cloud provider's managed services (AWS, GCP, Azure) instead of your own hardware"),
    17: ("Serverless functions", 4, "Small functions that run only when triggered; no servers to manage, pay per call"),
    18: ("Kubernetes basics", 5, "A system that keeps the right number of containers running, healthy and reachable"),
    19: ("Autoscaling", 5, "Add copies when traffic rises and remove them when it falls, automatically"),
    20: ("GPU instances", 5, "Machines with graphics processors to run models: powerful, expensive and slow to start"),
    21: ("Rolling deployments", 6, "Replace old copies with new ones a few at a time, so the service never stops"),
    22: ("Blue/green deployments", 6, "Run the new version beside the old one, then switch all traffic at once, and back if needed"),
    23: ("Canary releases", 6, "Send a small share of real traffic to the new version first, and watch before going further"),
    24: ("Feature flags", 6, "Switch features on or off at run time, for chosen users, without deploying again"),
    25: ("Health checks", 7, "Small endpoints that tell the platform whether a copy is alive and ready for traffic"),
    26: ("Alerts and dashboards", 7, "Graphs that show how the service is doing, and alerts that wake someone when it isn't"),
    27: ("Rollbacks", 7, "Go back to the last good version quickly when a release causes trouble"),
}

# step: (title, the question it answers, concept ids in teaching order, notebook)
LABS = {
    1: ("Package", "How do we make it run the same everywhere?", [1, 2, 3, 4], "01_package"),
    2: ("Automate", "How is every change tested, scanned and evaluated before release?", [5, 6, 7, 8, 9, 10], "02_automate"),
    3: ("Models", "Which model version is running, and how was it made?", [11, 12, 13, 14], "03_models"),
    4: ("Cloud", "Where does it run, and how is that infrastructure built?", [15, 16, 17], "04_cloud"),
    5: ("Scale", "How many copies, and what happens at peaks?", [18, 19, 20], "05_scale"),
    6: ("Release", "How do we switch to the new version without risk?", [21, 22, 23, 24], "06_release"),
    7: ("Operate", "How do we notice trouble and go back quickly?", [25, 26, 27], "07_operate"),
}

CHAINS = {
    "Container": [1, 2, 3, 4],
    "Pipeline": [5, 6, 9, 10],
    "Supply chain": [7, 8],
    "Model": [11, 12, 13, 14],
    "Infra": [15, 16, 17],
    "Scale": [18, 19, 20],
    "Release": [21, 22, 23, 24],
    "Recovery": [25, 26, 27],
}
CHAIN_LINES = {
    "Container": "Package the app once, so it runs the same on a laptop, in CI and in the cloud",
    "Pipeline": "Every change goes through the same automatic steps before it reaches customers",
    "Supply chain": "Ship nothing you haven't checked: the libraries you import and the image you build",
    "Model": "Train, record, number and store models so you always know what is running",
    "Infra": "Describe the cloud in code, then run each job on the kind of compute that suits it",
    "Scale": "Run many copies, add more when busy, and give model servers the hardware they need",
    "Release": "Swap old for new without downtime, and limit who sees the new version",
    "Recovery": "Notice trouble quickly and get back to a good version fast",
}
LAB_COLOURS = {1: "#1d4ed8", 2: "#0e7490", 3: "#7e22ce", 4: "#15803d", 5: "#a16207", 6: "#c2410c", 7: "#b91c1c"}

# Deployment concept -> [(earlier track, concept id, how this concept uses it)]. Only what is used; never a re-lesson.
# New in this track (no box): 1 Docker, 2 Docker Compose, 15 Infrastructure as Code, 21 Rolling deployments.
BACK = {
    3: [("Security", 19, "secrets appear in config only as vault references, never as values"),
        ("SD", 20, "timeouts are settings, so 'prod timeout ≥ staging' becomes a policy rule")],
    4: [("LLM", 5, "open-weight models are the ones you can run on your own machine"),
         ("LLM", 23, "a 4-bit quantized 8B model fits a laptop GPU"),
         ("LLM", 16, "the KV cache sets how much memory each conversation needs")],
    5: [("Evals", 19, "regression evals are one stage of the pipeline, run on every change")],
    6: [("Security", 19, "the deploy job gets short-lived cloud credentials by OIDC instead of stored keys")],
    7: [("Security", 1, "supply chain is on the OWASP list; this is its control for libraries")],
    8: [("Security", 19, "an image scan also looks for keys baked into layers")],
    9: [("LLM", 6, "the system prompt is the artefact being versioned"),
         ("Evals", 20, "a prompt edited outside the pipeline is prompt drift")],
    10: [("Evals", 3, "the gate runs the golden set on every prompt or model change"),
        ("Evals", 6, "an LLM judge grades the answers"),
        ("Evals", 19, "the paired regression test from Evals is the gate's verdict")],
    11: [("SD", 24, "a DAG is an async job pipeline with a schedule and retries"),
         ("RAG", 1, "the nightly embeddings refresh is the ingestion pipeline on a timer")],
    12: [("Evals", 17, "repeat runs with seeds separate a real gain from noise"),
         ("RAG", 21, "nDCG@5 is the reranker's score")],
    13: [("RAG", 16, "the reranker is the model being versioned"),
         ("Evals", 26, "p95 latency is checked like accuracy before promotion")],
    14: [("Evals", 28, "a challenger model earns production through a controlled comparison")],
    16: [("SD", 22, "the LLM API sets the availability ceiling, so a fallback is designed in"),
        ("SD", 2, "a load balancer spreads requests across zones")],
    17: [("SD", 24, "a queue in front, functions behind: an async job pipeline"),
        ("SD", 19, "the LLM's rate limit caps how many functions may run at once")],
    18: [("SD", 2, "a Service load-balances across the pods that are ready")],
    19: [("SD", 12, "Little's law: requests in flight = arrival rate × latency"),
         ("SD", 23, "at the maximum, shed or queue instead of overwhelming dependencies")],
    20: [("SD", 13, "vLLM serves the model on the GPU"),
         ("SD", 14, "continuous batching sets how many tokens a second one GPU delivers"),
         ("SD", 26, "GPU vs API cost decides whether to self-host"),
         ("LLM", 16, "KV cache memory sets how many conversations fit")],
    22: [("RAG", 8, "the HNSW index is rebuilt in green while blue serves"),
         ("RAG", 20, "recall@k on replayed queries decides the switch")],
    23: [("Evals", 28, "a canary is an A/B test with a sample size and an abort rule"),
         ("Evals", 6, "online eval: the judge grades sampled canary replies")],
    24: [("Evals", 27, "experiment flags assign users to prompt variants by stable hashing")],
    25: [("SD", 21, "circuit breakers guard dependencies, so the probe stays local"),
         ("SD", 23, "load shedding with 429 when too many requests are in flight")],
    26: [("Evals", 26, "p95 latency is the indicator behind the burn-rate page"),
         ("Evals", 21, "traces explain what the dashboard shows")],
    27: [("Security", 22, "the audit log records every change, so the rollback tool knows what to undo")],
}

NOTEBOOK = {"LLM": "https://colab.research.google.com/github/aashaysocial27-maker/llm-concepts-labs/blob/main/notebooks/",
            "RAG": "https://colab.research.google.com/github/aashaysocial27-maker/rag-concepts-labs/blob/main/notebooks/",
            "SD": "https://colab.research.google.com/github/aashaysocial27-maker/ai-system-design-labs/blob/main/notebooks/",
            "Agents": "https://colab.research.google.com/github/aashaysocial27-maker/ai-agents-labs/blob/main/notebooks/",
            "Evals": "https://colab.research.google.com/github/aashaysocial27-maker/Evals-labs/blob/main/notebooks/",
            "Security": "https://colab.research.google.com/github/aashaysocial27-maker/ai-security-labs/blob/main/notebooks/"}
_REG = {"LLM": llm, "RAG": rag, "SD": sd, "Agents": agents, "Evals": evals, "Security": security}


def name(cid: int) -> str:
    return f"{cid} · {CONCEPTS[cid][0]}"


def step_of(cid: int) -> int:
    return CONCEPTS[cid][1]


def chain_of(cid: int) -> str:
    return next(c for c, ids in CHAINS.items() if cid in ids)


def earlier(track: str, cid: int) -> dict:
    """An earlier concept: its label, one line, and the lab (and notebook) that teaches it."""
    reg = _REG[track]
    title, lab, line = reg.CONCEPTS[cid]
    nb = reg.LABS[lab][3]
    return {"label": f"{track} {cid} · {title}", "line": line, "lab": f"{track} Lab {lab}",
            "url": f"{NOTEBOOK[track]}{nb}.ipynb", "track": track, "id": cid}


def links(*ids: int) -> list[dict]:
    """Every (Deployment concept, earlier concept, why) for these concepts, in order."""
    return [{"deploy": i, **earlier(track, cid), "why": why} for i in ids for track, cid, why in BACK.get(i, [])]


def back_box(*ids: int, heading: str = "⬅ From earlier tracks") -> str:
    """Markdown: only the earlier concepts these Deployment concepts use, one line each, linked. Not a re-lesson."""
    rows = links(*ids)
    if not rows:
        return ""
    lines = [f"> - **Deploy {r['deploy']}** uses [**{r['label']}**]({r['url']}) ({r['lab']}): {r['why']}."
             for r in rows]
    return f"> #### {heading}\n> You've met these before. One line each; click to revisit.\n" + "\n".join(lines)


def chip(track: str, cid: int) -> str:
    """A small inline link to an earlier concept, e.g. next to a number in the playground: 'RAG 21'."""
    e = earlier(track, cid)
    return (f'<a href="{e["url"]}" target="_blank" title="{html.escape(e["label"] + ": " + e["line"])}" '
            f'style="font:600 11px system-ui;padding:1px 6px;border-radius:8px;background:#eef2ff;color:#3730a3;'
            f'text-decoration:none;margin-left:4px">{track} {cid}</a>')


def bridge_table() -> str:
    rows = ["| Deployment concept | Builds on | How |", "|---|---|---|"]
    for i in sorted(CONCEPTS):
        for r in links(i):
            rows.append(f"| {name(i)} | [{r['label']}]({r['url']}) ({r['lab']}) | {r['why']} |")
        if not BACK.get(i):
            rows.append(f"| {name(i)} | new in this track | |")
    return "\n".join(rows)


def coverage_table() -> str:
    rows = ["| # | Concept | Lab | Chain | In one line |", "|---|---|---|---|---|"]
    for i, (n, step, line) in sorted(CONCEPTS.items(), key=lambda kv: (kv[1][1], LABS[kv[1][1]][2].index(kv[0]))):
        rows.append(f"| {i} | {n} | {step} · {LABS[step][0]} | {chain_of(i)} | {line} |")
    return "\n".join(rows)


def map_html(highlight=()) -> str:
    cols = []
    for lab, (title, _, ids, _) in LABS.items():
        chips_ = "".join(
            f'<div style="margin:3px 0;padding:4px 6px;border-radius:6px;font:12px system-ui;'
            f'background:{LAB_COLOURS[lab] if i in highlight else "#f3f4f6"};'
            f'color:{"white" if i in highlight else "#111827"}"><b>{i}</b> {html.escape(CONCEPTS[i][0])}'
            + "".join(f'<div style="font-size:10px;opacity:.75">← {t} {c}</div>' for t, c, _ in BACK.get(i, []))
            + "</div>" for i in ids)
        cols.append(f'<div style="flex:1;min-width:110px"><div style="font:700 12px system-ui;color:'
                    f'{LAB_COLOURS[lab]}">{lab} · {html.escape(title)}</div>{chips_}</div>')
    return f'<div style="display:flex;gap:6px;flex-wrap:wrap">{"".join(cols)}</div>'


def check() -> None:
    every = list(range(1, 28))
    assert sorted(CONCEPTS) == every
    assert sorted(i for _, _, ids, _ in LABS.values() for i in ids) == every
    assert sorted(i for ids in CHAINS.values() for i in ids) == every
    for i, (_, step, _) in CONCEPTS.items():
        assert i in LABS[step][2], i
    for i, refs in BACK.items():
        assert i in CONCEPTS
        for track, cid, why in refs:
            assert track in _REG and earlier(track, cid)["label"], (i, track, cid)
            assert why and not why.endswith("."), (i, why)
