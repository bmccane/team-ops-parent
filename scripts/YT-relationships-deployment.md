# yt relationships release notes

Use `scripts/yt --agent eng-dev relationships OPE-3` to inspect parent and subtask relationships. Results contain `parent` and `subtasks` arrays, including IDs, summaries, Stage (or State) and assignee; missing fields are null. API permissions govern visibility.

Development and review run the repository copy and isolated tests; they must not replace the deployed `.local/bin/yt` or change cron. eng-dev implements, eng-reviewer audits, and wbmccane performs human review/UAT, merge, tagging and deployment. After approval the human selects the reviewed release and copies its `scripts/yt` to the verified deployed path, retaining executable permissions and verifying `yt --help` and a safe read-only relationships request. Keep tokens outside Git.

For rollback, the human selects a previously released Git tag, retrieves its `scripts/yt` from a separate release worktree, and copies it to the verified deployed path with executable permissions; verify the previous CLI works. Do not switch or overwrite a development worktree with uncommitted changes. Record the selected release and rollback tag at deployment.
