# TeamOps script checkout isolation

Git worktrees provide independent checked-out files, **not confidentiality or filesystem access control**. Agents share a host user and can read one another's worktrees. Agent commands must explicitly use the relevant worktree's `scripts/yt` when testing; `yt` on PATH remains the deployed copy. Existing cron, deployment, `.local/bin` and the primary `team-ops/scripts` checkout are not modified by this procedure.

## Create an agent worktree

Use the existing parent repository; do not clone or copy its Git objects. Confirm the intended base and branch in the ticket, and make sure the destination is absent before creation. For example, replacing `<ticket-branch>` with the ticket's declared branch:

```sh
repo=/home/pi/.openclaw/workspace/team-ops
worktree="$repo/scripts/worktrees/eng-dev/OPE-EXAMPLE"
git -C "$repo" status --short --branch
git -C "$repo" worktree list
mkdir -p "$(dirname "$worktree")"
git -C "$repo" worktree add -b <ticket-branch> "$worktree" main
```

For an existing branch use `git -C "$repo" worktree add "$worktree" <ticket-branch>` instead. Git refuses to check out a branch already in another worktree; coordinate with its owner, never force it. Create one distinct branch and destination per concurrent task, e.g. replace `eng-dev` with `eng-pm` or `eng-reviewer` where appropriate. Reviewer policy still requires a dedicated detached review worktree. Do not change the primary checkout or alter other agents' worktrees.

Run development tools and tests from the worktree, e.g. `cd "$worktree"` and `./scripts/yt --agent eng-dev --help`; running `yt` by itself may use the deployed version. Local credentials stay outside Git; no tokens in test fixtures or logs. The `/scripts/worktrees/` ignore rule prevents the primary checkout from reporting nested worktrees as untracked, not access to them. Each worktree has its own ignored nested path; avoid nesting worktrees recursively.

## Verify and roll back

Run `python3 -m unittest discover -s scripts/tests -p 'test_worktree_isolation.py' -v`. The test creates disposable synthetic repositories and never calls deployed commands or cron. Confirm actual jobs or deployment settings independently before claiming compatibility; no CI/CD configuration is changed here.

To return to shared-checkout operation, stop using the separate worktree. After confirming with its owner that all unique work is committed or otherwise safely preserved, use `git -C "$repo" worktree remove "$worktree"`; never force removal of a dirty tree. Coordinate any branch deletion separately. The main `team-ops/scripts` and deployed `.local/bin` copies remain in place. Reverting the ignore/documentation changes requires a reviewed Git revert; do not remove still-used worktrees. Ownership: eng-dev implements; eng-reviewer audits the Git configuration and ignore rule; wbmccane performs human review before merge.
