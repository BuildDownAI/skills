---
name: bd-build-down
description: "Run a bd-build-down session — drive open PRs to merge. Trigger this skill when the user says 'bd-build-down', 'let's do a bd-build-down', 'drive PRs to merge', 'PR triage', or asks to review and merge open pull requests. A bd-build-down is an active sprint-closure session — survey the issue tracker and open GitHub PRs, assess each one against its gap analysis, drive gaps to resolution autonomously via PR comments to the AI coding agent, merge clean PRs, file minimal new tracker issues only when blockers are discovered, and leave the board cleaner than it started. This skill assumes a workflow with an issue tracker (e.g., Linear MCP), GitHub MCP, browser automation MCP for preview testing, and an AI coding agent that opens PRs in response to issues."
metadata:
  suite: builddown
  client: any
  requires: [tracker, github]
---

# Build-Down Skill

A bd-build-down drives open PRs to merge. Mission: fewer open PRs, a cleaner tracker, no blocker left undocumented, and no gap left unfixed when it could be fixed in-session.

**Guiding principle — drive to standard.** If a gap is visible and a coding-agent comment can fix it in the existing PR, post the comment now. Don't defer real work to "future bd-build-up" or "follow-up issue" when the fix is one comment away. The park-and-trash rule: if we're walking past it and can pick it up, we pick it up.

**Autonomy default.** This skill acts and reports. Post coding-agent comments, merge clean PRs, post learnings comments on the issues, and move issues between states without asking. Do not stop after the survey to ask whether to go on, and do not ask before a merge that meets the criteria in Phase 4. The stops that stay are decisions that belong to a person: a pattern break (§2d), the plan for a fix in a feature-branch tree (Phase 5), and the top-of-tree PR (§2i). A question about a fact that the tracker, the PR, and the code cannot answer is also right to ask.

**What is scarce.** A gap-fill round costs the pipeline about 20 minutes and $3–7, and a PR gets three of them (Phase 3 **Round cap**). The user's attention is the other limit. This session's reading is cheap next to both. So read enough to make each agent comment complete and each escalation worth the interruption. Do not hurry a merge decision to save a read. For throughput on many routine PRs, use `bd-super-build-down`.

**Done when.** Every open PR in scope is merged, closed, or waiting on a named thing: an agent run, a person's decision, or a blocker. Every gap is fixed, filed, or logged. Each merged issue and each driven parent carries its learnings comment (Phase 6). The user has the roll-up in chat, with each waiting PR and what it waits for.

---

## Configuration

This skill assumes some setup the user has wired up. Names of services and roles vary — substitute as needed.

- `{{TRACKER}}` — the issue tracker for this bd-build-down: `linear` or `jira`. Determines which `trackers/{{TRACKER}}.md` adapter the core follows for all tracker-touching steps.
- `{{REPO}}` — the GitHub repo, owner/name format.
- `{{PREVIEW_HOST}}` — the preview deploy URL pattern, typically `pr-{N}-{app}.{provider}.dev` or similar.
- `{{AGENT_MENTION}}` — how the AI coding agent listens for follow-up requests on PRs (e.g., `@claude`, `@copilot`, an explicit command). The skill uses `@agent` as a placeholder — substitute the real mention.
- `{{ARCHITECT_NAME}}` — the human who owns risky changes (migrations, auth, infrastructure). Optional — single-operator setups skip the routing rules.
- `{{IMPLEMENT_LABEL}}` — the label on issues that triggers the AI coding agent pipeline (e.g., `ai-implement`, `agent-build`). Resolved at session start per `../bd-shared/pickup-label.md`.
- `{{BUILD_CMD}}` — the verification command for type-checked code (e.g., `next build`, `tsc --noEmit`, `cargo check`).

The skill is written assuming an AI coding agent that opens PRs in response to labeled issues and posts a gap-analysis comment when the PR is ready for review. The pattern works with any agent that does this — the workflow is the contract, not the specific tool.

---

## Environment and Pipeline Context

### Reach

Use the tools this session has. Tracker and GitHub access are required, and session start checks them. A step that needs more than this session has (a local checkout to read or resolve a conflict by hand, a shell to run a command, a browser to try a preview) goes through `bd-belay-on`, which first looks for a way to do it in this session. An unattended run puts such a step in its escalation batch instead.

### Tracker Selection

Pick the active tracker at session start and load its adapter:

- Take `{{TRACKER}}` from `tracker.kind` in the binding that `../bd-shared/session-start.md` resolved (`linear` or `jira`).
- Read `trackers/{{TRACKER}}.md`. Every tracker-touching step below (issue scan, pickup trigger, post-merge completion, unblock, follow-up filing) follows that adapter's matching `## ` section.

### The AI coding agent pipeline (running system, not manual workflow)

The pipeline runs continuously. Pipeline state is never a surprise.

