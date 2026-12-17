---
name: bd-summit-push
description: "Strategic assault planning for a milestone push. Trigger this skill when the user says 'bd-summit-push', 'summit push', 'strategic push', 'optimize the push', 'plan the assault', 'what order should we send these', or asks to evaluate a bd-build-up plan before filing or sending issues to the AI coding agent. A bd-summit-push sits between bd-build-up (planning) and bd-build-down (landing) — it takes a set of planned or filed issues and optimizes their sequencing, dependency graph, and issue body quality for maximum one-shot success rate through the AI coding agent pipeline. It also runs pre-flight checks during bd-build-down to anticipate architectural blindspots before merging. Use this skill when the user wants to be strategic rather than spray-and-pray with the agent pipeline, or wants to de-risk a merge sequence."
metadata:
  suite: builddown
  client: any
  requires: [tracker]
---

# Summit-Push Skill

bd-summit-push is the strategic layer between bd-build-up and bd-build-down. bd-build-up creates the work. bd-build-down lands it. bd-summit-push decides the order and finds what will fail before the agent does.

**The metaphor:** You don't summit Everest by running at it. You stage camps, acclimatize, pick weather windows, and send the right climbers in the right order. bd-summit-push does the same for a batch of issues headed to the AI coding agent.

**Two modes:**

1. **Pre-push** — a batch of planned or filed issues that the agent has not started. The output is a push manifest: the release order, the issues that are held and why, and where issues overlap. It is done when the user has the manifest and, after they approve it, the changes are applied (Phase 5).

2. **Mid-push (standalone risk scan)** — open PRs and queued issues. The output is a risk report: the conflicts, migration collisions, and dependency gaps that are coming. bd-super-build-down runs it when merge order is a real question; run it standalone when the user wants a risk scan without a bd-build-down session. It is done when the report is delivered. It changes nothing.

Run `../bd-shared/session-start.md` first; its printed lines open the reply. Then state the mode and the input (a plan, filed issues, or open PRs) in one line.

---

## Configuration

- `{{TRACKER}}` — the issue tracker (Linear or Jira)
- `{{REPO}}` — the GitHub repo, owner/name format
- `{{IMPLEMENT_LABEL}}` — label that triggers the AI coding agent pipeline. Resolved at session start per `../bd-shared/pickup-label.md`.
- `{{ARCHITECT_NAME}}` — the human who owns risky changes (migrations, auth, infra). Optional.
- `{{BUILD_CMD}}` — verification command for typed code

---

## Where it fits

- **With bd-build-up.** bd-build-up applies the shape rules and the filing check to every body it writes. On a plan that bd-build-up drafted in this session, spend this skill on the graph: order, overlap, migrations. Do not audit the same bodies a second time against the same rubric. Run it when the user asks, or when a plan's dependencies are complex enough that the order is the open question. The Phase 3 audit earns its cost on issues written somewhere else: filed by hand, filed in an earlier session, or older than the current rubric.
- **With bd-super-build-down.** It runs Mode 2 when merge order is a real question, which five or more open PRs usually is. Do not duplicate that work; use the scan output.
- **With bd-build-down.** Its own Phase 2h does merge-sequencing for smaller PR counts. Mode 2 is not needed for a routine bd-build-down.

**Reach.** Blast radius and anchors are facts about the code, so open the code: a checkout, the GitHub connector, or a sub-agent for a wide read. Mark each overlap as verified or estimated. An anchor nobody opened holds its issue (Phase 3c). If this session cannot reach the repository, use `bd-belay-on`. Mode 2 reads open PRs, so it needs GitHub access; without it, say so and stop.

---

## When to Use This Skill

**Pre-push triggers:**
- A bd-build-up plan is drafted and the user wants the order reviewed before filing
- Issues are filed but not picked up (no pickup signal yet, or the pipeline has not started)
- The user is about to release a batch and wants to be strategic about order
- The user wants to know whether a set of issues can realistically land in a single cycle

**Mid-push triggers:**
- Multiple PRs are open and the user wants merge-order planning without a full bd-build-down
- Rework patterns are appearing (PRs failing CI, inventing endpoints, missing conventions) and the user wants the root cause
- The user wants to know whether the queued issues are safe to send, given what is in flight

---

## Mode 1: Pre-Push (Plan Optimization)

### Phase 1: Ingest the Plan

Accept input in any of these forms:

- A bd-build-up plan presented in the current conversation
- A set of tracker issue IDs
- A project or milestone filter ("evaluate everything in the X project that's in Backlog or Todo")
- A raw list of objectives to be decomposed — in this case, run bd-build-up first, then bd-summit-push the result

