# YouTrack issue tag associations

Run the repository version without deploying it:

```sh
scripts/yt --agent eng-dev tags OPE-13 list
scripts/yt --agent eng-dev tags OPE-13 add 'Existing tag name'
scripts/yt --agent eng-dev tags OPE-13 remove 'Existing tag name'
scripts/yt --agent eng-dev tags OPE-13 replace --tag 'Existing tag name' --tag 'Another existing tag' --confirm-non-atomic
scripts/yt --agent eng-dev tags OPE-13 replace --clear --confirm-non-atomic
```

Use any accessible readable issue ID. Names are exact and must resolve to exactly one visible existing tag. The CLI does not create, rename or delete tag definitions; remove detaches only the named association. Listing and observed results are permission-filtered. Duplicate add and absent remove are no-ops based on the initial visible snapshot. Authorization errors and ambiguous/missing tags fail nonzero. The issue is checked separately before listing.

**Replace is explicitly opt-in and non-atomic.** `--tag` may be repeated; `--clear` explicitly requests an empty *visible* set. The command warns and prints its plan before mutation, resolves all requested tags first, adds before removing, stops on first failure, and only removes associations in the initial visible snapshot. It reports completed operations, any failed/uncertain operation, and the final visible state if readable; a failure, unavailable final read or observed mismatch exits nonzero. It does not automatically retry or roll back. The plan and final read are not locks: concurrent changes can race between reads and writes, including to the same association. Races or inaccessible tags may not be detectable, and a successful response is not proof of a complete or atomic set. Prefer individual add/remove when preservation matters; inspect actual state before retrying an uncertain result.

The installed instance answered read-only `GET /api/issues/OPE-13/tags` with an empty list. Association POST/DELETE and permission behavior have not been tested against live tags; isolated tests simulate the API. `GET /api/tags` is used to resolve visible tag definitions. No global tag writes are performed.

Development and review use repository scripts and isolated fixtures; do not overwrite `.local/bin/yt` or modify cron. After independent review, wbmccane owns merge, release tagging, deployment and UAT. Human deployment copies the reviewed release's `scripts/yt` to the verified deployed location with executable permissions and performs safe read-only checks. For rollback, select a verified previous release or commit in a separate release worktree, restore its `scripts/yt` and verify; preserve unique work and do not switch a dirty development checkout. Credentials remain outside Git.
