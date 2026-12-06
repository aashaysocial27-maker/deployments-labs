"""Build the notebooks from their sources.

    python tools/build_notebooks.py

For each lab in tools/nblabs/, writes a learner version with ✏️ TODOs (notebooks/NN_*.ipynb) and a solved version
(notebooks/solutions/NN_*_solution.ipynb). A code cell given as code(solution, student) differs between the two.
Also writes docs/quizzes.md, docs/quiz_answers.md and docs/concepts.md.
"""
import importlib
import sys
from pathlib import Path

import nbformat as nbf

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "nblabs"))

LABS = [f"lab{i:02d}" for i in range(11) if (HERE / "nblabs" / f"lab{i:02d}.py").exists()]


def build(cells, solution: bool):
    nb = nbf.v4.new_notebook()
    nb.metadata = {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                   "language_info": {"name": "python"}, "colab": {"provenance": []}}
    for n, c in enumerate(cells):
        if c[0] == "md":
            cell = nbf.v4.new_markdown_cell(c[1])
        else:
            cell = nbf.v4.new_code_cell(c[1] if (solution or c[2] is None) else c[2])
        cell.id = f"cell-{n:03d}"              # fixed IDs, so a rebuild is identical (CI checks this)
        nb.cells.append(cell)
    return nb


def main():
    nbdir = ROOT / "notebooks"
    (nbdir / "solutions").mkdir(parents=True, exist_ok=True)
    for name in LABS:
        lab = importlib.import_module(name)
        nbf.write(build(lab.CELLS, False), nbdir / f"{lab.NAME}.ipynb")
        nbf.write(build(lab.CELLS, True), nbdir / "solutions" / f"{lab.NAME}_solution.ipynb")
    from deplab import concepts, quiz
    docs = ROOT / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "quizzes.md").write_text(quiz.markdown(False) + "\n", encoding="utf-8")
    (docs / "quiz_answers.md").write_text(quiz.markdown(True) + "\n", encoding="utf-8")
    (docs / "concepts.md").write_text(
        "# The 27 Deployment concepts and the earlier concepts they build on\n\n"
        "Generated from `deplab/concepts.py`.\n\n## By step\n\n" + concepts.coverage_table()
        + "\n\n## Chains\n\n" + "\n".join(f"- **{c}** ({' → '.join(map(str, ids))}): {concepts.CHAIN_LINES[c]}"
                                          for c, ids in concepts.CHAINS.items())
        + "\n\n## Bridge from the LLM, RAG, System Design, AI Agents, Evals and AI Security tracks\n\n" + concepts.bridge_table() + "\n", encoding="utf-8")
    print("Built", 2 * len(LABS), "notebooks in", nbdir, "and docs/quizzes.md, docs/concepts.md")


if __name__ == "__main__":
    main()
