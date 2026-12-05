---
name: grilling-requirements
description: Interrogates vague or underspecified requests to extract goals, users, constraints, acceptance criteria, edge cases, and non-goals before any design or code is written. Use when a request is ambiguous, high-stakes, greenfield, or uses fuzzy words like "better", "fast", "secure", "handle everything". Do not use when requirements are already concrete and testable, for trivial edits, or when the answer can be found by reading the codebase.
---

# Grilling Requirements

Goal: turn a fuzzy ask into a short, testable spec with the fewest questions possible.

## Process
1. **Restate** the request in one sentence. If you can't, it's too vague.
2. **Self-answer first.** Read the repo, docs, and existing conventions. Only ask what you cannot determine.
3. **Ask in one batch (≤5 questions)**, highest-impact first, each with a proposed default:
   > Q: Who are the users / roles? *(Default: authenticated end-users + admin.)*
4. **Probe these dimensions** (skip ones that clearly don't apply):
   - **Outcome:** what does "done" look like? How is it measured?
   - **Users & roles:** who uses it, who must *not* be able to?  (→ `enforcing-security-and-rbac`)
   - **Inputs/outputs:** formats, volumes, sources, sinks.
   - **Constraints:** performance, cost, deadlines, stack, compliance.
   - **Edge cases:** empty, huge, malformed, concurrent, partial failure.
   - **Non-goals:** what we explicitly won't build.
5. **Write the spec** (use `writing-concise-specs` format) and confirm before implementing.

## Anti-patterns
- Asking questions answerable from code.
- Asking one question per turn in a long drip.
- Accepting "make it secure/fast" without a measurable criterion.
- Starting implementation while a blocking question is open.

## Output
```
UNDERSTANDING: <one sentence>
QUESTIONS (with defaults): 1. ... 2. ...
ASSUMPTIONS IF NO ANSWER: ...
```
