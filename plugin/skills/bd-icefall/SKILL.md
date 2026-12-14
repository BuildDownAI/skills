---
name: bd-icefall
description: "Draft. Sweep for stuck work: issues and PRs that stopped moving with no sign on the board. Trigger this skill when the user says 'bd-icefall', 'icefall', 'what is stuck', 'stuck work', 'sweep the board', 'why is nothing moving', 'what is waiting on me', 'morning sweep', or asks for a check of everything the pipeline should be working on. bd-icefall reads the orchestrator and the tracker across every mapped project, finds each issue or PR that should be moving and is not, names the cause with its evidence, and says who or which skill clears it. It separates work that waits on nobody from work that waits on a person. It is read-only: it changes no label, state, comment, or setting. Use bd-system-questions to ask about one issue; use bd-icefall to sweep all of them. Built to run on a schedule."
metadata:
  suite: builddown
  client: any
  requires: [orchestrator, tracker]
---

# Icefall Skill (draft)

The icefall is the stretch of the route where the ground moves and the gaps are covered. Work stops there with no sign on the board. bd-icefall walks every mapped project, finds the work that should be moving and is not, and says why.

`bd-system-questions` answers a question about one issue. `bd-build-down` drives the PRs in front of it. Neither one looks for the issue that nobody asked about. bd-icefall does.

Run [`../bd-shared/session-start.md`](../bd-shared/session-start.md) first; its printed lines open the reply. This skill is read-only, so it has no target mapping: sweep every mapping on the orchestrator.
Write the report per [`../bd-shared/ste.md`](../bd-shared/ste.md).

**It changes nothing.** No label, no state, no comment, no release, no unpark. Do not call a tool whose description implies a write. A sweep runs on a schedule with nobody watching, and each fix needs the checks that its own skill carries. So each finding names the fix and who or which skill makes it.

**Done when.** The user has one report. Each stall class below was checked, or the report says which one was not checked and why. Each finding carries its evidence.

## Why it works this way

- **The orchestrator sees only the issues that carry the pickup signal.** An issue that should carry the signal and does not is invisible to every orchestrator tool. So the sweep reads the tracker for those.
- **A stall has one root and many symptoms.** One parked issue can hold ten dependents. So report the root once, with what it holds.
- **Most open work is not stuck.** A run is in flight, a queue waits behind a capacity cap, a blocker is itself moving. So a finding needs evidence that nothing will move the work. Age alone is not evidence.
- **Waiting on a person is different from waiting on nobody.** The first is a reminder. The second is a defect. The report keeps them apart.

## What to read

Discover the orchestrator's tools as `bd-system-questions` Step 1 does: the discovery list is the authority on what exists. If a tool named below is not in the list, do not check its stall classes, and say so in the report. Apply [`../bd-shared/orchestrator-auth.md`](../bd-shared/orchestrator-auth.md) to every orchestrator call.

| Read | Orchestrator tool | What it gives |
|---|---|---|
| Every issue in scope | `list_issue_statuses` | One entry per open issue that matches the pickup query, plus merged and failed issues of the last 7 days. Each has a state (`ready`, `planning`, `awaiting-approval`, `plan-approved`, `implementing`, `pr-ready`, `merged`, `failed`, `unknown`) and `changedAt` |
| What runs now | `list_in_flight_jobs` | Each job's issue, repo, phase, and elapsed seconds |
| Every open PR | `list_open_pulls` | Each open PR in every mapped repo. `workflow.state` is `active` when the orchestrator still has work on it and `settled` when it has none |
| Holds above the issue | `get_tenant_health`, `list_projects` | Runner mode, failing setup checks, `awaitingDecisionCount`, paused projects, capacity caps |
| Held reservations | `list_dispatch_reservations` | Each held dispatch reservation and its age |
| One suspect | `get_issue_dispatch_status` | In-flight flag, dedup entry, the last five dispatches, each phase's breaker and park, the setup checks that need attention |

`get_issue_dispatch_status` is one call per issue. Call it for suspects, not for every issue.

The tracker gives what the orchestrator cannot: blocking relations, parent and child, assignee, and the issues that carry no pickup signal. Make each tracker read as the active adapter says (`../bd-shared/trackers/{{TRACKER}}.md` § MCP & discovery, and `../bd-build-down/trackers/{{TRACKER}}.md` § Issue scan & states). When the session cannot reach a mapping's tracker, sweep that mapping from the orchestrator side only and list groups 3 and 4 as not checked.

A large board splits cleanly by mapping. Give each mapping to a sub-agent when the harness has them and the board is large; a small board needs none.

