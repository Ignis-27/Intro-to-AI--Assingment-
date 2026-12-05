# Jot-Note Template

A running memory for one task. Update it at every checkpoint and after each build stage. Keep it under about 40 lines. Never include secrets, tokens, or raw personal data.

```markdown
# Jot-Note: <task> (<YYYY-MM-DD>)

## Step: <n>/7 <name>   Status: on track | blocked | done

## Recon Brief
- Facts: <stack, key files, conventions found>
- Unknowns: <open> → <answered at checkpoint n>
- Risks: <...>

## Decisions (checkpoint → choice → why)
- C1 → 1A, 2A: local recon only; mirror `app/services/orders.py`
- C3 → 1B: option B (feature flag), approved by user

## Assumed defaults (not explicitly answered)
- C2 Q4: one PR

## Locked plan
1. [x] <step> (verified: `pytest tests/test_x.py` → 12 passed)
2. [ ] <step>

## Edge cases → tests
- empty payload → `test_create_empty_returns_422`
- other tenant's object → `test_get_other_tenant_404`

## Open items / follow-ups
- <...>
```

## Handoff conversion (step 7)
Turn the jot-note into the `handing-off-session` template:
- Decisions → "Decisions made"
- Locked plan → "Current state" and "Next steps"
- Edge cases and verification evidence → "Verification status"