For each issue, capture: title, body, labels, native blocking relations, and routing (assignee or `{{IMPLEMENT_LABEL}}`).

### Phase 1b: KG recon (if a KG is bound)

Before sequencing, consult the project's knowledge graph for prior learnings, decisions, and issues that touch this plan's surfaces. Follow `../bd-shared/kg-recon.md`: derive 1–3 queries from the plan's key nouns and the issue set's shared files and components, call only `mcp__<prefix>__<kg.searchTool>` (the hybrid-search tool that `kg-recon.md` resolves; `<prefix>` is the orchestrator server from `../bd-shared/session-start.md` step 1), and cite any hit that changes a sequencing or hold call, such as a prior failure class on a surface an issue touches. Advisory and non-blocking; silent skip when no KG is bound.

### Phase 2: Dependency Graph Analysis

Build the full dependency graph and evaluate it.

**2a. Critical path**
- The longest dependency chain is the minimum time to complete.
- A single issue that blocks 3+ downstream issues is a bottleneck. It needs the best body in the batch.
- Independent tracks can run in parallel. Group them.

**2b. Dependency correctness**

Three failure modes:

- **Circular dependencies** — fatal. Fix before filing.
- **Missing dependencies** — the common patterns:
  - A frontend issue does not depend on the API route it consumes
  - An API route does not depend on the migration that creates its table or columns
  - Two issues both add migrations and are not sequenced
- **Over-specified dependencies** — issues marked blocked that could run in parallel. They reduce throughput.

**2c. Migration sequencing**

- Find every issue that touches the database schema or adds a SQL migration.
- Check the project's migration policy: applied on deploy, or applied by hand by the architect?
- Confirm the dependency graph enforces the migration order.
- Two "independent" issues that both modify the same tables are not independent. Sequence them.

**2d. Blast radius**

For each issue, find the files it will touch, from its `## Files` list and from the code.

- File overlap between two issues means a conflict if they run in parallel.
- Name each high-overlap pair: "Issues {ID-X} and {ID-Y} both modify `{path}` — serialize them or expect conflict resolution".
- Mark each overlap as verified (the code was opened) or estimated.

**2e. Feature-branch grouping (both trackers)**

When the plan contains a parent/child **feature node** (`../bd-shared/feature-branch-grouping.md`), the dependency graph is not "all PRs → base." Model the **cascade**:

- Leaf children PR into their parent's **grouped branch** (`ai-implement/<mode>/<key>` — `feature` or `multi-issue`; same cascade either way, only the path segment differs), not the Default Branch.
- A parent's **own closing work** is implicitly `Blocked by:` all its labelled children, and by every child without the pickup signal while that child is open (`../bd-shared/feature-branch-grouping.md` §3), so it runs only once none of them is open. Schedule it last on the parent's branch.
- **Internal roll-ups** (child feature branch → parent branch) are automatic direct merges. They are not nodes to schedule.
- The **critical path runs through the feature node** and ends at the single **top-of-tree `feature → base` PR** (the human gate). Time-to-land is the longest leaf→…→top chain, plus the human review.
- **Labelling sequence:** label the whole tree at filing, in one pass, parent before children (`../bd-shared/pipeline.md` § Wave release). The blocking relations sequence the children. Do not sequence a parent to merge to the Default Branch before its children.

(Applies on **both** trackers — Linear via {{IMPLEMENT_LABEL}}, Jira via a non-empty `AI-Implement Status` + matching `AI-Implement Repo` field; "terminal" = Linear Done/Cancelled or Jira `statusCategory` = done or `AI-Implement Status` = `Merged`. See `../bd-shared/feature-branch-grouping.md`.)

### Phase 3: Issue Quality Audit

Find what would make each issue fail in the pipeline, and fix it before the agent sees it. The pipeline reads the body cold and asks no questions.

**3a. What to look for**

Size, a criterion that cannot be checked, an unverified anchor, and an open decision are the hold conditions of the filing check (3c). The table holds the failure modes that check does not name:

