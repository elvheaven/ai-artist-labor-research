# What Secondary Evidence Says About Generative AI and Commercial Visual Artists

**Paper:** [`paper/main.pdf`](paper/main.pdf), a 4-page IEEE conference paper: *What Secondary Evidence Says About Generative AI and Commercial Visual Artists: A Mixed-Methods Synthesis*
**Authors:** Zhanerke Abdumalik, Zhansaya Baikenova. Research Methods in IT, final exam.
**License:** MIT ([LICENSE](LICENSE))

This repository contains every input, script and output behind the paper. All numbers in the paper's tables and figures are regenerated from `data/extracted/` with **one command**.

## Quick start (about one minute)

```bash
git clone https://github.com/elvheaven/ai-artist-labor-research.git
cd ai-artist-labor-research
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run_all.py
```

`run_all.py` runs three steps and stops with a non-zero exit code if any of them fails:

1. **Audit** of the extracted evidence (`src/benchmark.py --config config.json`): schema, controlled vocabularies, unique IDs, bibliography keys, Eq. (2) re-expression.
2. **Paper results** (`src/paper_results.py`): Tables I to V as CSV in `reports/paper/` and Figs. 1 and 2 as PDF in `paper/`.
3. **Tests** (`python -m unittest discover -s tests`): 41 tests, including checks that the regenerated numbers equal the ones printed in the paper.

Options: `python run_all.py --pdf` also compiles `paper/main.pdf` (needs `pdflatex` and `bibtex`); `python run_all.py --full` also runs the Task 3 synthetic benchmark demo and notebook (see [Appendix](#appendix-task-3-synthetic-benchmark)). `make`, `make paper` and `make test` do the same.

Tested with Python 3.13 on Linux; exact package versions are pinned in [`requirements.txt`](requirements.txt). The pipeline has no randomness, so the outputs are identical on every run.

## Where each number in the paper comes from

| Paper element | Produced by | Output file |
|---|---|---|
| Table I: the 14-source library, tiers A–D, rows per source | `src/paper_results.py` from `data/extracted/library.csv` | `reports/paper/table1_library.csv` |
| Table II: rows by verification status | `src/paper_results.py` | `reports/paper/table2_verification.csv` |
| Table III: reported effects, Δ by Eq. (2), authors' printed value | `src/paper_results.py` | `reports/paper/table3_effects.csv` |
| Fig. 1: forest plot with 95% intervals (Eq. 3) | `src/paper_results.py` | `paper/fig_forest.pdf` |
| Fig. 2: survey shares with Wilson intervals (Eq. 4) | `src/paper_results.py` | `paper/fig_survey.pdf`, `reports/paper/survey_items_wilson.csv` |
| Table IV: joint display | written from Table III, Fig. 2 and `data/extracted/qualitative_themes.csv` | – |
| Table V: naive pooling baseline (fixed effect, DerSimonian–Laird, leave-one-study-out) | `src/paper_results.py` | `reports/paper/table5_pooling.csv`, exact rows in `reports/paper/pooling_rows.csv` |
| "3 of 4 studies decline" (SWiM effect direction) | `src/paper_results.py` | `reports/paper/study_directions.csv` |
| All other numbers in the text (Q, I², τ², PI, cross-checked sensitivity, 22–90% range, Lovato row sums) | `src/paper_results.py` | `reports/paper/paper_numbers.json` |

## Data

There are **no model weights**: the study is a synthesis of published secondary evidence, not a trained model. The "raw data" are the extraction tables, and the run logs are the CSV/JSON files in `reports/paper/`.

| File | Content |
|---|---|
| [`data/extracted/library.csv`](data/extracted/library.csv) | The 14 sources: design, population, period, tier, what was read |
| [`data/extracted/effect_estimates.csv`](data/extracted/effect_estimates.csv) | 51 reported estimates with SE, unit, window, comparison group, location in source, verification status |
| [`data/extracted/survey_items.csv`](data/extracted/survey_items.csv) | 76 survey rows (Jiang et al. 2026, Lovato et al. 2024, AOI 2026, SoA 2024) |
| [`data/extracted/qualitative_themes.csv`](data/extracted/qualitative_themes.csv) | 20 themes (Jiang et al. 2026, Kyi et al. 2025) with the authors' own support wording |
| [`data/extracted/source_register.csv`](data/extracted/source_register.csv), [`candidate_sources.csv`](data/extracted/candidate_sources.csv) | Source assessment and sources still to add |

Column definitions: [`docs/data_dictionary.md`](docs/data_dictionary.md). How the library was assembled and what each source can support: [`docs/source_assessment.md`](docs/source_assessment.md).

**How the data were collected.** The library is a convenience sample: 11 records from the earlier course stage plus 3 added by targeted search. Page text was retrieved with an AI-assisted web-page reader, and one coder recorded each number with its location. `verification_status` records how far each row was checked. 10 of 51 estimates are cross-checked, and Demirci et al. and Makridis were read only through abstracts and summaries.

## Repository layout

```text
├── paper/                  main.tex, refs.bib, main.pdf, fig_forest.pdf, fig_survey.pdf
├── data/extracted/         the evidence base (inputs)
├── reports/paper/          every table and number of the paper (outputs)
├── src/
│   ├── paper_results.py    Tables I–V, Figs. 1–2, pooling baseline, Wilson intervals
│   ├── benchmark.py        audit of the extracted data (+ Task 3 demo generator)
│   ├── process_data.py     Task 3 demo only
│   ├── visualize.py        Task 3 demo only
│   └── make_notebook.py    Task 3 demo notebook
├── tests/                  41 unit and regression tests
├── docs/                   data dictionary, source assessment, methodology passport, domain model, Task 3 README
├── run_all.py, Makefile    one-command reproduction
└── requirements.txt        pinned dependencies
```

## What the paper does and does not claim

- Estimates from different studies are **not pooled**; the pooling in Table V is an illustration of why not. The fixed-effect mean is −3.1%, the random-effects mean is −15.7% with a prediction interval of [−42%, +22%], and dropping either study moves the answer between about −3% and −23%.
- Three of four studies on image-related work or artists report declines in a human-side outcome; Makridis reports no clear earnings change; total sales on the one stock-image marketplace rose by 47.7%.
- Survey intervals describe precision only: the samples are self-selected.
- No source measures creative control directly; RQ3 uses proxies.

## Appendix: Task 3 synthetic benchmark

The folders `data/raw/`, `data/processed/`, `reports/figures/` and `notebooks/` hold the Task 3 software-engineering demo: **simulated** Gaussian latencies for a "Proposed vs Baseline" pipeline with a guardrail and bootstrap intervals. It is **not** evidence about artists and is **not used in the paper**. Its full description is in [`docs/benchmark_demo.md`](docs/benchmark_demo.md); run it with `python run_all.py --full`.

## Citation

```bibtex
@misc{abdumalik2026aiartist,
  title  = {What Secondary Evidence Says About Generative AI and Commercial Visual Artists:
            A Mixed-Methods Synthesis},
  author = {Abdumalik, Zhanerke and Baikenova, Zhansaya},
  year   = {2026},
  howpublished = {GitHub repository},
  url    = {https://github.com/elvheaven/ai-artist-labor-research}
}
```
