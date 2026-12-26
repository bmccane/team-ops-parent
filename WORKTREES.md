# Worktree isolation for any Git repository

For repository work, each agent uses its own worktree for the ticket's declared repository and branch (review uses a detached worktree at the audited commit). This applies to planning that inspects repository files, implementation and review; YouTrack-only or process-only work without repository access needs no worktree. Worktrees isolate checkouts, not host access or confidentiality.

Discover with `git -C <repo> worktree list`, inspect ownership and status, and reuse an appropriate owned clean worktree if safe. Otherwise create a separately located worktree using the existing checkout and the ticket's actual base/commit, e.g. `git -C <repo> worktree add -b <branch> <agent-owned-path> <base>`; select an unoccupied path and branch, avoid changing shared checkouts, and coordinate with any current owner. Reviewers use `git -C <repo> worktree add --detach <review-path> <commit>`. Do not assume repository names, base branch, remote, or deployment process; follow the target repository's instructions. Use separate task paths/branches for concurrent changes; Git refuses simultaneous checkout of one branch without force, which must not be used to bypass ownership.

After a turn-scoped read-only inspection, a clean unused worktree may be removed after checking tracked, untracked and ignored files (`git status --short --ignored`), ownership and active use. Preserve unique files and uncommitted work under Trash-First, and coordinate before removal; never force-remove a dirty or in-use tree. Keep worktrees required for handoff or ongoing work. `git worktree remove` does not delete the branch: branch deletion is a separate authorized decision. For rollback, stop using the workflow and remove only safely preserved, unused worktrees; do not reset shared checkouts or remove branch references.

## TeamOps script example

Git worktrees provide independent checked-out files, **not confidentiality or filesystem access control**. Agents share a host user and can read one another's worktrees. Agent commands must explicitly use the relevant worktree's `scripts/yt` when testing; `yt` on PATH remains the deployed copy. Existing cron, deployment, `.local/bin` and the primary `team-ops/scripts` checkout are not modified by this procedure.

## Create an agent worktree

Use the existing parent repository; do not clone or copy its Git objects. Confirm the intended base and branch in the ticket, and make sure the destination is absent before creation. For example, replacing `<ticket-branch>` with the ticket's declared branch:

```sh
repo=/home/pi/.openclaw/workspace/team-ops
worktree="$repo/dev/.worktrees/team-ops-parent"
git -C "$repo" status --short --branch
git -C "$repo" worktree list
mkdir -p "$(dirname "$worktree")"
git -C "$repo" worktree add -b <ticket-branch> "$worktree" main
```

The corresponding PM and reviewer locations are `$repo/pm/.worktrees/team-ops-parent` and `$repo/reviewer/.worktrees/team-ops-parent`. For an existing branch use `git -C "$repo" worktree add "$worktree" <ticket-branch>` instead. Git refuses to check out a branch already in another worktree; coordinate with its owner, never force it. Use distinct branches and paths for concurrent tasks. Reviewer policy still requires a dedicated detached review worktree. Do not change the primary checkout or alter other agents' worktrees.

Run development tools and tests from the worktree, e.g. `cd "$worktree"` and `./scripts/yt --agent eng-dev --help`; running `yt` by itself may use the deployed version. Local credentials stay outside Git; no tokens in test fixtures or logs. The parent repository already ignores `dev/`, `pm/`, and `reviewer/`, so these paths are excluded there. Those are separate repositories: each owner should check `git -C "$repo/dev" check-ignore -v .worktrees/team-ops-parent` (substituting their own folder), and, if needed, add `/.worktrees/` to that repository's local Git exclude file after inspecting it. Preserve its existing entries; do not edit tracked `.gitignore` or another agent's repository. Ask the repository owner to apply a local exclude if necessary. Local excludes are not access control.

## Verify and roll back

Run `python3 -m unittest discover -s scripts/tests -p 'test_worktree_isolation.py' -v`. The test creates disposable synthetic repositories and never calls deployed commands or cron. On inspection, three current user-crontab entries invoke `/home/bmccane/.local/bin/yt-poll`; the deployed poller matched the repository copy byte-for-byte and places `/home/bmccane/.local/bin` first on PATH before invoking `yt` by name. Neither cron nor deployed files are changed by this procedure. Human-controlled release from a reviewed version remains separate; no general CI/CD or release source has been verified. Filename inspection found no tracked general CI configuration or deployment script in the examined checkout; this is not proof that no external pipeline exists.

To return to shared-checkout operation, stop using the separate worktree. After confirming with its owner that all unique work is committed or otherwise safely preserved, use `git -C "$repo" worktree remove "$worktree"`; never force removal of a dirty tree. Coordinate any branch deletion separately. The main `team-ops/scripts` and deployed `.local/bin` copies remain in place. Reverting the ignore/documentation changes requires a reviewed Git revert; do not remove still-used worktrees. Ownership: eng-dev implements; eng-reviewer audits the Git configuration and ignore rule; wbmccane performs human review before merge.
