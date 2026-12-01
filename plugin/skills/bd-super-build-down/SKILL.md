---
name: bd-super-build-down
description: "Autonomous, lean-back bd-build-down. Trigger this skill when the user says 'bd-super-build-down', 'super bd-build-down', 'autonomous bd-build-down', 'lean-back bd-build-down', 'just land everything', 'overnight bd-build-down', or asks for a bd-build-down that runs at speed without narration. bd-super-build-down is bd-build-down's faster cousin — same autonomy defaults, same rules, but optimized for throughput: batch escalations, minimal narration, mandatory bd-smoke-jumper dispatch, session-abort triggers for unattended runs. Use when there are many PRs to process, when the user won't be watching every step, or when speed matters more than step-by-step visibility."
metadata:
  suite: builddown
  client: any
  requires: [tracker, github]
---

# Super-Build-Down Skill

bd-super-build-down is bd-build-down run at speed and scale. Same mission (fewer open PRs, cleaner board, no gaps left unfixed), same rules, same autonomy model — but tuned for throughput instead of interactive pace.

**The difference from bd-build-down.** bd-build-down is already autonomous-by-default (post agent comments, merge clean PRs, post learnings comments without asking). bd-super-build-down layers on:

1. **Batch escalations** — gather all pattern-break items and present once at the end, not inline as they appear
2. **Minimal narration** — log actions, don't explain each one; the learnings comments on the issues are the record
3. **Mandatory bd-smoke-jumper** — every mergeable PR gets smoke-tested (bd-build-down makes this optional)
4. **Session-abort triggers** — explicit conditions that halt an unattended run before it causes damage
5. **Throughput targets** — 10 PRs in under an hour is the benchmark

**When to use bd-super-build-down over bd-build-down:**
- 5+ PRs to process and most are routine
- End-of-day push or overnight session — the user won't be watching
- The user wants the board cleaned with minimal cognitive overhead
- The pipeline has been healthy recently (trust the defaults)

**When to use bd-build-down instead:**
- 1-2 PRs, interactive review is faster
- PRs are complex, interconnected, or novel
- The user wants to review each PR for product intent
- Recent pipeline issues suggest distrust of the defaults

---

## Configuration

Same as bd-build-down. The skill assumes the user has these set up:

- `{{TRACKER}}` — issue tracker. **Linear only.** This skill names Linear states and calls directly and loads no tracker adapter. On a Jira project, use `bd-build-down`, which loads `trackers/jira.md`
- `{{REPO}}` — GitHub repo, owner/name format
- `{{PREVIEW_HOST}}` — preview deploy URL pattern
- `{{IMPLEMENT_LABEL}}` — label that triggers the AI coding agent pipeline. Resolved at session start per `../bd-shared/pickup-label.md`.
- `{{ARCHITECT_NAME}}` — human who owns risky changes (migrations, auth, infra). Optional.
- `{{BUILD_CMD}}` — verification command for typed code

---

## Environment and Pipeline Context

### Environment detection

Same as bd-build-down. State at session start and adapt.

