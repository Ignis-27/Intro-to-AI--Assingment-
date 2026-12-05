# Stage A3: Harness, research decisions, features

**Goal:** Produce `A3.md` (Parts 1–4, jot notes, max 4 per decision) backed by real-data evidence, plus a walk test of the harness. **No model code, no training.**

Full checklist and rubric mapping: [`README.md`](README.md). Terms: [`../GLOSSARY.md`](../GLOSSARY.md).

## Inputs
- Brief: https://github.com/bipin-a/aidi-1100-2026/blob/main/Assignments/Assignment3.md
- Data, downloaded to `data/raw/` (git-ignored) by `python -m checks.download_data`.

## Current status (update this when a step finishes)
Steps 1–7 are **done**. Only step 8, the recording, is left, plus pushing the repo to a public GitHub link. Each step below is marked ✅ done or ⏳ to do, so a fresh session can see progress without searching for `TODO`s.

## Steps (in order)
1. ✅ **Data:** download the three public files. Only do this once the user approves.
2. ✅ **Evidence:** run `python -m checks.data_checks`. This writes `evidence/data_check_summary.md` and `.json`, which cover:
   - which PLUTO columns exist
   - eligible-sale counts
   - labeled versus skipped counts
   - share of 1s
   - development and holdout counts
3. ✅ **Part 2, framing:** the user and their decision, one example request and response, and what one row represents. Use `grilling-requirements`.
4. ✅ **Part 3, decisions:** nine topics. Every choice must be consistent with the evidence. Use `auditing-ml-leakage` for the validation and feature choices.
5. ✅ **Part 4, features:** at least 5, each traced to a PLUTO column that exists in `evidence/`, plus one leaky workbook column.
6. ✅ **Part 1, harness write-up:**
   - what was taken from each reference
   - one rejected piece
   - how the draft was steered
7. ✅ **Walk test:** start a fresh agent session and ask "what do I do for A3?". Log the result in `walk-test.md`, then fix one thing.
8. ⏳ **Recording:** 10 minutes or less, showing screen, voice, and face.

## Rules
- The **user makes the decisions**. The agent researches, drafts options, and checks work. Don't fill in Parts 2–4 choices without asking.
- Features must be buildable from **address + date** only.
- Validation is time-ordered: develop on Jan–Jun 2025, hold out Jul–Dec 2025. Never use a random split.
- No secrets, and no raw data in git.

## Done when
- Every box in `README.md` sections 1–2 is ticked.
- `python -m unittest discover -s tests` passes.
- The `evidence/` files exist and come from the real data.
