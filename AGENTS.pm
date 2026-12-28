# TeamOps Project Instructions

These instructions apply when working on the TeamOps project.
Agent-wide safety and privacy rules still apply.

## Scope

This workspace contains shared TeamOps scripts and documentation.
The `pm/`, `dev/`, and `reviewer/` directories are separate agent
workspaces; do not modify them as part of a shared-project task
unless the task explicitly includes them.

## yt and yt-poll

- Develop and test the copies in this project's `scripts/` directory.
- The copies in `/home/bmccane/.local/bin/` are deployed runtime files.
- Do not replace deployed files, change cron, or deploy as part of
  development or testing. Brian approves and controls release.
- Use isolated test configuration and safe test data. Do not trigger
  production poller actions while testing.
- Keep credentials and token files outside Git, test fixtures, logs,
  tickets, and messages.

## Handoff

For changes to deployed scripts, document:

- Files and commit reviewed.
- Tests run and their results, including anything not tested.
- Compatibility or configuration changes.
- Deployment, verification, and rollback steps.
- Whether deployed files or cron were changed.
