"""Shared pieces for the notebook sources."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from deplab import concepts  # noqa: E402

OWNER_REPO = "aashaysocial27-maker/deployments-labs"
REPO_URL = f"https://github.com/{OWNER_REPO}.git"
LLM_REPO = "https://github.com/aashaysocial27-maker/llm-concepts-labs"
RAG_REPO = "https://github.com/aashaysocial27-maker/rag-concepts-labs"
SD_REPO = "https://github.com/aashaysocial27-maker/ai-system-design-labs"
AGENTS_REPO = "https://github.com/aashaysocial27-maker/ai-agents-labs"
EVALS_REPO = "https://github.com/aashaysocial27-maker/Evals-labs"
SECURITY_REPO = "https://github.com/aashaysocial27-maker/ai-security-labs"

SETUP = f'''# Setup: run this cell first. It finds (or downloads) the course repo and your API keys.
import os, sys, subprocess, pathlib

REPO_URL = "{REPO_URL}"
KIT_URL = ""          # aibuilderlabs.in fills this in when you download the notebook from the site

def _find_root():
    here = pathlib.Path.cwd()
    for p in [here, *here.parents]:
        if (p / "deplab" / "__init__.py").exists():
            return p

ROOT = _find_root()
if ROOT is None:                                   # opened in Colab straight from GitHub
    ROOT = pathlib.Path("/content/deployments-labs")
    if not ROOT.exists() and KIT_URL:              # the course code, from the link in this notebook
        import io, urllib.request, zipfile
        zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(KIT_URL).read())).extractall(ROOT)
    elif not ROOT.exists():
        subprocess.run(["git", "clone", "--depth", "1", REPO_URL, str(ROOT)], check=True)
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
if "google.colab" in sys.modules:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", "requirements.txt"], check=True)

import pandas as pd
pd.set_option("display.max_colwidth", 140)
from llmlab import keys, providers
keys.load_all()            # Claude, OpenAI, Gemini, Grok keys from Colab Secrets; none is fine
print("Answering now:", providers.mode())
print(f"Real API calls stop once this session spends ${{providers.budget():.2f}}; change it with providers.set_budget(5).")'''


def md(text):
    return ("md", text.strip("\n"))


def code(solution, student=None):
    return ("code", solution.strip("\n"), None if student is None else student.strip("\n"))


def colab_badge(nb_name: str) -> str:
    url = f"https://colab.research.google.com/github/{OWNER_REPO}/blob/main/notebooks/{nb_name}.ipynb"
    return f"[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)]({url})"


def concept_header(lab: int) -> tuple:
    """The 'concepts covered' box and the '⬅ From earlier tracks' box (one line per earlier concept, linked)."""
    title, question, ids, nb = concepts.LABS[lab]
    rows = "\n".join(f"> | **{i}** | **{concepts.CONCEPTS[i][0]}** | {concepts.CONCEPTS[i][2]} |" for i in ids)
    chains = ", ".join(f"**{c}**" for c, m in concepts.CHAINS.items() if set(ids) & set(m))
    return md(f"""
> ### 🎯 Concepts covered in this lab
> Step {lab} of 7 · **{title}** · *{question}*
>
> | # | Concept | In one line |
> |---|---|---|
{rows}
>
> Part of the {chains} chain(s). Each part below is tagged with its concept number, as in the Deployment decks.

{concepts.back_box(*ids) or "> Nothing from earlier tracks here: these concepts are new in this track."}
""")


def concept_tag(*ids: int) -> str:
    return "🏷️ " + " · ".join(f"Concept {i}: {concepts.CONCEPTS[i][0]}" for i in ids)


def quick_check(lab: int) -> list:
    return [md(f"## Quick check\n\nThree questions. Answer with letters, e.g. `quiz.check({lab}, \"b a c\")`."),
            code(f'''from deplab import quiz
quiz.show({lab})'''),
            code(f'quiz.check({lab}, quiz.answers({lab}))     # the answers, with explanations',
                 f'quiz.check({lab}, "")          # ✏️ your answers, e.g. "b a c"')]


def playground(tab: str, what: str) -> list:
    return [md(f"""
## See it in the playground

The **Deployment Playground** shows this lab with buttons instead of code: open the **{tab}** tab. {what}
In Colab the cell prints a public link you can share with colleagues who don't code (it works while this notebook
runs).
"""), code('''from deplab.playground import launch
app = launch()          # app.close() stops it''')]