| Failure mode | What to look for | Fix |
|---|---|---|
| **API route invention** | "Create an API for X" with no exact path | Name the file path, the handler function, and the HTTP method |
| **Frontend without API contract** | A UI issue that does not give the query or the response shape | Add the exact query or endpoint path and the response shape |
| **Convention drift** | UI described with no reference to an existing component pattern | Name the existing component by path |
| **Migration without schema context** | "Add a field" with no table or column type | Name the table, column, and type; isolate the migration per hard rule 1 in `../bd-shared/issue-shape.md` |
| **Security/RLS gap** | Touches tenant-scoped tables (a `tenant_id` or equivalent) with no row-level security note | Add the security context; route policy changes to the architect |
| **Auth config drift** | Touches the auth provider, middleware, or session handling | Route to the architect with no pickup signal |
| **Storage bypass** | A file upload that does not name the project's blob/file storage convention | Name the storage layer |
| **Mock data confusion** | Criteria imply real data where only mock data exists | Note "empty state is acceptable — mock data not required", or specify the data wiring |
| **Missing verification** | No check is stated | Add `{{BUILD_CMD}}` passes plus one specific UI or API check |
| **Snapshot delta — needs accept-new-baseline** | A KG-repo issue whose `Snapshot delta:` value includes "needs accept-new-baseline" | Flag it under High-Risk Items; bd-build-down sequences the guard dry-run and the acceptance step before the issue merges |

These rows are the common cases. The project's own failure modes come from the KG recon (Phase 1b) and from the repo's `CLAUDE.md`. A failure class that recurs across two build-ups belongs in `../bd-shared/issue-shape.md` (§ Rubric evolution), where every planning skill reads it.

**3b. Issue body hardening**

Rewrite each issue that fails the audit in the canonical template and body rules, `../bd-shared/issue-body.md`. Keep its `## Files` section in the exact bullet form, because the overlap guard reads it.

**3c. The hold check**

Run the filing check in `../bd-shared/issue-body.md` on every issue. Mark each one **ready**, or **held** with the condition that holds it. Held is yes or no, not a score. Fix a held issue before it is filed or labelled. A migration or auth issue keeps its routing to the architect.

### Phase 4: Push Manifest

Produce the final output:

```
# Summit Push Manifest: {name}
Generated: {date}
Scope: {N} issues, {tracks} parallel tracks

## Push Order

**Wave 1 (no dependencies — send immediately):**
- {ISSUE-ID}: {title} — {ready | held: condition} — Track: {track}

**Wave 2 (depends on Wave 1):**
- {ISSUE-ID}: {title} — {ready | held: condition} — Blocked by: {deps}

(continue for Wave 3+)

## Parallel Tracks

- Track A: {description} — Issues: {list} — No overlap
- Track B: {description} — Issues: {list} — ⚠️ Overlaps with Track A on {files}

## Feature-branch trees (both trackers)

{For each feature node: its feature branch `ai-implement/feature/<key>`, the child issues that PR into it,
and the parent's deferred closing work. Grouped children form a track whose merges target the feature
branch, not base. The tree's terminal node is the top-of-tree `feature → base` PR — the human gate, merged
last, never auto-merged. Every issue in a tree is released at filing; its waves show the order the
blocking relations enforce. Omit this section only when there are no feature nodes (either tracker).}

## Migration Sequence

{Ordered list of issues with SQL migrations — the architect must apply these (or auto-applied per project policy)}

## High-Risk Items

{Held issues, each with the condition that holds it and the fix}

## Blast Radius Map

{Which issues overlap on which files, each marked verified or estimated}

## Estimated Timeline

Pipeline turnaround varies by queue depth and issue complexity — from minutes to a few hours per issue. Use actual recent performance as the calibration, not a fixed estimate. Flag the critical path length in issue count rather than hours.

- Wave 1 issue count: {N}
- Critical path length: {N issues} (minimum waves to complete)
- Full push issue count: {N}
```

### Phase 5: Apply Changes

The manifest is an analysis. Nothing is filed, edited, or released before the user approves it.

After the user approves the manifest:

