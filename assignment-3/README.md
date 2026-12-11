# Assignment 3: Harness, research decisions, and features

**Status:** Active. The harness and data checks are built. The data is downloaded, and the evidence is in [`evidence/`](evidence/). `A3.md` Parts 1–4 and the walk test are done. Left: the recording and a public GitHub link.
**Agent stage file:** [`STAGE.md`](STAGE.md)

## Run and test (from `assignment-3/`)
```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt   # optional, A3-only env
python -m unittest discover -s tests -t . -v     # 28 offline tests, synthetic data
python -m checks.download_data                   # ~76 MB public NYC files -> data/raw/ (git-ignored)
python -m checks.data_checks                     # writes evidence/data_check_summary.{md,json}
python -m checks.feature_checks                  # writes evidence/feature_check_summary.{md,json}
```

## Folder layout
| Path | Purpose |
|---|---|
| `STAGE.md` | A3 stage: steps, rules, done-when. Root `AGENTS.md` routes here. |
| `A3.md` | Write-up for Parts 1–4 (jot notes). |
| `walk-test.md` | Fresh-session walk-test log. |
| `checks/download_data.py` | Downloads the 3 sources over https from the official NYC hosts only, and never overwrites an existing file. |
| `checks/feature_checks.py` | Read-only feature evidence: missing counts, VIF, link to the label, and Jan–Jun vs. Jul–Dec PSI. |
| `checks/data_checks.py` | Read-only evidence: which PLUTO columns exist, the eligibility funnel, labels, share of 1s, dev/holdout counts, an outlier profile, and the workbook columns. |
| `tests/` | `unittest` tests covering the parsing, eligibility, label-window boundaries, splits, and the download guard. |
| `evidence/` | Generated outputs, small and committed. |
| `data/raw/` | Downloaded files, git-ignored. |
**Brief:** <https://github.com/bipin-a/aidi-1100-2026/blob/main/Assignments/Assignment3.md>
**Due date:** not stated in the brief. Check the course site.

**Project.** Given a Queens address and a proposed sale date, predict whether the home sells **above the median** of eligible comparable sales in its ZIP over the preceding 12 months. This is binary classification. A3 contains decisions only: no model code and no training. A4 builds the training pipeline and A5 serves the model with FastAPI.

---

## 1. Deliverables
- [x] **Public GitHub repo link** containing the harness (Part 1) and `A3.md` (or a PDF) with Parts 1–4.
- [x] **Recording** of at most 10 minutes, showing screen, voice, and face. Show the harness and the walk test first, then walk through the decisions and features. Don't read from a script.
- [ ] Be ready for an in-person follow-up. Marks can change after it.

## 2. Required content

### Part 1: Harness (committed in the repo)
- [x] Entry file: `AGENTS.md` or `CLAUDE.md`.
- [x] A stage or route for **each of A3, A4, A5**.
- [x] At least one skill **that is actually used**, committed in the repo.
- [x] A short domain glossary (`GLOSSARY.md`) with terms such as *eligible sale* and *comparison window*.
- [x] Walk test: start a fresh agent session with no history and ask "what do I do for A3?". Record what it got right and wrong, then fix one thing.
- [x] Write-up in `A3.md`:
  - [x] What was taken from each reference, and why.
  - [x] At least one piece that was rejected, and why.
  - [x] How the first draft was steered.
  - [x] Walk-test results and the fix.
