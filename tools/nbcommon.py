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

SETUP = f'''# Setup: run this cell first. It finds (or downloads) the course code and your API keys.

import os, sys, subprocess, pathlib
# What: Load Python's standard tools for files, folders and running commands. Why: the same setup has to work in Colab and on a laptop.

REPO_URL = "{REPO_URL}"
# What: Where the course code lives on GitHub. Why: Colab starts empty each time, so it needs to know where to fetch the code from.
KIT_URL = ""          # aibuilderlabs.in fills this in when you download the notebook from the site
# What: A download link for the course kit. Why: learners who get the notebook from the site download the code from there, not from GitHub.

def _find_root():
    # What: A helper that looks for the course folder here, or in any folder above. Why: on a laptop you open the notebook inside the course folder, so nothing needs downloading.
    here = pathlib.Path.cwd()
    # What: Start from the folder the notebook is running in. Why: that's the most likely place for the course folder.
    for p in [here, *here.parents]:
        # What: Check this folder, then each folder above it. Why: the notebook may be one or two folders down inside the course folder.
        if (p / "deplab" / "__init__.py").exists():
            # What: The course folder is the one that contains the deplab code. Why: that's the one thing every copy of this course has.
            return p

ROOT = _find_root()
# What: Look for the course folder. Why: if it's already here, the download steps below are skipped.
if ROOT is None:                                   # opened in Colab straight from GitHub
    # What: Not found: we're in Colab, opened straight from GitHub or the site. Why: then the code has to be fetched before anything else can run.
    ROOT = pathlib.Path("/content/deployments-labs")
    # What: Use a folder in Colab's workspace. Why: it's where Colab keeps files for this session.
    if not ROOT.exists() and KIT_URL:              # the course code, from the link in this notebook
        # What: If there's a kit link, download the kit from it. Why: the site's link always matches the notebook you downloaded.
        import io, urllib.request, zipfile
        # What: Load the tools to download and unzip a file. Why: the kit arrives as one zip file.
        zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(KIT_URL).read())).extractall(ROOT)
        # What: Download the kit and unzip it into the course folder. Why: one download brings all the code and data the labs need.
    elif not ROOT.exists():
        # What: Otherwise, with no kit link, copy the code from GitHub. Why: so the notebook also works when opened straight from GitHub.
        subprocess.run(["git", "clone", "--depth", "1", REPO_URL, str(ROOT)], check=True)
os.chdir(ROOT)
# What: Move into the course folder. Why: the labs find their files (data, documents, settings) from there.
sys.path.insert(0, str(ROOT))
# What: Tell Python where the course code is. Why: so lines like "from deplab import ..." work.
if "google.colab" in sys.modules:
    # What: In Colab, install the packages the course needs. Why: Colab starts fresh each session; on a laptop you install them once yourself.
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", "requirements.txt"], check=True)

import pandas as pd
# What: Load pandas, the table tool. Why: most results in these labs are shown as tables you can compare at a glance.
pd.set_option("display.max_colwidth", 140)
# What: Show longer text in table cells. Why: answers and documents are easier to judge when you can read them whole.
from llmlab import keys, providers
# What: Load the key helper and the code that sends questions to the models (shared with the LLM track). Why: keys are read safely, so they never appear in the notebook, and every call is counted and priced.
keys.load_all()            # Claude, OpenAI, Gemini, Grok keys from Colab Secrets; none is fine
# What: Read any API keys you saved in Colab Secrets. Why: keys stay in Secrets, so sharing this notebook never shares your key (or your bill).
print("Answering now:", providers.mode())
# What: Say what will answer: real models (if you have keys) or the free offline demo. Why: know from the start whether the numbers you see are real or a demonstration.
print(f"Real API calls stop once this session spends ${{providers.budget():.2f}}; change it with providers.set_budget(5).")
# What: Show the spending cap for this session. Why: a safety net, so a loop of experiments can't run up a surprise bill.'''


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
            code(f'''from deplab import quiz   # What: Load the quiz. Why: three quick questions show whether the main ideas stuck.
quiz.show({lab})
# What: Show Lab {lab}'s three questions. Why: answer them before reading on; recalling is what makes it stick.'''),
            code(f'''quiz.check({lab}, quiz.answers({lab}))     # the answers, with explanations
# What: Check the answers (here, the right ones) and read why each is right. Why: the explanations show why each wrong option is tempting, which is where real decisions go wrong.''',
                 f'''quiz.check({lab}, "")          # ✏️ your answers, e.g. "b a c"
# What: Check your answers and read why each is right. Why: the explanations show why each wrong option is tempting, which is where real decisions go wrong.''')]


def playground(tab: str, what: str) -> list:
    return [md(f"""
## See it in the playground

The **Deployment Playground** shows this lab with buttons instead of code: open the **{tab}** tab. {what}
In Colab the cell prints a public link you can share with colleagues who don't code (it works while this notebook
runs).
"""), code('''from deplab.playground import launch
# What: Load the playground: an app that does what this notebook did, with buttons instead of code. Why: colleagues who don't code can try it themselves.
app = launch()   # What: Start it. Why: share the link with your team, so a decision can be agreed together.
# To stop the app when you're done, run: app.close()''')]
