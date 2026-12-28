# Worktrees for repository tasks

Use an independently located Git worktree for each active agent/task and its target repository. Worktrees separate checked-out files; they do **not** restrict other users' or agents' filesystem access. Process-only tasks that do not inspect repository files need no worktree.

## Inspect and create

Confirm the ticket's repository, branch, scope and actual base or audited commit. Read applicable repository instructions. Discover existing worktrees with `git -C <repo> worktree list` and check their owners, branches, active use and `git status --short --ignored`. Reuse an appropriate owned worktree only if safe; never change another owner's worktree or shared checkout. Preserve unrelated tracked, untracked and ignored files. Coordinate when a branch or path is already in use; do not force checkout or copy Git objects.

Use an agent-owned location of the form `.worktrees/<issue>/<repo-name>`; use distinct, recognizable names if repositories share a basename. Select an existing checkout of the requested repository, the recorded base, and an unoccupied path and branch. Examples with placeholders (substitute values rather than entering angle brackets):

```text
git -C <repo> worktree add -b <new-branch> <agent-worktree-path> <base>
git -C <repo> worktree add <agent-worktree-path> <existing-branch>
git -C <repo> worktree add --detach <review-worktree-path> <audited-commit>
```

Do not assume a base branch name or a deployment workflow. Follow repository-specific conventions and verify the branch and status in the worktree before editing. Commit ticket changes to the declared branch. Reviewers use a separate detached worktree at the exact commit under review; planning that inspects repository files also uses an appropriately owned worktree.

## Finish and clean up

A clean, unused worktree needed only for a turn can be removed after confirming its owner, active use, and tracked, untracked **and ignored** contents. Preserve anything unique under Trash-First, including the required manifest entry; coordinate with its owner. Keep worktrees needed for ongoing work or handoff. Never force-remove a dirty or in-use worktree. Once preservation and coordination are complete, use `git -C <repo> worktree remove <worktree-path>`. Removing a worktree does not delete its branch; branch deletion is a separate authorized decision. Do not reset shared checkouts or remove branch references as a cleanup shortcut.