- When an issue carries the pickup signal (per the active adapter's **Pickup trigger** section) → the agent picks it up within minutes
- Agent moves the issue to a working state and opens a PR against a branch named for the issue (exact states per the active adapter's **Issue scan & states** section)
- When the PR is ready, agent marks the issue ready for triage and posts a gap analysis comment (structure below)
- A working state is expected, not alarming. A ready-for-triage state means work is ready for review.

If an issue you expected to act on is already in a working or ready-for-triage state, the pipeline beat you to it. Read the PR, don't re-file the work.

### The gap analysis document

Every PR opened by the AI coding agent should include a gap analysis comment with three sections (or equivalent — adapt to the agent in use):

- **✅ Implemented** — what the agent claims works
- **⚠️ Gaps / Partial Implementation** — where the agent fell short or punted
- **🔧 Manual Steps Required** — things the agent physically can't do (one-time infra setup, secret configuration, manual deploys)

This document is the implementer's own report, and it is the map for triage: it says where to look. The merge decision still rests on the diff (§2c).

If the agent in use doesn't produce a structured gap analysis, build the equivalent assessment from the PR description and diff before triaging.

---

## Phase 1: Orient

**Session start.** Run `../bd-shared/session-start.md` to resolve the orchestrator connector prefix, binding, and tracker connector; its printed lines open the reply. `{{IMPLEMENT_LABEL}}` is `pickupLabel` from the binding (`../bd-shared/pickup-label.md` rule 1). Print the resolved label and its source before proceeding.

**Release planned work first.** If the session is pointed at a parent issue or a set of issues that carry no `{{IMPLEMENT_LABEL}}` yet, release them before you scan: until they start, there is no PR to drive. Follow `../bd-shared/pipeline.md` § Wave release and the active adapter's **Pickup trigger** section. For a parent with sub-issues, label the parent first, then every child — a child labelled before its parent cuts its PR from the repo base branch. For standalone issues, release only those whose blockers are Done. Do not release an issue the user said to hold, or an issue routed to the architect. Print one line that names the issues you released.

**Survey.** Pull current state before assessing anything, from the tracker and from GitHub in parallel.

From the tracker: the working state, the ready-for-triage state, and the pickup queue, per the active adapter's **Issue scan & states** section.

From GitHub, for each open PR on `{{REPO}}`:

- the linked issue (from the branch name or the PR title) and its acceptance criteria
- the gap analysis comment (✅ / ⚠️ / 🔧 sections)
- the CI check status (passing/failing/pending)
- the mergeable state (clean/conflicted/behind)
- the base branch: the repo base, or a grouping branch (§2i)
- the changed paths
- any migration, with its filename and contents

**Present the orientation table:**

```
PR # | Issue | Gap Count | Checks | Conflicts | Migration | Files | Age
```

Mark any PR more than 5 days old. It may have drifted from its issue or its base; §2d item 6 says what to check.

### KG recon (if a KG is bound)

Before triaging gaps, consult the project's knowledge graph for prior learnings and decisions about the work — derive queries per PR being triaged (or for the session's PR set), not just a single PR. Follow `../bd-shared/kg-recon.md`: derive 1–3 queries per PR from **its linked issue key + title + the gap topics from its gap-analysis**, call **only** `mcp__<prefix>__<kg.searchTool>` (the resolved hybrid-search tool from `../bd-shared/kg-recon.md`, where `<prefix>` and `<kg.searchTool>` come from session-start), surface the top relevant hits and cite any that change a gap decision, and note KG staleness.
Advisory and non-blocking. If the project has no KG bound, skip this step silently.

---

## Phase 2: Gap-Analysis-Driven Triage

For each PR, settle its gaps before its merge decision.

### 2a. Process ⚠️ Gaps / Partial Implementation

Classify each gap item. Never drop a gap silently: fix it, file it, or log it.

**Agent-fixable (the default — act).** The gap is a code-level fix (add a function, wire up a reporting call, add a test). Its scope is contained to the existing PR's files. It needs no product decision, because the acceptance criteria or the gap text says what to build. It is not on the pattern-break list (§2d).

**Action:** Post an agent comment that specifies the fix (Phase 3). Post without asking.

**Out of scope (file a follow-up issue).** The gap describes work the original issue didn't require, a net-new feature the agent surfaced as "would be nice", or something that needs a product decision.

**Action:** Create a new tracker issue. If the fix is well-scoped and should be worked on soon: pickup-ready (per the active adapter's **Follow-up filing** section), full context in the body. If it needs planning or discussion: parked, with a note about why it was deferred.

**Acceptable as-is (log only).** The gap is cosmetic, describes an edge case outside the acceptance criteria, or is explicitly scoped out by the issue body.

**Action:** Note it in the issue's build-down learnings comment. Do not act.

**A surfaceless flag is never acceptable as-is.** A gap that describes a feature flag or env var with no admin surface (the operator must run `fly secrets set` or redeploy to change it) is never acceptable as-is, however cosmetic it looks. Classify it as:
- **Agent-fixable** — when the relevant admin page already exists in the codebase (add the toggle there, store the value in settings, use the env var only as seed on first boot).
- **Out of scope (file follow-up issue)** — when no suitable admin page exists yet; the follow-up issue must name the page, control, and storage in its `Setting surface:` field.

An issue body that lacks `Setting surface:` because it was filed before BDS-53 landed is treated the same way — not as a parsing failure, but as a surfaceless-flag gap if the issue introduces a flag or env var.

### 2b. Process 🔧 Manual Steps Required

Manual steps are by nature not agent-fixable — the agent surfaces them because a human needs to do them (one-time infra setup, secret configuration, dashboard changes).

- Do not treat manual steps as merge blockers — the code can merge and deploy; the manual step happens in parallel or after
- Record every manual step in the issue's build-down learnings comment under `## Manual steps`, with its owner
- If the manual step is something the user would want visibility on before merge (e.g., a secret that must exist before the first cron run), flag it in the pre-merge summary

### 2c. Verify ✅ Implemented claims

The agent's self-report is usually accurate but not always. Read the diff as far as the merge decision needs. Always check a claim against the diff when it touches:

- Acceptance criteria from the tracker issue body
- Security (auth, row-level security, credential handling)
- Data integrity (migrations, schema, deletion logic)
- Anything the user flagged in the original issue as load-bearing

Cosmetic items, logging additions, and minor helper functions stand on the report unless something looks off. When behaviour cannot be judged from the diff, test the preview: a quick inline check, or `bd-smoke-jumper` for a deeper one.

If a claim doesn't hold:

- Post an agent comment requesting the correction (autonomous)
- Note the discrepancy in the issue's build-down learnings comment — patterns of over-claiming are pipeline signal worth tracking

### 2d. Pattern-break escalation list

Escalate to the user (ask before acting) when any of these applies:

1. **Gap requires a product decision** — "should we show X or Y?" — the user decides
2. **Agent has already failed on this specific gap** in this PR (one prior attempt in the comment history)
3. **Any SQL migration** — additive, data-only, or destructive. The architect (if defined) owns migration application. A feature-branch (child-PR) base does not waive this — the migration still rolls up to the real database (§2i).
4. **Touches auth, row-level security, security middleware, or auth provider config** — never autonomous. A feature-branch (child-PR) base does not waive this — the change still rolls up to real users (§2i).
5. **Fix would reach the size threshold in `../bd-shared/issue-shape.md`, or cross PR boundaries**
6. **PR is >5 days old and its context has shifted.** Check first: is the base ahead in the files the PR changes, did the issue body or its acceptance bar change after the PR opened, did another merged PR do part of the work? Escalate when any answer is yes. When every answer is no, drive the PR as normal. (Advisory for child PRs — §2i.)
7. **Child diff writes data a merge gate or review gate reads** — e.g., writing to a findings ledger, an approval mark, or a merge verdict. Treat as a scope change and escalate before the child merges, unless the issue body names that write.

Put each escalation to the user as one decision, per `../bd-shared/ste.md` § Decision style:

```
Escalation: PR #{N} — {title}

Pattern break: {which rule triggered}
Gap/issue: {description}
My recommendation: {what I'd do if autonomous}
Options: {merge now / agent comment with {draft} / file issue / hold / close}
```

### 2e. Migration handling (always escalated)

For any PR with a SQL migration:

1. Read the migration file(s) and summarize what they do
2. Classify:
   - 🟢 **Additive** — new columns/tables with defaults, indexes, backfill
   - 🟡 **Data-only** — UPDATE/INSERT, no schema change
   - 🔴 **Destructive** — DROP, RENAME, NOT NULL without default, constraint changes
3. Check if any other open PR touches the same tables — flag collision risk
4. Include the raw SQL in the escalation so the architect can review directly
5. Record the migration and its urgency under `## Manual steps` in the issue's build-down learnings comment

Do not merge a PR with a migration without this escalation, even when everything else is clean. The architect decides when a migration runs: code that deploys before its migration is applied is what breaks a production page. In a single-operator setup, show the migration to the user before the merge.

### 2f. Merge conflict handling

When a PR has a conflict:

**If the conflict is clear-cut (autonomous agent comment):**
- Both branches added imports → keep both
- Both branches added config entries → keep both
- Independent additions to the same file with no functional overlap

Post an agent comment (Phase 3 template) instructing `git merge <the PR's base branch>` — the branch the PR actually targets: a feature branch for a grouped child PR (§2i), otherwise the repo's **Default Branch** (resolve to the real ref; never assume `main` — it may be `testing`, `develop`, etc.) — and keeping both sets of changes. Do not merge until the agent resolves and re-verifies.

**If the conflict involves business logic (escalate):**
- Both branches modified the same function differently
- Conflict in a migration file
- Conflict in auth/security code
- Changes that would behave differently based on resolution choice

Escalate per §2d with the conflict details and a resolution recommendation.

### 2g. Mock data awareness

PRs that show "No data" or "Not found" errors in preview usually indicate mock data gaps in the seed/fixture layer, not code defects. Check the issue's acceptance criteria:

- If real data wiring was required → agent comment to wire it
- If empty state is acceptable → note it in the issue's build-down learnings comment, don't block merge

### 2h. Merge-sequencing analysis

Before merging anything, compare the changed paths of the open PRs. Diff each PR against its **real base** — a feature branch `ai-implement/feature/<key>` for a grouped child PR (§2i), otherwise the **Default Branch**, which is not necessarily `main`.

If any two open PRs touch the same file:
- Flag in the triage table: "⚠️ Overlaps with PR #X on `{file}`"
- Choose the merge order (smaller/simpler first, or backend before frontend if there's a dependency)
- Never merge overlapping PRs simultaneously. Merge one, then re-check the other
- Write the conflict comment for the second PR when the conflict appears, with the real conflict in hand (Phase 3)

Default merge order (when no overlap or dependency dictates):

1. Smallest clean PRs first (fastest to verify, smallest blast radius)
2. Backend before frontend (when frontend depends on backend API)
3. PRs that unblock the most downstream work (check the blocking relations on tracker issues)
4. Oldest among equals (don't let PRs go stale)

### 2i. Feature-branch grouping (both trackers)

When AI-Implement parent/child **feature-branch grouping** is in play, not every PR targets the repo base branch. See `../bd-shared/feature-branch-grouping.md` for the full model. What changes for triage:

**Per-child rigor (process layer atop BDS-26's recognition layer).** A grouped tree — feature *or* multi-issue — is **N first-class PRs, not one unit.** Each child PR gets the same full build-down treatment as a standalone PR: read the gap analysis, classify its gaps, verify (bd-smoke-jumper where behaviour needs a test), drive agent gap-fills to resolution, apply the same merge criteria — before it merges into the group branch. The sandbox changes only where the change lands, not the standard it must meet.

- **Two grouping modes, one recognition rule.** A grouped base branch is `ai-implement/<mode>/<key>` — `<mode>` is `feature` (default) or `multi-issue` (the parent's description carries a `# ai-implement.yml` block with `feature_branch.mode: multi-issue`). **The mode changes only the branch path segment** — treat `ai-implement/multi-issue/<key>` exactly like `ai-implement/feature/<key>` for every rule below. The top-of-tree PR body lists the grouped child issues under **`Grouped issues:`** — use it to confirm every child landed. (If a roll-up PR lacks the line — older PR / hand-opened — confirm child landing against the tracker's parent/child hierarchy instead.)
- **Recognize the PR class by base branch + title:**
  - **Child PR** — base is a feature branch `ai-implement/feature/<key>` (not the repo base). It lands in a **contained sandbox**, not the Default Branch — so merge it *more* readily than a normal PR (see "Sandbox posture" below), with *all conflict and diff operations using that feature branch as base, not the Default Branch* (see §2f, §2h).
  - **Top-of-tree PR** — title `[ai-implement] Feature branch ready for review`, head `ai-implement/feature/<key>` → repo base. This is the **human-review gate for the whole integrated feature.** Review the feature branch as a unit; merge it **last**, after every child has landed (see Phase 4 merge criteria).
- **Sandbox posture for child PRs — lower the merge bar, keep the load-bearing gates.** The child PR's blast radius is the feature branch; the whole feature still gets the top-of-tree human gate. So:
  - **Still drive gaps to standard** — post the `@agent` comment for every fixable ⚠️ gap, same as always.
  - **Lower the *merge-blocking* bar.** A clean child PR with only a residual *non-load-bearing* gap (cosmetic, edge case, polish) can merge now — **file the residual as a new child issue under the same feature node**, pickup-ready per the active adapter's **Follow-up filing** section, so it runs before roll-up. A residual filed without the pickup signal holds the tree until someone releases or closes it (cascade notes below). Don't hold a contained PR for polish.
  - **Relax merge-sequencing, file-overlap, and staleness** — overlap between two child PRs resolves inside the feature branch; §2h ordering and the >5-day check are advisory here, not blocking.
  - **Auth and migrations escalate on a child PR too (§2d, §2e).** Grouping changes *where* the change lands, not *whether* a person reviews it. The migration rolls up to the real database and the auth change to real users, and the top-of-tree PR is one human look at a multi-issue diff, not a migration review. The base branch has no bearing on that decision.
- **Internal roll-ups are not PRs.** AI-Implement merges a completed child feature branch into its parent's branch with a direct `git merge` (commit `[ai-implement] Automated feature-branch roll-up`).
  Don't look for a roll-up PR and don't create one.
- **A roll-up can conflict silently.** Symptom: a child issue is Done but its work is missing from the parent feature branch (or the parent's closing-work PR is missing expected child changes). That's a **roll-up conflict** needing a manual `git merge` of the child feature branch into the parent — surface it as a manual step (Phase 5), don't `@agent` it.
- **Merge order is bottom-up:** leaf child PRs → parent's closing-work PR → (internal roll-ups happen automatically) → top-of-tree PR last.
- **Completion checkpoint — once all children land.** When every child has merged and the top-of-tree PR (`ai-implement/<mode>/<key> → base`) is open + green, the tree is at its gate. Before anything else:
  1. **Post the `# ai-implement-build-down-learnings` capstone on the umbrella/parent issue.** The grouped-tree gate is a build-down session close for that tree, so the capstone is due here, as at the end of any session (Phase 6).
  2. **Run one integrated review of the feature branch** (`base...feature`). Check writer→reader pairs across files — the cross-file issues per-child review cannot see. After one clean full review, record the reviewed SHA; review only the delta since that SHA on subsequent reviews.
  3. **Tell the user the tree is complete, in one line, and surface the top-of-tree PR.** Wait for explicit confirmation before merging it or handing off. This is the human gate.
- **Autonomous driving lives in `bd-super-build-down`.** Driving a grouped tree to its gate in an unattended loop (poll → verify → merge each child → completion checkpoint) belongs to `bd-super-build-down`. `bd-build-down` is fully compatible — it carries all the per-child rigor, completion checkpoint, and capstone above — but for the autonomous driving loop, invoke `bd-super-build-down` rather than recreating it here.

**Staging a tree for dispatch.** Create the parent unlabelled, create every child with its `blockedBy` relations, then label the parent and every child in one pass, parent first (`../bd-shared/pipeline.md` § Wave release and § Designation order). If you find child PRs already based on the repo base branch, tear them down (close PR + delete branch), fix labels in that order, and re-release — retargeting after the fact is error-prone.

**Cascade operational knowledge (from live grouped-tree campaigns):**

- **Auto-merge is a separate opt-in.** Auto-merging child PRs into the feature branch is a per-project setting, off by default (`list_projects` reports it as `autoMerge`), and only ever merges PRs whose base is a grouping branch — never the repo base (top-of-tree stays human-reviewed). It merges only a child whose run left the approval mark. Verify it's on before promising a hands-off run.
- **With Auto-merge on, a conflicting child PR heals itself — don't jump on it.** When parallel siblings overlap, the second-merging child goes conflicting; the auto-merge pass dispatches a conflict-resolution run (at most 2) and the PR then auto-merges. It does so only for a child it would merge: on a project that is not paused, a non-draft PR whose title starts with its issue key, whose run left the approval mark (`get_issue_dispatch_status` for its issue shows `mergeVerdict.verdict` = `approved` with `prUrl` naming this PR), with no blocking finding on its head, and, under the `claude-code-review-repository-fix` review process (`list_projects` → `reviewProcess`), a review check that passed on its current head. `resolution in flight` in logs is normal working state. Escalate only on cap exhaustion ("leaving for a human"). **With Auto-merge off**, or for a child the pass holds, no resolution run comes: post the merge-conflict comment (Phase 3) or resolve it by hand. Issues whose bodies declare a machine-readable `## Files` section get *serialized at dispatch* on overlap (`file-overlap` deferral) and rarely need recovery at all.
- **An open child without the pickup signal holds the tree.** Once the labeled children are done, the parent's closing work and the roll-up wait while any child without the signal is open, and the poll's only sign is a log line (`../bd-shared/feature-branch-grouping.md` §3). Before filing anything under a grouping parent, ask whether the tree needs it: file work the tree does not need as a separate issue, and release or close every child before the roll-up.
- **Merge or close roll-up PRs promptly.** Current orchestrators hold a parent whose top-of-tree PR is open; older versions re-dispatch it into no-op churn. Either way an open roll-up parks the tree.
- **Re-dispatching a torn-down issue needs the orchestrator's dispatch-dedup cleared too.** The dedup record (keyed by issue ID) survives tracker-side teardown, so a re-labeled issue is counted as "needing planning" every poll but silently never dispatches. Fix: clear the dedup entry with the orchestrator's `clear_dispatch_dedup` tool (admin role), passing the tracker's issue id rather than its identifier (`get_issue_dispatch_status` shows it as `dedupEntry.issue_id`), or replace the issue with a fresh one (new ID = no dedup history) — repoint `blockedBy` onto the new issue *before* canceling the old so dependents are never transiently unblocked. Symptom: `Found N needing planning` repeating across polls with no run starting.

(Applies on **both** trackers — Linear via {{IMPLEMENT_LABEL}}, Jira via a non-empty `AI-Implement Status` + matching `AI-Implement Repo` field; "terminal" = Linear Done/Cancelled or Jira `statusCategory` = done or `AI-Implement Status` = `Merged`. See `../bd-shared/feature-branch-grouping.md`.)

---

## Phase 3: Agent Comment Templates and Posting

An agent comment is a dispatch: it starts a run, and the agent reads it cold. Declare the gap and the outcome it must reach. Do not script the edit (`../bd-shared/issue-body.md` § Declare the surface).

### Template: single gap fix

```
@agent follow-up from gap analysis:

**Gap:** {quote the gap analysis bullet verbatim}

**Required outcome:** {what must be true after the fix — the behaviour, and the files it lives in}

**Verification:**
- {specific behavioral check}
- `{{BUILD_CMD}}` passes

This should be a scoped change within this PR — no need to open a new branch.
```

### Template: merge conflict

> Resolve `<base branch>` below to the PR's real base before posting: a feature branch `ai-implement/feature/<key>` for a grouped **child PR** (§2i), otherwise the repo's **Default Branch** — **not** necessarily `main`.

```
@agent There is a merge conflict in `{file path}`. Please resolve by running `git merge <base branch>` and keeping both sets of changes:

- **From this branch ({ISSUE-ID}):** {what this branch added — be specific about functions, components, logic}
- **From the base branch ({OTHER-ID}):** {what the base branch added that conflicts}

These changes are complementary — {one sentence on why both should coexist}. Do not discard either set.

After resolving, verify: {one or two specific behavioral checks}, and `{{BUILD_CMD}}` passes.
```

### Template: multi-conflict

For PRs with multiple conflicts, use labeled sections (Conflict 1, Conflict 2, etc.) with specific resolution instructions for each. Be precise about function signatures and return types when both branches modify the same function.

### Resolving issue ID placeholders

Before posting, resolve every `{ISSUE-ID}` placeholder to the real issue ID:

- This PR's issue: from the PR title or branch name
- The base-side conflicting issue (whatever already landed on the PR's base): find the recently merged PR that touched the same file, and read its linked issue

If resolution is unclear, ask the user — don't leave literal `{ISSUE-ID}` in a posted comment.

### Trigger readiness gate (before every coding-agent comment)

The order of this gate matters: a comment posted into a running cycle is lost or races the run. Before posting, capture the PR's current head SHA and the configured agent or pipeline state, then apply this gate:

1. **Wait for PR registration.** For AI-Implement, do not post `/ai-implement` while the implementation run exists but the PR association or final gap-analysis/ready signal is not yet visible.
2. **Wait for the active cycle to finish.** Do not post while implementation, post-push review, review-fix, or gap analysis for that PR is queued or running.
3. **Require current-head terminal evidence.** Confirm that no agent run or relevant check is active and that the configured pipeline reports review/gap analysis complete or ready for follow-up on the captured head SHA.
4. **Restart on head changes.** If the PR head SHA changes while waiting, discard the prior observation and repeat the gate for the new head.
5. **Post once.** Post the resolved instruction once. The comment on the PR is the record of the head SHA and the posting time.

For agents other than AI-Implement, map the same gate to that agent's ready and terminal signals. If the state is not observable, wait for an explicit ready-for-triage or completed gap-analysis signal instead of guessing.

If AI-Implement replies that it has no record of the PR (or an equivalent registration error), classify the response as a registration race: retain the original instruction, wait through this gate on the current head, and repost the same instruction once. Do not file a replacement implementation issue and do not drop the requested fix.

The trigger is accepted only when the configured agent acknowledges or queues it for the current head without an immediate registration error.

### Round cap

**At most three gap-fill rounds per PR.** Count every `@agent` comment that dispatches a fix run, conflict resolutions excluded. After the third, the PR merges if CI is green and no open finding changes a retry decision, a credential or authorization posture, or data integrity — and every remaining finding goes into **one** follow-up issue, filed pickup-ready. Doc wording, test hygiene, naming, and consistency nits are never merge blockers past round three.

The orchestrator keeps a separate limit: four automatic gap-fill runs per PR in a rolling 24 hours (the project's `prDispatchBudget`). At that limit it parks the issue and posts one notice on the PR and the issue. A `{{AGENT_MENTION}}` comment from a person still dispatches, and it counts toward the limit. The three-round cap is lower so that this session stops and files the follow-up before the orchestrator parks the issue.

Why: two thorough reviewers re-review every delta, and on a PR with an under-specified contract each fix produces the next finding indefinitely. Observed: a 3-file push-retry PR took five rounds, all inside one first-match regex table; a 9-file comment-rendering PR took eight, all on a two-producer comment contract nobody had written down. The rounds cost ~20 minutes and $3–7 each and stopped finding anything a follow-up could not hold.

**Never append residuals to an in-flight issue.** A finding from PR A that belongs in PR B's files goes into a new follow-up issue, not into B's body. Bolting three PRs' residuals onto one open issue turned an 11-file issue into 22 files and ten rounds — the wide-and-deep shape the build-up rubric exists to prevent, recreated during build-down.

**Split signal at round one.** If the first review's blocking findings sit mostly at seams between a new module and its consumers, the PR is over-shaped. Do not drive it. First file the module / wiring / contract issues per `../bd-shared/issue-shape.md`, and name the old branch in each as reference. Then close the PR. The linter would have flagged it before filing; the first review is the last cheap moment to act on it.

Closing an implementation PR without a merge ends its issue: the orchestrator moves the issue to Canceled on Linear, or sets Implementation Failed on Jira, and posts a comment that says so.
That is the wanted result for a split, because the new issues carry the work. It is the wrong tool for a retry. To run the same issue again on the same PR, comment `{{AGENT_MENTION}}`.
The orchestrator leaves the issue alone when the closed PR is a roll-up, when the issue is a grouping parent, or when the issue has another open or merged PR or a run in flight.

### Posting rules

- **Never wrap the agent mention in backticks** — markdown rendering can prevent the agent from recognizing it
- **Always instruct `git merge <base branch>` explicitly** for conflict resolution — many coding agents default to forward-port, which leaves conflicts visible on GitHub
- **Include the build command as verification** for any typed-code change
- **Post autonomously** for agent-fixable gaps and clear-cut conflicts

### After posting

- Verify that the configured agent accepted or queued the trigger for the recorded head (for example, a reaction, status comment, job, or check). If it reports that the PR is unknown, execute the registration-race recovery in the trigger readiness gate.
- Do not merge the PR yet — wait for the agent to resolve, then the PR re-enters triage when CI goes green

---

## Phase 4: Merge Execution

### Merge criteria (autonomous)

A PR is clean to merge when all of these are true:

- All ⚠️ Gaps are resolved (fixed, filed as follow-ups, or acknowledged as out of scope) — on a **child PR** (§2i), a residual non-load-bearing gap filed as a new child issue counts as resolved
- CI checks are passing (or a known transient infra failure is the only failure)
- It has no merge conflicts (advisory for **child PRs** — they resolve inside the feature branch, §2i)
- It has no SQL migrations (those escalate per §2e — on every PR class, child PRs included)
- It has no auth/security changes (those escalate per §2d — on every PR class, child PRs included)
- The ✅ Implemented claims that §2c checks hold up
- It is not the **top-of-tree `feature → base` PR** — that one is a human-review gate (§2i); surface it, review the integrated feature, and merge it explicitly last, never as a routine auto-merge

Merge with squash as the default method, unless the repo says otherwise. After merging:

- Confirm the PR shows as merged
- Complete the linked issue per the active adapter's **Post-merge completion** section.
- **Post the issue's build-down learnings comment** (placement rule, `../bd-shared/learnings-comments.md`): a `# ai-implement-build-down-learnings` comment on the merged issue with the merge-time findings — smoke fixes, review-iteration causes, what landing surfaced. Mirror any learnings-worthy smoke/review finding from the PR thread into it: the KG ingests issue comments but never PR comment threads, so the PR copy alone is invisible to the graph. An uneventful merge gets one short outcome line, not silence.
- Re-resolve `{{IMPLEMENT_LABEL}}` per `../bd-shared/pickup-label.md` before assigning the label to unblocked issues.
- Release any issues the merge unblocks, per the active adapter's **Unblock dependents** section.

### Post-merge sweep

After each merge, re-evaluate the remaining open PRs:

- Do any now have conflicts against the now-updated base branch?
- If so, post the agent conflict comment for each (Phase 3)

### Transient infra failure handling

A timeout or infrastructure error on the preview deploy is transient, not a code issue. Re-run the deploy job; don't block merge. If three re-runs in a row fail, escalate — the infra provider may be degraded.

---

## Phase 5: Follow-up Issue Filing (when needed)

### When to file

File a new tracker issue when:

1. A gap is out of scope for the current PR but needs work soon (→ pickup-ready, per the active adapter's **Follow-up filing** section)
2. A blocker is discovered during testing that needs planning (→ parked)
3. A pattern of failures points to a root cause needing architectural attention (→ parked, route to the architect)

### Filing context matters

**Re-resolve `{{IMPLEMENT_LABEL}}` per `../bd-shared/pickup-label.md`** immediately before assigning the label to any filed issue.

The filing context determines whether the issue is pickup-ready or parked — set state and labels per the active adapter's **Follow-up filing** section:

- **Mid-session discovery, scoped fix:** pickup-ready (outside a grouped tree; inside one, see the subsection below). Full context in body. The pipeline picks it up within minutes.
- **Mid-session discovery, needs planning:** parked, note in body why it was deferred from immediate pickup.
- **Out-of-scope gap from a PR:** pickup-ready if it's a clean scoped fix, otherwise parked.
- **Architectural finding:** parked, assign to the architect, no `{{IMPLEMENT_LABEL}}`.

Default toward pickup-ready when the work is scoped and deterministic. Parked is for planning, not parking.

### Fixes found in a feature-branch tree go through build-up

A fix that a child-PR review, a roll-up review, or a cross-repo review finds in a grouped tree (§2i) is planned work.

1. Plan the fix with the bd-build-up steps before you file or write anything. Shape it per `../bd-shared/issue-shape.md`. Write the `## Files` block and body per `../bd-shared/issue-body.md`. Verify every anchor per `../bd-shared/anchor-verification.md`. Add acceptance tests at the tier the repo requires.
2. Show the plan to the user before filing. Wait for approval (bd-build-up Phase 2 "Present and iterate"). A fix that changes a contract, a migration, auth, or stored data is the user's decision.
3. File each fix as a child of the grouping parent. If the parent is Done, reopen it. Set the roll-up PR to draft until the fixes merge.
4. A fix that spans two repos is one issue per repo: the producer first, the consumer blocked by it. Paste the producer's contract files (recorded exchanges, argument schema) into the consumer issue before labelling it.
5. Do not write a fix PR by hand into the feature branch. Hand-written PRs skip the pipeline's independent review. If the user directs local work, use the local fix loop and get an independent review before merge.
6. After the fixes merge, run the roll-up review again before showing the roll-up PR for merge.
7. Put the finding and why it happened ("Learnings") in the fix issue body. Update the parent's build-down learnings comment.

### The local fix loop (work done outside the pipeline)

When a fix is implemented locally in-session instead of through the coding-agent pipeline (operator direction, pipeline unavailable, or a fix to the pipeline itself — the pattern the AII-277/278/279 round validated):

1. **File the issue first anyway** — a child under the driven parent where one exists, **without** `{{IMPLEMENT_LABEL}}` (nothing should dispatch), with the finding/learning inline in the body. Under a grouping parent, the open child holds the parent's closing work and the roll-up until step 3 closes it (§2i); a fix that is not the tree's own work is filed as a separate issue instead.
2. Implement locally (TDD; push to the PR branch under review where applicable — never to a pipeline-owned agent branch).
3. Close with a **completion comment naming the commits**, mark Done, and update the parent's canonical `# ai-implement-build-down-learnings` comment **in place** (`../bd-shared/learnings-comments.md`).

The tracker record must be indistinguishable in quality from pipeline-driven work — the KG ingests both the same way.

### What not to file

- Transient infra timeouts (retry instead)
- Mock data gaps already tracked in existing issues
- Minor visual polish not affecting functionality
- Anything that duplicates an existing open issue (check first)

### Issue body standard

Write every follow-up in the canonical template, `../bd-shared/issue-body.md`, and run its filing check before you label it. Put `surfaced from PR #N` in `## Notes`. `## Files` is required, because a follow-up without it dispatches beside any sibling that changes the same files.

---

## Phase 6: Close — the learnings go into the issue

**Do not file a session-summary issue.** A build-down never creates a tracker issue to report on itself. Every finding goes into the issue it belongs to: the merged issue's build-down learnings comment at merge time, and the capstone on the parent when a tree completes or the session closes (`../bd-shared/learnings-comments.md`). Give the user the session roll-up in chat, not in the tracker.

### Closing step — post/update the build-down learnings comment (required)

An **autonomous write** — no approval gate. For each parent/umbrella issue driven this session, post or update its `# ai-implement-build-down-learnings` comment (**one canonical comment per issue, edited in place**; exact-match marker; never reuse `# ai-implement.yml`). Distilled, not a copy of the session log. Works on Linear (`save_comment`) and Jira (`addOrEditJiraIssueComment`, as `../bd-shared/trackers/jira.md` § MCP & discovery lists it). Full convention: `../bd-shared/learnings-comments.md`.

**Record the outcome of every PR this session drove or observed**, using this taxonomy:

- **merged** — landed.
- **closed-unmerged (failure)** — PR closed without merging. A failure: record the concrete reason. Detect from the PR state you already read (GitHub `state=CLOSED` and not merged).
- **open / never-landed** — still open at session end, or planned but never PR'd.
- **superseded** — replaced by another PR/issue.

Abandonment is a valid, valuable terminal outcome — "killed because X" is a learning, not a gap.

**Scope is session-only.** Record PRs this session drove or observed. A PR closed with no build-down session running is not auto-captured here — a deliberate boundary, partially covered by the absence signal (a build-up learnings comment with no build-down sibling = never landed). Do not reconcile historical closed PRs unless asked.

**Provenance:** `**Driven by:**` = the harness + model you (the build-down agent) are running under — self-report; ask the operator once if the model is unknown. `**PRs implemented by:**` = the AI-Implement harness + model that wrote the PRs — read it from the PR body's provenance line (the orchestrator stamps `harness · model · provider` on every PR).

```
# ai-implement-build-down-learnings

**Feature:** <one line>
**Driven by:** <harness · model>           e.g. Claude Code · Opus 5.5
**PRs implemented by:** <harness · model>  the AI-Implement runner (from the PR body's `harness · model · provider` line)

## Outcome
Per PR this session drove or observed:
- PR #<n> <title> — <merged | closed-unmerged (failure) | open / never-landed | superseded>

## Deltas from plan
<what actually shipped vs. what was planned>

## Failures & gotchas
<each closed-unmerged PR with the concrete reason it failed; what bit us during landing>

## Manual steps
<each step a human must do — owner — source PR; omit the section when there are none>

## Status
<landed with these caveats | abandoned because X | superseded by Y>
```

---

## What does not bend

1. **The PR branch belongs to the AI coding agent.** Never edit a PR branch directly. Never push commits to it. All changes go through agent comments. Exception: main-branch hotfixes unrelated to any open PR.

2. **A person decides migrations, auth changes, and the top-of-tree PR.** On every PR class, child PRs included (§2d, §2e, §2i).

3. **No gap is dropped silently.** It is fixed in the PR, filed as a follow-up, or logged in the learnings comment (§2a).

4. **Three gap-fill rounds per PR.** After the third, the PR merges or its findings go into one follow-up issue (Phase 3 **Round cap**).

5. **Every session closes with a `# ai-implement-build-down-learnings` comment on each driven parent.** It is the durable record of outcome (incl. `closed-unmerged` failures), deltas, and harness/model provenance. A session that ends without it is not done. See `../bd-shared/learnings-comments.md`.

6. **Fixes in a feature-branch tree go through build-up, not direct filing.** A fix found in a child-PR, roll-up, or cross-repo review is planned work. Run the bd-build-up steps, get approval, then file.

Everything else is yours to judge: act, and report what you did.

---

## Common Failure Patterns

| Symptom | Likely cause | Resolution |
|---|---|---|
| API error after merge ("Failed to fetch...") | Migration not applied — code references a column that doesn't exist | Apply the pending migration; 🔴 escalation next session |
| "Not found" errors on linked-detail pages | Mock data IDs don't exist in DB | Not a code defect; check acceptance criteria |
| Preview deploy timeout | Transient infra | Re-run deploy job |
| GitHub still shows conflicts after agent ran | Agent forward-ported instead of merging | Post new agent comment instructing `git merge <base branch>` |
| `/ai-implement` says it has no record of the PR, or a follow-up overlaps an active review cycle | Agent trigger was posted before the PR reached current-head terminal readiness | Retain the instruction, wait through the Phase 3 trigger readiness gate, then post or repost once |
| Gap analysis flags columns that exist | Agent didn't check current schema | Cross-reference the schema source of truth |
| Merging breaks a prod page | Code deployed before migration applied | The §2e escalation exists to prevent this — the most common footgun |
| PR open >5 days with no activity | Likely stale | Run the §2d item 6 check before driving; may need rebase or close |

If a symptom doesn't clearly match a row, don't force-fit. Investigate and escalate.

---

## Conventions

**Tracker MCP patterns:** see the active adapter's **MCP & discovery**, **Pickup trigger**, and **Issue scan & states** sections.

**Label conventions (adapt names to your tracker):**
- `{{IMPLEMENT_LABEL}}` — the AI coding agent should implement this
- `AI-Planning`, `AI-Working`, `Plan-Complete`, `Ready for Review` — lifecycle labels the orchestrator writes on Linear. Do not set them by hand. `AI-Working` can stay on a Done issue, so read run state from the orchestrator, not from this label
- `backend` — API, schema, or infrastructure work
- `frontend` — UI components, pages, styling
- `full-stack` — touches both

**Routing rules (when an architect role is defined):**
- `{{ARCHITECT_NAME}}` — schema migrations, security policies, infra, complex architecture
- AI coding agent pipeline — frontend convergence, UI fixes, well-defined backend tasks
- The user — product decisions, sequencing, pattern-break escalations

For single-operator setups: treat all "architect" callouts as escalations to the user, not a separate human.

**Migration context:**
- Migration files live wherever the project keeps them; reference the canonical path
- Verify whether deploy workflows auto-run migrations or require manual application; this affects merge-safety of migration PRs
- If migrations are manual, the architect (or user) applies them via the database provider's tooling