- References to cite:
  - [ICM Software Workspace Template](https://github.com/bipin-a/icm-software-workspace-template) (solo size)
  - [icm-architect](https://github.com/RinDig/icm-architect)
  - [firstmate](https://github.com/kunchenguid/firstmate) (needs macOS/Linux and tmux, so it's not usable on Windows; this is a candidate for "rejected")
  - [mattpocock/skills](https://github.com/mattpocock/skills)
  - [pstack](https://github.com/cursor/plugins/tree/main/pstack)

### Part 2: Framing
- [x] The user, their decision, and whether they need a class, a probability, or both.
- [x] One example request and response on paper: a real PLUTO address and a 2025 sale date.
- [x] What one training row is, and how repeat sales of the same lot are handled.

### Part 3: Research decisions (no code)
- [x] Models: at least 2 to compare, plus a simple baseline that every model must beat.
- [x] Preprocessing: encoding and scaling per model, and transforms for skewed features (e.g. lot area).
- [x] Class balance: check the **share of 1s**, then choose SMOTE, undersampling, class weights, or nothing.
- [x] Outliers: separate data errors from real signal (lot-area extremes, `yearbuilt = 0`, very high comparison prices).
- [x] Validation: develop on Jan–Jun 2025 and hold out Jul–Dec 2025 for a single final evaluation. Explain why a random split is invalid. Choose time-ordered CV, decide on stratification, and check that splits are similar (PSI, class share).
- [x] Features: engineered features, multicollinearity check (correlation or VIF), selection method, a cap on feature count, and whether PCA helps.
- [x] Tuning: grid, random, or Bayesian (Optuna). Must actually be used in A4.
- [x] Metrics: `predict` vs `predict_proba`, and one primary metric tied to the user's decision.
- [x] Drift and explainability: how drift is detected in serving, and the explanation method (SHAP, permutation importance, or coefficients) with the reason.

### Part 4: Features
- [x] At least **5 features**. For each, one line on what it is and its source column (e.g. PLUTO `lotarea`), and how it is built from **address + date** at prediction time.
- [x] One tempting sales-workbook column that **can't** be built from address + date, and why using it would inflate results (leakage).

### Format rules
- [x] Jot notes only, **at most 4 per decision**. Paragraphs won't be read, and padding loses marks.
- [ ] EDA screenshots are optional but welcome.

## 3. Tech stack
- No model code in A3.
- Data checks use Python 3.13 with `pandas` and `openpyxl` (for xlsx). The checks are read-only and produce counts and column lists for the Verification marks. Dependencies are listed in this folder only.
- The harness is markdown: `AGENTS.md`, stage files, skills, and `GLOSSARY.md`.

## 4. Data and API needs
No API keys are needed. All sources are public downloads. They are **git-ignored and never committed**.

| Source | URL | Use |
|---|---|---|
| 2024 Queens annualized sales (xlsx) | https://home4.nyc.gov/assets/finance/downloads/pdf/rolling_sales/annualized-sales/2024/2024_queens.xlsx | Early history for comparison windows |
| 2025 Queens annualized sales (xlsx) | https://home4.nyc.gov/assets/finance/downloads/pdf/rolling_sales/annualized-sales/2025/2025_queens.xlsx | Labeled rows |
| PLUTO 24v2 (CSV zip) | https://s-media.nyc.gov/agencies/dcp/assets/files/zip/data-tools/bytes/pluto/nyc_pluto_24v2_csv.zip | ZIP code and property features |

- Join on borough, block, and lot. Take ZIP from PLUTO.
- **Eligible sale:** building class category 01–03, price at least $10,000, matched lot with a valid ZIP.
- **Label:** 1 if the price is above the median of eligible same-ZIP sales in the 12 months ending the day before the sale, otherwise 0. Skip the sale if there are fewer than 20 comparison sales.

## 5. Submission format
- Repo link, plus `assignment-3/A3.md` (or a PDF export), plus the recording file or link.

## 6. Rubric → planned file or test

| Rubric item | Weight | Planned evidence |
|---|---|---|
| Decisions and features: Parts 2–4 are justified, consistent with each other and with the models, and buildable from address + date | 30% | `A3.md` Parts 2–4. A self-check that every feature in Part 4 cites a PLUTO column or a date-derived rule. |
| Verification: the walk test, plus evidence that the decisions match the real data (PLUTO 24v2 columns exist, share of 1s, etc.) | 30% | `walk-test.md` (fresh-session log and fix). `evidence/` with the output of the data check: PLUTO column list, eligible-sale counts, share of 1s, and skipped-sale count. |
| Working harness: committed, covers A3–A5, and a fresh session can follow it | 20% | Root `AGENTS.md` routes to the `assignment-N/` stages. Committed skill(s). `GLOSSARY.md`. The walk test passes. |
| Explanation: the recording and any follow-up | 20% | Recording of at most 10 minutes. Talking points come from the `A3.md` jot notes. |
