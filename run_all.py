"""One command that reproduces every number and figure in the paper.

    python run_all.py            # data audit + paper tables/figures + tests
    python run_all.py --full     # also the Appendix benchmark demo and the executed notebook
    python run_all.py --pdf      # also compile paper/main.pdf (needs pdflatex + bibtex)

Exit code is non-zero if any step fails.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = sys.executable


def step(title, cmd, cwd=ROOT):
    print(f"\n=== {title}\n$ {' '.join(cmd)}", flush=True)
    result = subprocess.run(cmd, cwd=cwd)
    if result.returncode != 0:
        print(f"[FAIL] {title} (exit {result.returncode})")
        sys.exit(result.returncode)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--full", action="store_true", help="also run the Appendix benchmark demo and notebook")
    ap.add_argument("--pdf", action="store_true", help="also compile paper/main.pdf")
    args = ap.parse_args()

    step("1/3 Audit of the extracted evidence (schema, vocabularies, bib keys, Eq. 2)",
         [PY, "src/benchmark.py", "--config", "config.json"])
    step("2/3 Paper Tables I-V and Figs. 1-2", [PY, "src/paper_results.py"])
    if args.full:
        step("Appendix: synthetic benchmark logs", [PY, "src/benchmark.py", "--generate-raw"])
        step("Appendix: benchmark processing", [PY, "src/process_data.py"])
        step("Appendix: benchmark figures", [PY, "src/visualize.py"])
        step("Appendix: executed notebook", [PY, "src/make_notebook.py"])
    step("3/3 Automated tests", [PY, "-m", "unittest", "discover", "-s", "tests", "-v"])
    if args.pdf:
        if not shutil.which("pdflatex") or not shutil.which("bibtex"):
            print("[FAIL] pdflatex/bibtex not found; install TeX Live or upload paper/ to Overleaf")
            sys.exit(1)
        paper = ROOT / "paper"
        for cmd in (["pdflatex", "-interaction=nonstopmode", "main.tex"], ["bibtex", "main"],
                    ["pdflatex", "-interaction=nonstopmode", "main.tex"],
                    ["pdflatex", "-interaction=nonstopmode", "main.tex"]):
            step("paper: " + cmd[0], cmd, cwd=paper)
    print("\n[OK] All steps finished. Paper numbers: reports/paper/; figures: paper/fig_*.pdf")


if __name__ == "__main__":
    main()
