# Build-Down — Linear Tracker Adapter

The core (`../SKILL.md`) delegates tracker-touching steps to this file when `{{TRACKER}}` is Linear. Section names match the core's seam references exactly.

## MCP & discovery

The Linear connector is the one found by `../../bd-shared/session-start.md` step 4 (the one tool whose name ends in `__list_teams`); the team is `tracker.team` from the binding. The three operations this skill relies on are:

- `list_issues` — query issues by state and/or label
- `get_issue` — fetch a single issue (acceptance criteria, body, blockedBy)
- `save_issue` — create or update an issue (pass `id` to update; omit to create)

At session start, confirm the Linear connector is available (session-start step 4) and state it in the opening declaration. All tracker reads and writes go through these three calls — no direct API calls or browser-based Linear access.

## Issue scan & states

**Resolve `{{IMPLEMENT_LABEL}}`:** Per `../../bd-shared/pickup-label.md` — query the orchestrator MCP if bound, fall back to the project binding. Print the resolved value and its source. Use the resolved value for all `list_issues` label filters and `save_issue` label assignments in this session.

Pull current board state using three parallel `list_issues` calls:

1. `list_issues` filtered by `state: "In Progress"` — agent is actively working; pipeline is running
2. `list_issues` filtered by `label: "Ready for Review"` — PR is open and ready for triage
3. `list_issues` filtered by label `{{IMPLEMENT_LABEL}}`, excluding `AI-Planning`, `AI-Working`, and `Ready for Review` — queued for agent pickup (shows labeled issues in any open state, including `Backlog` and `Triage`)

**State semantics:**
- `In Progress` — agent has picked up the issue and is working; a PR branch exists or is being opened. Expected, not alarming.
- `Ready for Review` (label) — the orchestrator has finished its pass, added this label alongside the PR link, and the PR is ready. This is the primary triage queue. (`In Review` is not set by the orchestrator; a workspace may use that state for its own work.)
- Open + `{{IMPLEMENT_LABEL}}` (excluding `AI-Planning`, `AI-Working`, `Ready for Review`) — in the agent queue; pickup happens within minutes of the label being present. A labeled issue in `Backlog` or `Triage` is in this queue.

Any custom working state (e.g., a team-specific "Working" column) is treated the same as `In Progress`. Note it at orientation if present.

## Pickup trigger

An issue is picked up by the AI coding agent when it carries the `{{IMPLEMENT_LABEL}}` label and is open (state type is not completed, canceled, or duplicate). An issue is held — not dispatched — by: no `{{IMPLEMENT_LABEL}}` label; a park (cleared with `unpark_issue`, not by re-adding the label); or a blocked-by relation to another open issue. The state alone does not hold or release an issue — a labeled issue in `Backlog` or `Triage` dispatches on the next poll.

Pickup happens within minutes of the label being present. Do not manually move an issue to `In Progress` — the pipeline sets that state automatically when it starts work.

A blocked-by hold releases itself: once every blocker is completed, canceled, or a duplicate, the issue dispatches on the next poll with no write. To release an issue held only by a missing label, add the label via `save_issue`. Moving it to `Todo` in the same call keeps the board readable, though pickup does not read the state:

```
save_issue(id: <issue-id>, state: "Todo", labels: ["{{IMPLEMENT_LABEL}}", ...other labels])
```

**Label array behavior:** Linear's `save_issue` replaces the full label list — it does not append. Always pass the complete desired label array, including any existing labels you want to retain.

## Post-merge completion

The Linear↔GitHub integration auto-closes the linked issue when its PR merges. No manual state change is required in the normal case — the integration is reliable and fires promptly after merge.

**Fallback (if the auto-close does not fire):** Call `save_issue` with `id: <issue-id>` and `state: "Done"`. No verification step is needed before or after — check the issue state only if you have reason to believe the integration is degraded.

Do not invent a manual transition workflow for Linear. The auto-close is the expected path; the `save_issue` fallback is for edge cases only.

## Unblock dependents

After each merge, check whether the merged issue was listed in any other issue's `blockedBy` field. Use `get_issue` on candidate issues (identified during orientation or from the tracker's dependency graph).

An issue that already carries `{{IMPLEMENT_LABEL}}` (every issue in a feature-branch tree) needs nothing: the orchestrator starts it once each blocker is Done, Canceled, or Duplicate. For each unlabelled standalone issue whose `blockedBy` list is now fully cleared (`../../bd-shared/pipeline.md` § Wave release):

1. Check its body against what the blocker shipped, and fix it before release — the planner fixes the acceptance bar when it plans
2. Set `state: "Todo"` and add `{{IMPLEMENT_LABEL}}` to the label list via `save_issue`
3. Record it in the merged issue's build-down learnings comment: the unblocked issue ID and its new state

Do this immediately after each merge — don't batch unblocks to end of session. An unblocked issue gets into the agent queue faster if released as soon as the blocker merges.

## Follow-up filing

Use `save_issue` (no `id`) to create new issues. The initial state depends on filing context:

| Filing context | State | Labels | Assignment |
|---|---|---|---|
| Mid-session scoped fix, ready for agent | `Todo` | `{{IMPLEMENT_LABEL}}` + relevant tags | — |
| Mid-session discovery, needs planning | `Backlog` | — | — |
| Out-of-scope gap, clean and scoped | `Todo` | `{{IMPLEMENT_LABEL}}` | — |
| Out-of-scope gap, needs discussion | `Backlog` | — | — |
| Architectural finding | `Backlog` | — | `{{ARCHITECT_NAME}}` |

Default toward `Todo` + `{{IMPLEMENT_LABEL}}` when the work is well-scoped and deterministic. `Backlog` is for planning and discussion, not for parking work that could start now.

Architect-routed issues: set `state: "Backlog"`, assign to `{{ARCHITECT_NAME}}`, omit `{{IMPLEMENT_LABEL}}` — these are not agent-ready.

## Issue URL & key

**Locating the linked issue:** The Linear issue ID is embedded in the PR branch name or PR title by convention (e.g., `abc-123-feature-description` or `[ABC-123]` in the title). Extract it from whichever is present; prefer branch name when both exist.

Use `get_issue` with that ID to retrieve the full issue record (acceptance criteria, body, blockedBy, labels).

**Issue URL:** Construct the Linear URL as `https://linear.app/<team>/issue/<issue-id>` for use in learnings comments and PR descriptions. Use this URL when referencing issues in GitHub PR comments or tracker comments — do not use bare issue IDs where a link would be clearer.
