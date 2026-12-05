# Checkpoint Question Bank

Pick at most 3–4 per checkpoint. Delete any question that recon already answered. Always mark one default with ★ and give a one-line reason. Adapt the wording to the task.

## Checkpoint 1: R&D Recon
1. **Goal reading.** I read the goal as "<one sentence>". Is that right?
   A) Yes ★   B) Narrower: <...>   C) Broader: <...>
2. **Research depth.**
   A) Local repo and docs only ★ (enough for most changes)   B) Plus official docs and library references   C) Deep comparison of external options and prior art
3. **Existing pattern to follow.**
   A) Mirror `<path/module>` ★   B) Introduce a new pattern (needs justification)
4. **Constraint check.** Any hard deadline, stack lock, or compliance rule I can't see in the repo?
   A) None ★   B) Yes (specify)

## Checkpoint 2: Scope Grill
1. **Primary outcome / acceptance.**
   A) <measurable criterion> ★   B) <alt>   C) Other
2. **Users and roles.**
   A) Authenticated users + admin ★   B) Single internal user   C) Public/anonymous plus roles (specify)
3. **Must-have vs non-goal.** Defer <feature X> to a follow-up?
   A) Defer ★ (keeps the scope lockable)   B) Include now
4. **Delivery shape.**
   A) One PR ★   B) Several stacked PRs per milestone   C) Spike or prototype only

## Checkpoint 3: R&D Options & Plan
1. **Approach.**
   A) <option A>: <effort/risk/fit> ★   B) <option B>: <...>   C) <option C>: <...>
2. **Plan approval.** Lock the plan as listed (N steps, files, verification)?
   A) Lock ★   B) Lock with edits (specify)   C) Re-plan
3. **Testing strategy.**
   A) TDD for domain logic, integration tests for endpoints ★   B) Tests after the build   C) Evals (non-deterministic)
4. **Rollback.**
   A) Git revert, no data change ★   B) Feature flag   C) Migration with a down step

## Checkpoint 4: Edge-Case Lock
1. **In-scope edge cases.** Default: all listed except <X>.
   A) Accept the default ★   B) Add <...>   C) Remove <...>
2. **Invalid input handling.**
   A) Reject with 4xx/validation error ★   B) Coerce and warn   C) Skip and log
3. **Failure of dependency <Y>.**
   A) Fail fast with a clear error ★   B) Retry with backoff   C) Degrade gracefully
4. **Authorization negatives.**
   A) 401/403/cross-tenant tests required ★   B) N/A (no auth surface; state why)

## Checkpoint 5: Staged Build (only when blocked or the plan changes)
1. **Blocker.** <what>.
   A) <fix within plan> ★   B) Change plan: <...> (re-locks the plan)   C) Escalate or stop

## Checkpoint 6: Verify & Audit
1. **Findings.** <N> found (<severities>).
   A) Fix blockers and majors, list the nits ★   B) Fix all   C) Ship as-is (accept the risk; log it)
2. **Unverified items.** <list>.
   A) Accept and note in handoff ★   B) Verify now (<how>)

## Checkpoint 7: Handoff & Evolve
1. **Handoff note.**
   A) Summary in chat only ★   B) Also write `docs/handoff/YYYY-MM-DD-<topic>.md`
2. **Harness lesson.** "<one-line lesson>"
   A) Skip ★   B) Record via `evolving-harness`
3. **Commit.**
   A) Don't commit ★ (default unless asked)   B) Commit (Conventional Commits)   C) Commit and push
