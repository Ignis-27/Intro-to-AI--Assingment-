---
name: running-interactive-gates
description: Runs a 7-step interactive delivery workflow (R&D Recon, Scope Grill, R&D Options & Plan, Edge-Case Lock, Staged Build, Verify & Audit, Handoff & Evolve) with short structured question checkpoints, recommended defaults, and shorthand answers like "1A, 2B". Use when starting a feature, project, migration, or research-heavy task where the approach is open, several valid options exist, or the user wants to steer at checkpoints. Use also when the user says "R&D first", "walk me through it", or "ask me as you go". Do not use for single-file fixes, quick questions, or tasks the user said to just do. Do not use when requirements and plan are already locked; use planning-and-gating alone.
---

# Running Interactive Gates

**Precedence: 3 (Stage Gates).** `enforcing-security-and-rbac` and `escalating-to-human` always win. This skill orchestrates others: `grilling-requirements`, `planning-and-gating`, `driving-tdd-and-evals`, `reviewing-code-quality`, `handing-off-session`, `evolving-harness`.

## 6 core elements
1. **R&D Recon.** Look before asking. Read the repo, docs, conventions, and prior art, then produce a Recon Brief.
2. **Interactive Checkpoint Q&A.** At each gate, ask 3–4 focused questions, each with options and a recommended default.
3. **Stage-Gate Plan Lock.** Once the user approves a plan, it is locked. Scope changes need a new checkpoint.
4. **Verification & Guardrails.** Decide how you'll verify before building. Security checks and negative tests are mandatory.
5. **Jot-Note & Handoff Memory.** Keep a running log of decisions, assumptions, and open items. End with a handoff note.
6. **Cross-Agent Portability.** Use plain-markdown checkpoints with no tool-specific syntax. Any agent can run the workflow or resume it.

## Questioning rules
- **Inspect local context first.** Never ask what reading files, manifests, git history, or docs can answer.
- **Max 3–4 questions per checkpoint.** Ask only the highest-impact ones. Bundle related choices.
- **Every question has lettered options and a recommended default** (marked ★), with a one-line reason.
- **Accept shorthand.** `1A, 2B`, a bare `2C`, `defaults`, or `use defaults and proceed` (which means take every ★ and continue).
  Unanswered questions take their default. Restate what was chosen in one line before acting.
- **Don't re-ask** a question that's already answered. Don't drip questions one per turn.
- If the agent has a native question UI (e.g. Claude Code's AskUserQuestion), use it with the same content.
  Otherwise use the text format below.
- If the user says "just do it" or "no questions", skip checkpoints 2–4, use defaults, and log them as assumptions.
  Steps 6–7 still run.

### Checkpoint format
```
CHECKPOINT <n>/7 — <step name>
Found: <1–3 bullets from recon or this step>
1. <question>?  A) ... ★ (why)   B) ...   C) ...
2. <question>?  A) ...   B) ... ★ (why)
Reply like "1A, 2B" or "use defaults and proceed".
```
See `references/checkpoint_question_bank.md` for ready-made questions per step.

## 7-step workflow

| # | Step | Do | Checkpoint asks | Exit gate |
|---|---|---|---|---|
| 1 | **R&D Recon** | Read README/AGENTS.md, manifests, tests, git log, related code and docs. Research externally only if needed and allowed. Write a **Recon Brief**: facts, constraints, unknowns, risks, prior art. | Confirm goal reading. Pick a research depth if the unknowns are large. | Brief written. Unknowns either answered locally or queued as questions. |
| 2 | **Scope Grill** | Apply `grilling-requirements` to whatever is still unknown. | Outcome and acceptance, users/roles, must-haves vs non-goals, constraints. | Acceptance criteria are testable. Non-goals listed. |
| 3 | **R&D Options & Plan** | Give 2–3 options with trade-offs (effort, risk, reversibility, fit with repo), and recommend one. Draft the plan with `planning-and-gating`. | Pick an option. Approve the plan and milestone cut. | **Plan locked**: steps, files, verification method, rollback. |
| 4 | **Edge-Case Lock** | List edge cases: empty/huge/malformed input, concurrency, failures, authz (wrong role, other tenant), data migration, performance. | Which edge cases are in scope. How to handle each in-scope one (reject, degrade, retry). | Each in-scope edge case maps to a test or check. |
| 5 | **Staged Build** | Build in small increments, test-first where practical (`driving-tdd-and-evals`). Each stage stays green. Update the jot-note after each stage. | Only if blocked, or if scope or the plan would change (otherwise silent). | All plan steps done. Tests green per stage. |
| 6 | **Verify & Audit** | Run tests, lint, and typecheck. Check acceptance criteria one by one. Self-review with `reviewing-code-quality`. Run the security checklist if auth, data, or secrets were touched. | Accept or fix any findings. Ship now, or defer the nits. | Evidence recorded: command → result. Unverified items listed. |
| 7 | **Handoff & Evolve** | Write a delivery summary and handoff (`handing-off-session`). Spot repeated friction or new conventions. | Save the handoff note? Record the lesson via `evolving-harness`? | User has the summary. Harness changes only if approved. |

**Gate rules:** don't advance past a failed gate. Go back a step instead. Two failures at the same gate means `escalating-to-human`.
Security or irreversible concerns interrupt any step immediately.

## Scaling
- **Small** (≤3 files, clear ask): run steps 1, 3, 5 and 6, with one combined checkpoint after step 1.
- **Medium:** run all 7 steps. Fold the step 2 and step 4 questions into neighbouring checkpoints where possible.
- **Large or risky:** run all 7, with separate checkpoints and a milestone lock per phase.

## Jot-note (running memory)
Keep it in the conversation by default, using the format in `references/jot_note_template.md`.
Write it to a file (e.g. `docs/handoff/`) only if the project already has that folder or the user agrees at a checkpoint.
Don't create project-local harness files unasked. Never put secrets in notes.

## Output at the end
```
DONE: ...   VERIFIED: <cmd> → <result>   NOT VERIFIED: ...
DECISIONS: 1A (option), 2B ...   ASSUMED DEFAULTS: ...
FOLLOW-UPS: ...   HARNESS LESSON?: <one line or "none">
```