## The stall classes

Check group 1 first. An issue under a group 1 hold is not a finding of its own.

### 1. A hold above the issue

| Stall | Evidence | Who clears it |
|---|---|---|
| The orchestrator is deploying | Any call answers `deploy-in-progress` | Nobody. Say so in one line (`orchestrator-auth.md` § Deploy hold) and stop the sweep. Dispatch resumes when the deploy finishes |
| A project is paused | `list_projects` shows the mapping as paused | An admin, on the orchestrator's admin page. Every issue of that mapping waits |
| A setup check fails | `get_tenant_health` → `setupChecks` with failing core checks; or a breaker with `configurationProblem: true` in `get_issue_dispatch_status` | An admin. The check names its fix |
| The orchestrator cannot see a team | Issues at `ready`, never dispatched, every precondition green | An admin. On Linear the orchestrator's app must be a member of the issue's team; the poll sees nothing in a team it is not in |
| A KG refresh waits for a decision | `awaitingDecisionCount` above 0 | The operator, with `bd-kg-refresh` |
| A reservation is held | A row in `list_dispatch_reservations` with a large age and a finished or missing job | An admin releases it |

A runner mode other than `default` is not a stall, but say it: the failover lever is pulled.

### 2. An issue carries the pickup signal and does not move

Start from `list_issue_statuses`. Leave out every issue that is in `list_in_flight_jobs` and within its project's job timeout.

| Stall | Evidence | Who clears it |
|---|---|---|
| Parked | State `failed` (a park marks an issue failed); `get_issue_dispatch_status` shows a breaker with `parked: true`. The orchestrator parks after three counted failures of one phase, or at the PR's gap-fill limit. On Linear no label shows a park | Fix the cause that the breaker names. Then an admin clears the park with `unpark_issue`. Re-adding the pickup label does not clear it |
| Held by dispatch dedup | State `ready`; a `dedupEntry` and no run | If the last dispatch completed with a PR, the issue already ran: it needs a new issue, not a second run. Otherwise an admin clears the entry with `clear_dispatch_dedup`, with the tracker's issue id (`dedupEntry.issue_id`), or someone replaces the issue with a new one |
| Blocked by a blocker that will not finish | State `ready`; a native blocking relation to an open issue | Follow the chain to its root and report the root. The root is one of the other rows, or a blocker that carries no pickup signal and has no owner |
| A link in the wrong direction (Jira) | The issue sits at `Ready` with no run; its `Blocks` link has the blocker and the blocked issue reversed | A person removes the link in Jira and makes it again. No tool deletes a link (`../bd-shared/trackers/jira.md` § Dependencies) |
| A run that ended without moving the issue | State `planning` or `implementing`, an old `changedAt`, and no job in flight | Read `get_issue_dispatch_status`. On Jira, a person may have set that status by hand, which hides the issue from pickup: set it to `Ready` |
| A run past its timeout | In flight, with elapsed time far past the project's job timeout | Check the run. A long implementation is usually a large issue, not a stall |
| A failed run that is not parked | State `failed` in the last 7 days; no park | Give the phase and the last conclusion. For `MAX_TURNS_EXHAUSTED` the usual cause is an issue past the size threshold, and the fix is a split (`../bd-shared/pipeline.md` § Diagnosing a run that hit its limit) |

### 3. An issue should carry the pickup signal and does not

The orchestrator cannot see these. Find them in the tracker. Start from the issues that merged in the last 7 days and read what each one blocks. Then read the open issues in the containers that hold an in-scope issue.

| Stall | Evidence | Who clears it |
|---|---|---|
| A dependent that nobody released | Open, no pickup signal, at least one blocker, every blocker terminal. Not assigned to the architect, and not held on the user's word | `bd-build-down`: check the body against what the blocker shipped, then release it (its adapter § Unblock dependents). A standalone chain has hand release, so this stall follows every merge that no session saw (`../bd-shared/pipeline.md` § Wave release) |
| Siblings that wait for a merged pilot | Three or more same-template issues; the pilot is merged; the others carry no signal | `bd-build-down`: update the bodies from the pilot's PR, then release them (`pipeline.md` § Pilot-first sequencing) |
| A label with no status (Jira) | The `AI-Implement` label, `AI-Implement Status` unset, no open blocker, no architect assignment | Probably filed with the label only. Set `AI-Implement Status` to `Ready` (`../bd-build-down/trackers/jira.md` § Pickup trigger). An issue held on purpose looks the same, so say that |

### 4. A tree that cannot finish

For each in-scope issue that is a grouping parent, read its children (`../bd-shared/feature-branch-grouping.md` §3 and §4).

