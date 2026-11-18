---
name: release-status
description: Show where a release stands, in the fixed status format. Optional argument names a beta, such as beta.10; with none, the beta in progress.
argument-hint: "[beta.N]"
disable-model-invocation: true
---

# Release status

Produce the report in `.claude/skills/release-triage/SKILL.md` § Reporting release status. Read that section first and follow it exactly, including its stale-line checks. Change nothing.

- No argument: report the beta in progress (the `**Next beta (beta.N):**` line of the active roadmap's `## Plan`).
- `beta.N` that is already tagged: use that section's "A shipped release" form.

Argument: $ARGUMENTS
