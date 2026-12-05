# CLAUDE.md — Intro to AI (Assingment)

@AGENTS.md

## Claude Code specifics
- Skills: global skills are available from `~/.claude/skills` (linked to `~/.agents/skills`). Project-pinned copies, if any, live in `./.claude/skills/` and take priority for this repo.
- Follow the precedence order in AGENTS.md: Security > Escalation > Stage Gates > Domain/Engineering > Formatting/Git.
- Use the task list for multi-step work; state verification commands and results before declaring done.
- Never edit `~/.claude/skills` directly — change `~/.agents/skills` via the `evolving-harness` skill.