**Chat (primary for bd-super-build-down):**
- Has: tracker MCP, GitHub MCP, browser MCP, project context
- Use for: orientation, triage, agent comments, merges, learnings comments
- bd-smoke-jumper runs sequentially in chat (no true parallel dispatch without subagents — it's sequential-but-automatic)

**Code-execution:**
- Has: bash, local filesystem, git
- Use for: local conflict resolution if agent loops, manual migration application (escalated out of session)
- Rarely the primary environment for bd-super-build-down

**Code-reading agent:**
- Rarely used. If it's needed for something, that something is probably a pattern break that should escalate.

**Opening declaration at session start:** Run `../bd-shared/session-start.md` first; its printed lines open the reply. Then state: environment, tool availability, PR count, target completion time.

### The AI coding agent pipeline

Pipeline is a running system. Agent-working state is expected, not alarming. Gap analysis is the primary assessment document (✅ Implemented / ⚠️ Gaps / 🔧 Manual Steps). See bd-build-down's Environment and Pipeline Context section for full treatment — bd-super-build-down inherits the same model.

---

## Phase 1: Orient (Fast)

Faster than bd-build-down's orient because bd-super-build-down trusts pipeline state and skips narration.

**Resolve `{{IMPLEMENT_LABEL}}` (per `../bd-shared/pickup-label.md`):** Follow the procedure to resolve the pickup label — query the orchestrator MCP if bound, fall back to the project binding. Print the resolved value and its source before proceeding.

**Tracker board scan (one batch):**
- `list_issues`: state `In Progress`, label `Ready for Review`, and label `{{IMPLEMENT_LABEL}}` (excluding `AI-Planning`, `AI-Working`, `Ready for Review`)

**PR scan (one batch via GitHub MCP):**
- `list_pull_requests` for `{{REPO}}`, state: open
- For each PR, batch: `get_pull_request`, `get_pull_request_status`, `get_pull_request_files`
- Read gap analysis comment from PR page

**What to capture per PR:**

- Issue ID (from branch name or title)
- Gap analysis: count of ⚠️ items, any 🔧 manual steps
- CI check status
- Mergeable state (clean / conflicted / behind)
- Migration presence (yes/no + filename)
- File count changed
- Age

**Orientation table (single print, no commentary):**

```
PR # | Issue | Gaps | Checks | Conflicts | Migration | Files | Age | Tier
```

The Tier column is filled in Phase 2. No other output in Phase 1 — save the narrative for the final chat report.

**KG recon (advisory if a KG is bound):** For each PR, run one quiet `mcp__<prefix>__<kg.searchTool>` query (resolved per `../bd-shared/kg-recon.md`, where `<prefix>` is the orchestrator server found by `../bd-shared/session-start.md` step 1) on the issue key + title, but check KG staleness only once per session — stay silent unless the KG is stale, and surface that once in the final chat report, not per-PR narration; silently skip entirely if no KG is bound.

### Summit-Push Risk Scan (automatic for 5+ PRs)

For 5+ open PRs, run bd-summit-push Mode 2 automatically (not optional). Its risk report feeds Phase 2 classification directly. Don't ask permission — it's a read-only scan.

---

## Phase 2: Tier Classification

Every PR gets a tier. Tier drives action.

### Tier 1: Auto-merge

ALL of these must be true:
- ✅ CI checks passing (or only known transient infra failure)
- ✅ No merge conflicts
- ✅ Gap analysis: all ✅ Implemented, zero ⚠️ gaps
- ✅ bd-smoke-jumper returns 🟢 CLEAR TO MERGE
- ✅ No SQL migrations
- ✅ No overlap with other open PRs
- ✅ Not on pattern-break list (Phase 2d)

Additional confidence boosters (not required but speed the decision):
- PR stays under the size threshold in `../bd-shared/issue-shape.md`
- PR is frontend-only
- PR age <3 days

**Action:** Smoke-jump, verify 🟢, merge, move issue to Done. Log one line.

### Tier 2: Auto-act

Clean enough to handle autonomously but has one manageable issue:

- ⚠️ Gap analysis has items that are agent-fixable (scoped, no product decision needed)
- ⚠️ bd-smoke-jumper returns 🟡 MERGE WITH CAVEATS (data-related only — demo data gaps, empty states)
- ⚠️ Clear-cut merge conflict (both sides added imports, both sides added config entries, no business logic overlap)

**Action:**
- For agent-fixable gaps: post the agent comment autonomously. Do not merge until the fix cycles through and the PR re-enters triage clean.
- For data-only 🟡: merge, log the caveat as out-of-scope.
- For clear-cut conflicts: post a `git merge <base branch>` agent comment autonomously — `<base branch>` is the PR's base (a feature branch for a grouped child PR, otherwise the **Default Branch**; never `main` by assumption). Do not merge until resolved.

### Tier 3: Escalate (batch, not inline)

Escalation triggers (bd-build-down's pattern-break list, items 1–7, plus five for unattended runs):

1. Gap requires a product decision
2. Agent already failed on this specific gap (prior attempt in comment history)
3. Any SQL migration — additive, data, or destructive
4. Touches auth, security middleware, or auth provider config
5. Fix would reach the size threshold in `../bd-shared/issue-shape.md`, or cross PR boundaries
6. PR age >5 days
7. **Child diff writes data a merge gate or review gate reads** (e.g., a findings ledger, an approval mark, or a merge verdict) — treat as a scope change; escalate before the child merges, unless the issue body names that write
8. bd-smoke-jumper returns 🔴 DO NOT MERGE
9. CI failing (not transient infra)
10. Merge conflict involves business logic
11. File overlap with another open PR (merge ordering decision)
12. The **top-of-tree `feature → base` roll-up PR** (`[ai-implement] Feature branch ready for review`) — always a human gate, never auto-merged (feature-branch grouping — both trackers)

**Action for bd-super-build-down:** DO NOT present Tier 3 items as they appear. Collect them all. Present once at the end of Phase 4 as a batch.

---

## Phase 3: Smoke-Jumper Dispatch (Mandatory)

bd-super-build-down requires bd-smoke-jumper. If browser MCP is unavailable, downgrade every Tier 1 to Tier 2 and note the skip in the summary — but do not skip the step entirely.

**Sequence (chat is sequential, not parallel):**

1. Prioritize PRs: Tier 1 candidates first (fastest to clear), then Tier 2, skip Tier 3 (they're escalating regardless)
2. Run bd-smoke-jumper on each in order, using the existing bd-smoke-jumper skill
3. Capture the verdict: 🟢 / 🟡 / 🔴
4. If bd-smoke-jumper was already run on a PR (existing report in comments <24h old), consume it rather than re-running

**Smoke results feed Phase 2 classification:**
- 🟢 confirms Tier 1 → proceed to merge
- 🟡 data-only → Tier 2 action
- 🟡 functional → downgrade to Tier 3
- 🔴 → always Tier 3

---

## Phase 4: Autonomous Execution

Work PRs in tier order: Tier 1 first (fast wins), Tier 2 second (handle follow-ups), Tier 3 last (batched at end).

### 4a. Tier 1 — merge

1. Verify smoke result 🟢
2. Merge via GitHub MCP `merge_pull_request`, squash by default
3. Verify PR shows Merged
4. Update tracker issue to Done
5. Log one line: `✅ Auto-merged PR #{N} — {title}`
6. Continue — no commentary

### 4b. Tier 2 — act

Before every agent comment, apply bd-build-down Phase 3's trigger readiness gate. Throughput never bypasses PR registration, active-cycle completion, or current-head readiness.

For agent-fixable gaps:
1. Post agent comment via GitHub MCP
2. Log one line: `💬 Agent comment posted on PR #{N} for gap: {one-line}`
3. Do not merge — the PR will re-enter triage when the agent resolves and CI goes green

For a clear-cut conflict on a grouped child PR the orchestrator will heal, leave it. That is a child on a project with Auto-merge on (`list_projects` → `autoMerge`) that meets every condition bd-build-down §2i lists for the self-heal, among them `get_issue_dispatch_status` showing `mergeVerdict.verdict` = `approved` with `prUrl` naming this PR. Log one line: `⏳ Conflict on PR #{N} left to the orchestrator's resolution run`. If it is still conflicting with no new push the next time the session triages it, the run did not come or did not succeed: add it to the Tier 3 batch (Phase 5) for a human.

For every other clear-cut conflict:
1. Post a `git merge <base branch>` agent comment (the PR's base — feature branch for a grouped child, else the **Default Branch**)
2. Log one line: `💬 Conflict resolution agent comment posted on PR #{N}`
3. Do not merge

For data-only 🟡:
1. Merge (same as Tier 1)
2. Log: `✅ Auto-merged PR #{N} with data-caveat noted: {caveat}`
3. File follow-up issue only if the caveat describes net-new scope

### 4c. Post-merge sweep (after each merge)

Check remaining open PRs for new conflicts via `get_pull_request` mergeable state. Any PR that became conflicted gets re-classified in place.

### 4d. Follow-up filing (mid-session)

Re-resolve `{{IMPLEMENT_LABEL}}` per `../bd-shared/pickup-label.md` before assigning the label to any filed issue.

bd-super-build-down files follow-up issues same as bd-build-down. Discovery of a scoped fix mid-session → new issue → `state: Todo` with `{{IMPLEMENT_LABEL}}`. Backlog only if the fix needs planning.

**Fixes in a grouped tree (§4f) are different.** A fix that a child-PR review, a roll-up review, or a cross-repo review finds in a grouped tree is planned work. Draft it with the bd-build-up steps before you file it. Plan and verify anchors (bd-build-down item 1). File it as a child of the grouping parent, reopening the parent if Done and setting the roll-up PR to draft (item 3). For a cross-repo fix, file one issue per repo with the producer first and paste the producer's contract files into the consumer issue before labelling (item 4). Put the finding and learnings in the fix issue body and update the parent's build-down learnings comment (item 7). File the issue unlabelled. Add it to the Tier 3 batch (Phase 5) for approval. Label it only after the user approves. Until then the unlabelled child holds the tree's closing work and roll-up (bd-build-down §2i): a fix the user declines is canceled, or moved out from under the parent, before the roll-up. Never write it by hand.

Do not drop gaps silently. If a gap is not agent-fixable and not escalatable, file it. Silence is never the default.

### 4e. Tier 3 — collect for batch

For each Tier 3 item encountered, add it to the running list. Do not interrupt the flow to present.

Running list format (kept in working memory):

```
PR # | Pattern break trigger | Smoke verdict | My recommendation | Draft action
```

Present the full batch in Phase 5.

### 4f. Feature-branch grouping (both trackers)

When the queue is a parent/child feature-node tree (`../bd-shared/feature-branch-grouping.md`): work **child PRs**
(base = a grouped branch `ai-implement/<mode>/<key>`, where `<mode>` is `feature` **or** `multi-issue` — same
behavior, only the path segment differs; multi-issue is selected by a `# ai-implement.yml` block in the
parent's description) in the usual tiers. **Internal roll-ups are
automatic direct merges, not PRs** — don't chase them. If a child is Done but its work is missing from the
parent feature branch, that's a **roll-up conflict** → log it as a manual step (don't `@agent`). The
**top-of-tree `feature → base` PR is always Tier 3** — smoke-jump the integrated feature branch, then
surface it for a human (see Autonomy Guardrails → Never auto-merge when).

**Per-child rigor (process/rigor layer atop BDS-26's recognition layer).** A grouped tree — feature *or*
multi-issue — is **N first-class PRs, not one unit.** Each child PR gets exactly the same full
bd-super-build-down treatment as a standalone PR: gap-analysis read, tier classification,
bd-smoke-jumper/verify, agent gap-fills, same merge criteria — before it merges into the group branch. The
sandbox changes only where the change lands, not the standard it must meet.

**Autonomous driving loop (bd-super-build-down owns this for grouped trees).** bd-super-build-down runs the unattended loop that drives a grouped tree to its completion gate. Repeat until all designated children are terminal and no child without the pickup signal is still open:
1. **Poll** — list open child PRs (base = the group branch) and tracker child issue states.
2. **Triage each open child PR** — assign tier, run bd-smoke-jumper, post agent comments for fixable gaps,
   merge when clean. Full per-child rigor applies (above).
3. **Post-merge sweep** — internal roll-ups happen automatically. If a child is Done but its work is absent
   from the group branch, surface a roll-up conflict as a manual step (don't `@agent`).
4. **Check completion** — all designated children terminal, and no child without the pickup signal still open? → proceed to the completion checkpoint below. An open child without the signal holds the parent's closing work and the roll-up, so the top-of-tree PR never opens (`../bd-shared/feature-branch-grouping.md` §3, bd-build-down §2i): release or close it. Otherwise wait for the next cycle (agent gap-fills resolve before a child re-enters triage).

**Completion checkpoint — required once all children land.** When every child has merged and the top-of-tree
PR (`ai-implement/<mode>/<key> → base`) is open + green:
1. **Explicitly state "grouped tree complete — {one-line summary}."** Never slide from "children landed"
   into the next action without this finished→confirm beat.
2. **Post the mandatory `# ai-implement-build-down-learnings` comment on the umbrella/parent issue.** The
   grouped-tree gate is a build-down session close for that tree — the capstone is required at this point,
   same as at the close of any session (Phase 7). This is an explicit, named step so it cannot be skipped.
3. **Run one integrated review of the feature branch** (`base...feature`) before surfacing the top-of-tree
   PR. Check writer→reader pairs across files — the cross-file issues per-child review cannot see. After
   one clean full review, record the reviewed SHA; review only the delta since that SHA on subsequent reviews.
4. **Ask before proceeding or handing off.** Smoke-jump the integrated feature branch, surface the
   top-of-tree PR for human review, and wait for explicit confirmation — in addition to the existing "never
   auto-merge" guardrail.

(Applies on **both** trackers — Linear via {{IMPLEMENT_LABEL}}, Jira via a non-empty `AI-Implement Status` + matching `AI-Implement Repo` field; "terminal" = Linear Done/Cancelled or Jira `statusCategory` = done or `AI-Implement Status` = `Merged`. See `../bd-shared/feature-branch-grouping.md`.)

---

## Phase 5: Batch Escalation

After Tier 1 and Tier 2 work is complete, present Tier 3 items as a single batch.

### Batch format

```
🚨 Tier 3 batch — {count} PRs need a decision

PR #{N} — {title}
  Trigger: {pattern-break rule that hit}
  Smoke: {verdict or N/A}
  Recommendation: {merge / agent comment with {draft} / hold / close}
  Reason: {one sentence}

PR #{N} — {title}
  ...

Batch-respond options:
  "merge X, Y; hold Z; close W"
  "post agent comment on X with the draft; escalate Y to architect"
  "all merge except migrations"
  etc.
```

If the user responds, execute the batch instructions. If the user is unavailable (overnight run), record each pending decision in its issue's build-down learnings comment and halt.

### Special case: migrations

Migration PRs always go to the architect, not the user, even in batch escalation. Separate them into their own section:

```
🔴 Migrations — architect's queue

PR #{N} — {title}
  Migration: {filename}
  Type: Additive / Data / Destructive
  Collision risk: {yes/no — other migrations open}
  SQL:
  {raw SQL inline}
```

Record each migration under `## Manual steps` in its issue's build-down learnings comment for the architect to apply manually. Do not ask the user to decide on migrations.

For single-operator setups (no architect): migrations still surface in this section but the user is the recipient. Same urgency, same SQL inline — just routed to the user instead.

---

## Phase 6: Queue Assessment

### 6a. Unblock downstream work

For each merged PR, check `blockedBy` on tracker issues, per `../bd-shared/pipeline.md` § Wave release. An issue that already has `{{IMPLEMENT_LABEL}}` needs nothing; the orchestrator starts it once each blocker is Done, Canceled, or Duplicate. An unlabelled standalone issue whose blockers are now all Done: check its body against what the blocker shipped, then release it (`state: Todo` + `{{IMPLEMENT_LABEL}}`). One batch update via tracker MCP.

### 6b. Pattern detection

If 2+ PRs escalated for the same reason, log the pattern. Examples:
- "3 PRs escalated for the same gap type: missing security context in new endpoints"
- "2 PRs escalated for conflicts with the same main-side PR"

Pattern logs go into the parent's build-down capstone under `## Failures & gotchas` and signal pipeline health issues worth addressing in a separate bd-build-up.

### 6c. Next wave assessment

Quick check: 6a released the standalone wave issues whose blockers merged today. Flag in the final chat report any other unlabelled issue whose dependencies are now all Done: one the user said to hold, one routed to the architect, or one whose body needs a decision before release. Those releases are the user's.

---

## Phase 7: Close — the learnings go into the issue (Autonomous Write)

**Do not file a session-summary issue.** A build-down never creates a tracker issue to report on
itself. Every finding goes into the issue it belongs to: the merged issue's build-down learnings
comment at merge time, and the capstone on the parent when a tree completes or the session closes
(`../bd-shared/learnings-comments.md`). Give the user the session roll-up in chat, not in the tracker.

### Closing step — post/update the build-down learnings comment (required, autonomous)

No approval gate. For each parent/umbrella issue driven this session, post or update its `# ai-implement-build-down-learnings` comment (**one canonical comment per issue, edited in place**; exact-match marker; never reuse `# ai-implement.yml`). Distilled, not a copy of the session log. Works on Linear (`save_comment`) and Jira (`addOrEditJiraIssueComment` on Atlassian MCP v2, `addCommentToJiraIssue` on v1). Full convention: `../bd-shared/learnings-comments.md`.

**Record the outcome of every PR this session drove or observed:** `merged` | `closed-unmerged (failure)` (closed without merging — a failure; record the concrete reason; detect from `state=CLOSED` and not merged) | `open / never-landed` | `superseded`. Abandonment is a valid terminal outcome, not a gap.

**Scope is session-only** — a PR closed with no session running is not auto-captured (partially covered by the absence signal: a build-up comment with no build-down sibling = never landed). Do not reconcile historical closed PRs unless asked.

**Provenance:** `**Driven by:**` = your harness + model (self-report; ask once if unknown). `**PRs implemented by:**` = the AI-Implement harness + model that wrote the PRs — read from the PR body's provenance line (the orchestrator stamps `harness · model · provider` on every PR).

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

## Autonomy Guardrails

### Never auto-merge when

Same pattern-break list as Phase 2 Tier 3 (above), plus:
- PR modifies infrastructure config (deploy config, CI workflows, framework config)
- PR modifies auth/security (auth provider config, security policies, middleware)
- bd-smoke-jumper returned 🔴
- CI failing (not transient infra)
- PR open >5 days (aligned with bd-build-down's threshold)
- The PR is the **top-of-tree `feature → base` roll-up PR** (title `[ai-implement] Feature branch ready for review`). Under feature-branch grouping (Linear or Jira), bd-super-build-down drives every leaf and parent-closing PR to merge and lets internal roll-ups happen automatically, but the final feature-branch merge is a deliberate human review of the whole integrated feature. Before surfacing it: **run the completion checkpoint** (§4f) — explicitly state "grouped tree complete — {summary}", **post the `# ai-implement-build-down-learnings` comment on the umbrella/parent**, run the integrated review of the feature branch (check writer→reader pairs across files), and ask before proceeding. Then smoke-jump the integrated feature branch and **surface this PR for a human — do not merge it.**

### Never auto-post agent comments when

1. Conflict involves business logic (not just imports/config)
2. Resolution is ambiguous
3. The PR has reached the round cap: three gap-fill rounds, counted as in bd-build-down's **Round cap**. Escalate; do not post a fourth
4. Gap requires a product decision
5. A fix found in a grouped-tree review has not yet been approved by the user (see §4d)

### Always log

- Every merge (auto), with PR #, issue, rationale
- Every agent comment posted
- Every Tier 3 collection
- Every bd-smoke-jumper dispatch and result
- Every follow-up issue filed
- Every pattern observation
- The `# ai-implement-build-down-learnings` comment posted/updated on each driven parent (outcome incl. `closed-unmerged` failures + harness/model provenance)


### Session-abort triggers (critical for unattended runs)

Halt the session immediately and post what you have to the learnings comments when:

1. **3+ consecutive CI failures across different PRs** — the base branch is likely broken. Do not keep merging.
2. **Auto-merge API call fails unexpectedly** — pause all merges, shift remaining PRs to Tier 3, finish with escalation batch.
3. **bd-smoke-jumper repeatedly returns 🔴 on PRs that should be clean** — something is wrong with the preview environment, not the PRs.
4. **The user explicitly says "stop" or "hold"** — pause all activity, present current state.
5. **More than 50% of PRs hit pattern-break triggers** — the session's scope is wrong for bd-super-build-down; should have been bd-build-down.

Abort means: update the build-down learnings comments (what was completed and why it stopped), report to the user in chat, exit. Do not keep trying.

---

## Conventions

### Merge conventions
- Always use GitHub MCP `merge_pull_request`
- Squash merge by default
- Verify merged status after each merge before proceeding

### Timing
- Target: <5 minutes per Tier 1 PR (including smoke-jump)
- Target: <10 minutes per Tier 2 PR
- Tier 3: batched, so 0 time per PR during execution; time spent at end
- Full session: <1 hour for 10 PRs

### Agent comment conventions

Same as bd-build-down:
- Never wrap the agent mention in backticks
- Always instruct `git merge <base branch>` explicitly for conflict resolution — the PR's base (a feature branch for a grouped child PR, otherwise the **Default Branch**; not assumed to be `main`)
- Include `{{BUILD_CMD}}` as verification for typed-code changes
- Resolve `{ISSUE-ID}` placeholders to real IDs before posting

bd-super-build-down comments include a trailing marker so the architect can filter if needed:

```
[Posted by bd-super-build-down — autonomous session {date}]
```

### Relationship to other skills

- **bd-super-build-down dispatches bd-smoke-jumper** mandatorily. Existing reports <24h old are consumed rather than re-run.
- **bd-super-build-down uses bd-summit-push Mode 2** automatically for 5+ PRs. Not optional, not asked.
- **bd-super-build-down does NOT run with bd-build-down.** If the user wants to switch to interactive mode mid-session, the skill presents current state, updates the learnings comments so far, and hands off.

---

## Key Principles

1. **Throughput over narration.** Log, don't explain. The learnings comments on the issues are the record.
2. **Batch Tier 3, don't inline.** Pattern breaks collect; present once at end.
3. **Migrations always go to the architect, not the user.** Even in batch escalation. (Single-operator: still surface separately, just routed to the user.)
4. **Drive to standard.** Same as bd-build-down — don't defer scoped gaps when the agent can fix them.
5. **Silence is never the default.** Every gap is fixed, escalated, or filed.
6. **Abort beats damage.** Session-abort triggers exist because unattended runs can cause harm. Honor them.
7. **The pattern-break list starts from bd-build-down's and removes nothing.** This skill adds triggers for unattended runs. It is bd-build-down at speed, not with different rules.
8. **Every session closes with a `# ai-implement-build-down-learnings` comment on each driven parent.** Autonomous write, required — outcome (incl. `closed-unmerged` failures), deltas, and harness/model provenance. Not done without it. See `../bd-shared/learnings-comments.md`.

9. **Fixes in a grouped tree are never filed directly.** Draft them with the bd-build-up steps, add to the Tier 3 batch unlabelled, and label only after the user approves.