| Stall | Evidence | Who clears it |
|---|---|---|
| An open child without the pickup signal holds the tree | Every designated child is terminal; one or more open children carry no signal. The orchestrator shows this only as a log line | Release the child, close it, or move it out from under the parent. If it is an operator child, it waits on its owner: put it in group 6 |
| The children are done and no top-of-tree PR opens | Every child terminal, the parent not Done, no open PR titled `[ai-implement] Feature branch ready for review` for it | One of three. The parent's closing run failed or is parked (group 2). A child holds it (the row above). Or a roll-up conflicted: a child is Done and its work is missing from the parent's branch, and a person merges the child's branch into the parent's by hand |
| A child PR outside its tree | A child's PR targets the repo base branch, not `ai-implement/<mode>/<key>` | The child was designated before its parent. Close the PR, delete the branch, and release again in order (`bd-build-down` §2i, Staging a tree) |

### 5. A pull request that waits

From `list_open_pulls`.

| Stall | Evidence | Who clears it |
|---|---|---|
| Ready, and nobody triaged it | `workflow.state` is `settled`, the issue is `pr-ready`, the PR is open | A session: `bd-build-down`, or `bd-super-build-down` for many |
| A conflict that no run will resolve | A conflicted PR that is not a grouped child on a project with Auto-merge on | `bd-build-down` posts the conflict comment (its §2f and §2i) |
| A PR whose issue is closed | The issue is Done or Canceled and the PR is open | Close the PR, or link it to the issue that replaced the old one |
| A PR the orchestrator has no verdict on | `workflow` is absent and the PR is old | Say so. It may be a PR opened by hand |

A PR that carries a migration or an auth change, and a top-of-tree PR, wait on a person: group 6.

### 6. Waiting on a person

List these by person, oldest first. They are not defects.

- A plan at `awaiting-approval`: a person sets `Plan Approved`. Only a Jira mapping with `autoApprovePlans` set to `false` reports this state.
- A top-of-tree PR: the reviewer. While it is open, the tree is parked.
- A PR with a migration or an auth change: the architect, or the user where there is no architect.
- An issue assigned to the architect with no pickup signal.
- An open operator child: its assignee.
- A KG refresh at its decision gate: the operator.

## How old is too old

These are starting values. Use the user's values when they give them, and print the values in use at the top of the report.

| Signal | Starting value | Why |
|---|---|---|
| `ready` with no run | 10 minutes | The orchestrator polls about once a minute and picks up an issue within minutes |
| In flight | The project's job timeout | Past it, the run is a stuck-candidate |
| `pr-ready` with no triage | 1 day; mark it stale at 5 days | `bd-build-down` treats a PR older than 5 days as possibly drifted |
| Waiting on a person | List all; mark those older than 3 days | A reminder, not an alarm |

## The report

```
Icefall — {date} — {N} mappings · {I} issues in scope · {P} open PRs
Thresholds: ready {10 min} · triage {1 day} · person {3 days}

Held above the issue
- {hold} — since {when} — holds {what} — {who clears it}

Stuck, waiting on nobody ({n})
1. {issue or PR} — {the stall, in one line}
   Evidence: {the field or the relation that shows it}
   Holds: {the issues that wait behind it}
   Clear it: {the fix} — {who, or which skill}

Waiting on a person ({n})
- {person}: {item} — {what they do} — {age}

Moving: {in flight} in flight · {queued} queued behind a cap or a moving blocker
Not checked: {stall class} — {reason}
```

Order the stuck list by how many issues each finding holds, then by age. Leave out a section that has nothing in it. When nothing is stuck, the report is one line:

> Icefall — {date}: nothing stuck. {n} in flight, {m} waiting on a person.

After the report, if the user names findings to clear, hand each one to the skill that owns its fix. This skill still writes nothing.

## On a schedule

A scheduled sweep prints the report and stops. It asks nothing. It keeps no memory between sweeps, so a finding repeats until someone clears it.

## What this draft does not settle

These are open questions for the first runs. Tell the user what you see.

- Whether the starting thresholds are right.
- Which AI-Implement release first serves each tool in the table. The skill checks for each tool by name; it does not yet name the release.
- Manual steps. A build-down records them in learnings comments with no done-mark, so this sweep cannot tell an open step from a finished one.
- Whether the sweep should remember what it reported last time, and where.
- Whether it should offer to clear the safe findings itself, such as an unblocked dependent, or always hand them to `bd-build-down`.
- What a sweep costs on a large board, where group 3 reads the tracker container by container.