**If pre-filing (bd-build-up hasn't filed yet):**
- Update the in-session plan with hardened descriptions and optimized sequencing
- Re-resolve `{{IMPLEMENT_LABEL}}` per `../bd-shared/pickup-label.md` before handing back.
- Hand back to bd-build-up Phase 3 for filing, which releases per `../bd-shared/pipeline.md` § Wave release

**If post-filing (issues already in tracker):**
- Update the issue descriptions in the tracker with the hardened versions
- Change only the description. Keep the existing labels, state, assignee, and estimate
- A description edit after the orchestrator planned the issue does not change its acceptance bar (`../bd-shared/issue-body.md` body rule 5)
- Release any issue that the release rule says should already carry the pickup signal. Leave standalone wave 2+ held until its blockers land, so their lessons reach its body

---

## Mode 2: Mid-Push (Risk Scan)

This mode is usually invoked from bd-super-build-down, when merge order is a real question. Run standalone when the user wants a risk scan without being in a bd-build-down session. It is read-only.

### Phase 1: Current State Assessment

Pull the state of everything in flight:

- **Open PRs** — for each: base branch, mergeable state, check status, and changed paths
- **Issues the pipeline is working** — in `In Progress`, or carrying the `AI-Working` label
- **Open issues with `{{IMPLEMENT_LABEL}}`** (excluding `AI-Planning`, `AI-Working`, `Ready for Review`) — queued but not yet picked up; includes labeled issues in any open state

### Phase 2: Architectural Risk Scan

**2a. Convention risk in the queue**

For each queued issue, from its body and the files it will touch:

- Does it name specific paths in the existing structure, or is it vague enough that the agent might invent a new route tree?
- Does it give the security/RLS context for tenant-scoped work?
- Does it name the canonical storage layer for file uploads?

Flag issues likely to fail before they are picked up.

**2b. Merge conflicts**

- Which pairs of open PRs change the same paths?
- Which PR should merge first to keep the total conflict work lowest?

Record the pair and the order. Write the conflict comment when the conflict appears, with the real conflict in hand.

**2c. Migration collisions**

- Are multiple open PRs adding SQL migrations?
- Which should merge first? (Simpler and additive before destructive, typically.)
- The second PR then needs `git merge <base branch>`: its base is the feature branch for a grouped child, else the **Default Branch**, never assumed `main`.

**2d. Dependency gaps**

- Is any in-progress issue working on something that depends on an unmerged PR?
- Is any queued issue about to be picked up before its dependency lands? Check that a native blocking relation holds it; the body's `Blocked by:` line alone does not.

**2e. Codebase drift**

- PRs that modify the same area — a later PR may be working against a stale view of the Default Branch.
- Flag any PR open for more than 3 days. It is more and more likely to need a rebase.

### Phase 3: Risk Report

```
# Mid-Push Risk Report
As of: {date/time}

## Immediate Actions Needed

(Things that should be done now, in priority order. "Immediate" means: an action that, if delayed, will cause rework or damage. Examples: a queued issue whose blocker has no native blocking relation; a merge order that must be enforced today to avoid conflicts compounding.)

## Predicted Conflicts

| PR A | PR B | Conflicting Files | Recommended Order |

## Migration Risks

(Migration ordering issues across open PRs — flag for the architect, with raw SQL)

## Convention Risks

(PRs or queued issues likely to fail on a known failure mode — Mode 1 Phase 3a, the KG recon, the repo's `CLAUDE.md`)

## Safe to Send Next

(Queued issues with no dependency or conflict risk — ready for agent pickup)

## Hold

(Issues to keep without the pickup signal, with reason)
```

---

## Conventions

### Tracker

Tracker reads and writes follow `../bd-shared/trackers/{{TRACKER}}.md`: § MCP & discovery for the calls, § Dependencies for blocking links and their direction, § Pickup trigger and § Wave staging for release. Two facts this skill leans on:

- **The native blocking relation holds dispatch.** The orchestrator does not pick up an issue until each blocker is Done, Canceled, or Duplicate (on Jira, done or `AI-Implement Status` = `Merged`). The body's `Blocked by:` line holds nothing.
- **Hardening changes the description only.** On Linear a label array replaces the full list, so a careless update drops labels. Keep labels, state, assignee, and estimate as they are.

On Jira this skill's steps are projected from the adapter; the full adaptation is tracked in AII-149. The human-set values of `AI-Implement Status` are `Ready`, `Plan Approved` (only when `autoApprovePlans` is `false` in the mapping), or unset (held). `Planning`, `Implementing`, and `PR Ready` are orchestrator-owned: setting one by hand hides the issue from pickup, so it never runs.

### Filing states (aligned with bd-build-up)

Follow `../bd-shared/pipeline.md` § Wave release and the active tracker adapter's **Wave staging** section. Exception: the user says "stage only, don't start" → file everything without the pickup signal.

---

## What does not bend

1. **bd-summit-push analyzes; the user decides.** It does not file, edit, or release anything before the user approves the manifest.
2. **Each issue is ready or held.** A held issue is fixed or split before the agent sees it.
3. **Migrations serialize.** Two migrations that touch the same tables are not independent.
4. **Release per the wave rule.** A feature-branch tree goes out whole at filing; a standalone chain goes out one wave at a time.
5. **Pipeline timing is measured, not assumed.** Use recent actual performance, not a fixed hours-per-issue estimate.
