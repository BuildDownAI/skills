---
name: bd-build-down
description: "Run a bd-build-down session — drive open PRs to merge. Trigger this skill when the user says 'bd-build-down', 'let's do a bd-build-down', 'drive PRs to merge', 'PR triage', or asks to review and merge open pull requests. A bd-build-down is an active sprint-closure session — survey the issue tracker and open GitHub PRs, assess each one against its gap analysis, drive gaps to resolution autonomously via PR comments to the AI coding agent, merge clean PRs, file minimal new tracker issues only when blockers are discovered, and leave the board cleaner than it started. This skill assumes a workflow with an issue tracker (e.g., Linear MCP), GitHub MCP, browser automation MCP for preview testing, and an AI coding agent that opens PRs in response to issues."
metadata:
  suite: builddown
  client: any
  requires: [tracker, github]
---

# Build-Down Skill

A bd-build-down drives open PRs to merge. Mission: fewer open PRs, cleaner tracker, no blockers left undocumented, no gaps left unfixed when they could be fixed in-session.

**Guiding principle — drive to standard.** If a gap is visible and a coding-agent comment can fix it in the existing PR, post the comment now. Don't defer real work to "future bd-build-up" or "follow-up issue" when the fix is one comment away. The park-and-trash rule: if we're walking past it and can pick it up, we pick it up.

**Autonomy default.** This skill runs autonomously by default. Post coding-agent comments, merge clean PRs, post learnings comments on the issues, and move issues between states without asking. Escalate to the user only for pattern breaks (defined below).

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

### Environment detection

This skill runs in three environments with different capabilities. Detect which from available tools, state it at the start of the session, and adapt accordingly.

**Chat environment (web/mobile, e.g., claude.ai):**
- Has: tracker MCP, GitHub MCP (via connector), browser automation MCP (when extension active), project context, conversation memory, past-chat search
- Lacks: bash, local filesystem, git, ability to run build commands or apply migrations
- Use for: triage, sequencing, agent comments, merging via GitHub MCP, learnings comments, filing issues
- bd-belay-on to a code-execution environment when: a conflict needs local resolution, a migration needs manual application, a test needs to run locally

**Code-execution environment (terminal, e.g., Claude Code):**
- Has: bash, local filesystem, git, can push commits, tracker MCP if configured
- Lacks: project memory across sessions, broad strategic context
- Use for: local conflict resolution, running build commands, applying migrations, testing fixes before push
- bd-belay-on to chat when: the session needs strategic context about a PR's history or product intent

**Code-reading agent (e.g., a desktop tool with deep filesystem access):**
- Has: deep codebase reading, grep across files
- Lacks: tracker MCP, GitHub MCP, project memory
- Use for: narrow code pattern searches when chat's read operations are too slow
- Most former code-reading-agent use cases are now better handled in chat with GitHub MCP

**Opening declaration:** At session start, state the environment and primary tools. Example: *"Running in chat. Tracker MCP + GitHub MCP available, will use browser MCP if PR UI interaction is needed."*

### Tracker Selection

Pick the active tracker at session start and load its adapter:

- Take `{{TRACKER}}` from `tracker.kind` in the binding that `../bd-shared/session-start.md` resolved (`linear` or `jira`).
- Read `trackers/{{TRACKER}}.md`. Every tracker-touching step below (issue scan, pickup trigger, post-merge completion, unblock, follow-up filing) follows that adapter's matching `## ` section.
- State the tracker in the opening declaration.

### The AI coding agent pipeline (running system, not manual workflow)

The pipeline runs continuously. Never treat pipeline state as a surprise.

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

This document is the primary PR assessment. Read it first, before the diff. Verify its claims against code only for load-bearing items (acceptance criteria, security, data integrity, migrations).

If the agent in use doesn't produce a structured gap analysis, build the equivalent assessment from the PR description and diff before triaging.

---

## Phase 1: Orient

**Session start.** Run `../bd-shared/session-start.md` to resolve the orchestrator connector prefix, binding, and tracker connector; its printed lines open the reply. `{{IMPLEMENT_LABEL}}` is `pickupLabel` from the binding (`../bd-shared/pickup-label.md` rule 1). Print the resolved label and its source before proceeding.

**Release planned work first.** If the session is pointed at a parent issue or a set of issues that carry no `{{IMPLEMENT_LABEL}}` yet, release them before you scan: until they start, there is no PR to drive. Follow the active adapter's **Pickup trigger** section. For a parent with sub-issues, label the parent first, then each child, in the order §2i "Staging a tree for dispatch" gives — a child labelled before its parent cuts its PR from the repo base branch. Do not release an issue the user said to hold, or an issue routed to the architect. Print one line that names the issues you released.

Pull current state before assessing anything. Use tracker MCP and GitHub MCP in parallel.

**Tracker scan:**

Scan the tracker per the active adapter's **Issue scan & states** section (working state, ready-for-triage state, and the pickup queue).

**GitHub PR scan:**
Use GitHub MCP for structured PR data:
- `list_pull_requests` for `{{REPO}}`, state: open
- For each open PR, `get_pull_request` to capture title, branch, base, mergeable state, author
- `get_pull_request_status` for CI check state
- `get_pull_request_files` for diff summary
- Read comments via PR page to find the gap analysis (posted by the AI coding agent)

**Browser MCP supplement:** Use only when GitHub MCP data is incomplete — e.g., to visually confirm a conflict marker, read a threaded comment chain, or test a preview deploy URL.

**What to read per PR, in this order:**

1. PR title and linked issue ID (from the branch name or PR title)
2. `get_issue` on the linked tracker issue to capture acceptance criteria
3. Gap analysis comment (✅ / ⚠️ / 🔧 sections)
4. CI check status (passing/failing/pending)
5. Mergeable state (clean/conflicted/behind)
6. Diff summary — file count and which paths changed
7. For PRs with migrations: the migration filename and contents

Don't read the full diff at this stage. Full diff reads are for verification in Phase 2, not orientation.

**Present the orientation table:**

```
PR # | Issue | Gap Count | Checks | Conflicts | Migration | Files | Age
```

Flag any PR >5 days old — it's likely stale and needs a context check before normal triage.

### KG recon (if a KG is bound)

Before triaging gaps, consult the project's knowledge graph for prior learnings
and decisions about the work — derive queries per PR being triaged (or for the
session's PR set), not just a single PR. Follow `../bd-shared/kg-recon.md`: derive 1–3
queries per PR from **its linked issue key + title + the gap topics from its
gap-analysis**, call **only** `mcp__<prefix>__<kg.searchTool>` (the resolved
hybrid-search tool from `../bd-shared/kg-recon.md`, where `<prefix>` and `<kg.searchTool>`
come from session-start), surface the top
relevant hits and cite any that change a gap decision, and note KG staleness.
Advisory and non-blocking. If the project has no KG bound, skip this step
silently.

---

## Phase 2: Gap-Analysis-Driven Triage

For each PR, work through its gap analysis section by section. The order matters: gaps before merge decisions.

### 2a. Process ⚠️ Gaps / Partial Implementation

For each gap item, classify:

**Agent-fixable (default — act autonomously):**
- Gap is a code-level fix (add a function, wire up a reporting call, add a test)
- Scope is contained to the existing PR's files
- No product decision required — the acceptance criteria or gap text tells you what to build
- Not on the pattern-break list (Phase 2d)

**Action:** Post an agent comment that specifies the fix. Use the template in Phase 3. Post without asking.

**Out of scope (file follow-up issue):**
- Gap describes work the original issue didn't require
- Gap is a net-new feature the agent surfaced as "would be nice"
- Gap requires a product decision

**Action:** Create a new tracker issue. If the fix is well-scoped and should be worked on soon: pickup-ready (per the active adapter's **Follow-up filing** section), full context in the body. If it needs planning or discussion: parked with a note about why it was deferred. Never drop a gap silently — either fix it or file it.

**Acceptable as-is (log only):**
- Gap is cosmetic or describes an edge case outside acceptance criteria
- Gap is explicitly scoped out by the issue body

**Action:** Note it in the issue's build-down learnings comment, do not act.

**Never acceptable as-is — surfaceless flags.** A gap that describes a feature flag or env
var with no admin surface (the operator must run `fly secrets set` or redeploy to change it)
is never acceptable as-is, regardless of how cosmetic it looks. Classify it as:
- **Agent-fixable** — when the relevant admin page already exists in the codebase (add the
  toggle there, store the value in settings, use the env var only as seed on first boot).
- **Out of scope (file follow-up issue)** — when no suitable admin page exists yet; the
  follow-up issue must name the page, control, and storage in its `Setting surface:` field.

An issue body that lacks `Setting surface:` because it was filed before BDS-53 landed is
treated the same way — not as a parsing failure, but as a surfaceless-flag gap if the issue
introduces a flag or env var.

### 2b. Process 🔧 Manual Steps Required

Manual steps are by nature not agent-fixable — the agent surfaces them because a human needs to do them (one-time infra setup, secret configuration, dashboard changes).

- Do not treat manual steps as merge blockers — the code can merge and deploy; the manual step happens in parallel or after
- Record every manual step in the issue's build-down learnings comment under `## Manual steps`, with its owner
- If the manual step is something the user would want visibility on before merge (e.g., a secret that must exist before the first cron run), flag it in the pre-merge summary

### 2c. Verify ✅ Implemented claims (load-bearing only)

The agent's self-report is usually accurate but not always. Verify specifically when the claim touches:

- Acceptance criteria from the tracker issue body (`get_issue` to retrieve)
- Security (auth, row-level security, credential handling)
- Data integrity (migrations, schema, deletion logic)
- Anything the user flagged in the original issue as load-bearing

For each verification, cross-reference against the actual diff (`get_pull_request_files` or read the specific file). If the claim doesn't hold:

- Post an agent comment requesting the correction (autonomous)
- Note the discrepancy in the issue's build-down learnings comment — patterns of over-claiming are pipeline signal worth tracking

Do not verify every ✅ bullet. Cosmetic items, logging additions, minor helper functions don't need verification unless something looks off.

### 2d. Pattern-break escalation list

Escalate to the user (ask before acting) when ANY of these apply:

1. **Gap requires a product decision** — "should we show X or Y?" — the user decides
2. **Agent has already failed on this specific gap** in this PR (one prior attempt in the comment history)
3. **Any SQL migration** — additive, data-only, or destructive. The architect (if defined) owns migration application. **A feature-branch (child-PR) base does not waive this** — the migration still rolls up to the real database (§2i).
4. **Touches auth, row-level security, security middleware, or auth provider config** — never autonomous. **A feature-branch (child-PR) base does not waive this** — the change still rolls up to real users (§2i).
5. **Fix would modify >5 files or cross PR boundaries**
6. **PR is >5 days old** — context may have shifted, check before driving (relaxed for child PRs — §2i)
7. **Child diff writes data a merge gate or review gate reads** — e.g., writing to a findings ledger, an approval mark, or a merge verdict. Treat as a scope change and escalate before the child merges, unless the issue body names that write.

For escalations, present:

```
🚨 Escalation: PR #{N} — {title}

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

Never auto-merge a PR with a migration, even if everything else is clean. The architect's visibility on migration timing is non-negotiable. (For single-operator setups: still surface the migration explicitly, don't merge it silently.)

### 2f. Merge conflict handling

When a PR has a conflict:

**If the conflict is clear-cut (autonomous agent comment):**
- Both branches added imports → keep both
- Both branches added config entries → keep both
- Independent additions to the same file with no functional overlap

Post an agent comment (Phase 3 template) instructing `git merge <the PR's base branch>` — the branch the PR actually targets: a feature branch for a grouped child PR (§2i), otherwise the repo's **Default Branch** (resolve to the real ref; **never assume `main`** — it may be `testing`, `develop`, etc.) — and keeping both sets of changes. Do not merge until the agent resolves and re-verifies.

**If the conflict involves business logic (escalate):**
- Both branches modified the same function differently
- Conflict in a migration file
- Conflict in auth/security code
- Changes that would behave differently based on resolution choice

Escalate per Phase 2d with the conflict details and a resolution recommendation.

### 2g. Mock data awareness

PRs that show "No data" or "Not found" errors in preview usually indicate mock data gaps in the seed/fixture layer, not code defects. Check the issue's acceptance criteria:

- If real data wiring was required → agent comment to wire it
- If empty state is acceptable → note it in the issue's build-down learnings comment, don't block merge

### 2h. Merge-sequencing analysis

Before merging anything, check for file overlap across open PRs:

- Via GitHub MCP: `get_pull_request_files` for each open PR, compare paths
- Via code-execution environment: `git diff --name-only origin/{base}...origin/{branch}` per branch, then `comm -12` on sorted outputs. Use each PR's **real base** — a feature branch `ai-implement/feature/<key>` for a grouped child PR (§2i), otherwise the **Default Branch** (which is not necessarily `main`) — never hard-code `main`

If any two open PRs touch the same file:
- Flag in the triage table: "⚠️ Overlaps with PR #X on `{file}`"
- Recommend merge order (smaller/simpler first, or backend before frontend if there's a dependency)
- Pre-draft the agent conflict resolution comment for the second PR so it's ready when the conflict appears post-merge
- Never merge overlapping PRs simultaneously

Recommended merge order (when no overlap or dependencies dictate):

1. Smallest clean PRs first (fastest to verify, smallest blast radius)
2. Backend before frontend (when frontend depends on backend API)
3. PRs that unblock the most downstream work (check `blockedBy` on tracker issues)
4. Oldest among equals (don't let PRs go stale)

Phase 2h's ordering rules override any default "oldest first" instinct.

### 2i. Feature-branch grouping (both trackers)

When AI-Implement parent/child **feature-branch grouping** is in play, not every PR targets the repo base
branch. See `../bd-shared/feature-branch-grouping.md` for the full model. What changes for triage:

**Per-child rigor (process layer atop BDS-26's recognition layer).** A grouped tree — feature *or*
multi-issue — is **N first-class PRs, not one unit.** Each child PR gets the same full build-down treatment
as a standalone PR: read the gap analysis, tier-classify it, run bd-smoke-jumper/verify, drive agent
gap-fills to resolution, apply the same merge criteria — before it merges into the group branch. The sandbox
changes only where the change lands, not the standard it must meet.

- **Two grouping modes, one recognition rule.** A grouped base branch is `ai-implement/<mode>/<key>` —
  `<mode>` is `feature` (default) or `multi-issue` (the parent's description carries a `# ai-implement.yml`
  block with `feature_branch.mode: multi-issue`). **The mode changes only the branch path segment** — treat
  `ai-implement/multi-issue/<key>` exactly like `ai-implement/feature/<key>` for every rule below. The
  top-of-tree PR body lists the grouped child issues under **`Grouped issues:`** — use it to confirm
  every child landed. (If a roll-up PR lacks the line — older PR / hand-opened — confirm child landing
  against the tracker's parent/child hierarchy instead.)
- **Recognize the PR class by base branch + title:**
  - **Child PR** — base is a feature branch `ai-implement/feature/<key>` (not the repo base). It lands in a
    **contained sandbox**, not the Default Branch — so merge it *more* aggressively than a normal PR (see
    "Sandbox posture" below), with *all conflict and diff operations using that feature branch as base, not
    the Default Branch* (see §2f, §2h).
  - **Top-of-tree PR** — title `[ai-implement] Feature branch ready for review`, head
    `ai-implement/feature/<key>` → repo base. This is the **human-review gate for the whole integrated
    feature.** Review the feature branch as a unit; merge it **last**, after every child has landed (see
    Phase 4 merge criteria).
- **Sandbox posture for child PRs — lower the merge bar, but keep the load-bearing gates.** The child PR's
  blast radius is the feature branch; the whole feature still gets the top-of-tree human gate. So:
  - **Still drive gaps to standard** — post the `@agent` comment for every fixable ⚠️ gap, same as always.
  - **Lower the *merge-blocking* bar.** A clean child PR with only a residual *non-load-bearing* gap (cosmetic, edge case, polish) can merge now — **file the residual as a new child issue under the same feature node**, pickup-ready per the active adapter's **Follow-up filing** section, so it runs before roll-up. A residual filed without the pickup signal holds the tree until someone releases or closes it (cascade notes below). Don't hold a contained PR for polish.
  - **Relax merge-sequencing, file-overlap, and staleness** — overlap between two child PRs resolves inside
    the feature branch; Phase 2h ordering and the >5-day flag are advisory here, not blocking.
  - **Auth and migrations STILL escalate (§2d/§2e) — the feature branch is NOT an exemption.** Grouping
    defers *where* the change lands, not *whether* it's reviewed: the migration rolls up to the real
    database and the auth change to real users, and the top-of-tree PR is one human glance at a multi-issue
    diff, not a migration review. "It's just a sandbox," "it can be tightened in a follow-up before
    roll-up," and "the roll-up review will catch it" are exactly the rationalizations that land an
    unreviewed migration in production. If a child PR touches a SQL migration or auth/security, escalate —
    the base branch is irrelevant to that decision.
- **Internal roll-ups are NOT PRs.** AI-Implement merges a completed child feature branch into its
  parent's branch with a direct `git merge` (commit `[ai-implement] Automated feature-branch roll-up`).
  Don't look for a roll-up PR and don't create one.
- **A roll-up can conflict silently.** Symptom: a child issue is Done but its work is missing from the
  parent feature branch (or the parent's closing-work PR is missing expected child changes). That's a
  **roll-up conflict** needing a manual `git merge` of the child feature branch into the parent — surface
  it as a manual step (Phase 5), don't `@agent` it.
- **Merge order is bottom-up:** leaf child PRs → parent's closing-work PR → (internal roll-ups happen
  automatically) → top-of-tree PR last.
- **Completion checkpoint — required once all children land.** When every child has merged and the
  top-of-tree PR (`ai-implement/<mode>/<key> → base`) is open + green:
  1. **Explicitly state "grouped tree complete — {one-line summary}."** Never slide from "children
     landed" into the next action without this finished→confirm beat.
  2. **Post the mandatory `# ai-implement-build-down-learnings` comment on the umbrella/parent issue.**
     The grouped-tree gate is a build-down session close for that tree — the capstone is required at this
     point, same as at the end of any session (Phase 6). This step is named and explicit so it cannot be
     skipped when a tree finishes.
  3. **Run one integrated review of the feature branch** (`base...feature`) before surfacing the top-of-tree
     PR. Check writer→reader pairs across files — the cross-file issues per-child review cannot see. After
     one clean full review, record the reviewed SHA; review only the delta since that SHA on subsequent reviews.
  4. **Ask before proceeding or handing off.** Surface the top-of-tree PR for human review and wait for
     explicit confirmation — in addition to the existing "never auto-merge" guardrail.
- **Autonomous driving lives in `bd-super-build-down`.** Driving a grouped tree to its gate in an
  unattended loop (poll → verify → merge each child → completion checkpoint) belongs to
  `bd-super-build-down`. `bd-build-down` is fully compatible — it carries all the per-child rigor,
  completion checkpoint, and capstone above — but for the autonomous driving loop, invoke
  `bd-super-build-down` rather than recreating it here.

**Staging a tree for dispatch — label the parent BEFORE the children.** Grouping is
ordering-sensitive and the failure is silent: a child resolves its PR base by walking up to the
nearest ancestor that *currently carries* `{{IMPLEMENT_LABEL}}`; if no ancestor is labeled when the
child dispatches, it cuts its PR **directly from the repo base branch**, bypassing grouping with no
error. Always stage in this exact order:

1. **Create the parent UNLABELED** — a labeled issue with zero children is indistinguishable from a
   leaf and dispatches standalone (seconds are enough to lose this race).
2. **Create all children** as sub-issues, with every `blockedBy` relation.
3. **Label the PARENT.** A labeled parent whose children exist but carry no label is a *waiting parent* — the pipeline skips it while none of its children is labeled.
4. **Then label the children.** Each now resolves its base to the parent's feature branch.

If you find child PRs already based on the repo base branch, tear them down (close PR + delete
branch), fix labels in the order above, and re-release — retargeting after the fact is error-prone.

**Cascade operational knowledge (from live grouped-tree campaigns):**

- **Auto-merge is a separate opt-in.** Auto-merging child PRs into the feature branch is a per-project setting, off by default (`list_projects` reports it as `autoMerge`), and only ever merges PRs whose base is a grouping branch — never the repo base (top-of-tree stays human-reviewed). It merges only a child whose run left the approval mark. Verify it's on before promising a hands-off run.
- **With Auto-merge on, a conflicting child PR heals itself — don't jump on it.** When parallel siblings overlap, the second-merging child goes conflicting; the auto-merge pass dispatches a conflict-resolution run (at most 2) and the PR then auto-merges. It does so only for a child it would merge: on a project that is not paused, a non-draft PR whose title starts with its issue key, whose run left the approval mark (`get_issue_dispatch_status` for its issue shows `mergeVerdict.verdict` = `approved` with `prUrl` naming this PR), with no blocking finding on its head, and, under the `claude-code-review-repository-fix` review process (`list_projects` → `reviewProcess`), a review check that passed on its current head. `resolution in flight` in logs is normal working state. Escalate only on cap exhaustion ("leaving for a human"). **With Auto-merge off**, or for a child the pass holds, no resolution run comes: post the merge-conflict comment (Phase 3) or resolve it by hand. Issues whose bodies declare a machine-readable `## Files` section get *serialized at dispatch* on overlap (`file-overlap` deferral) and rarely need recovery at all.
- **An open child without the pickup signal holds the tree.** Once the labeled children are done, the parent's closing work and the roll-up wait while any child without the signal is open, and the poll's only sign is a log line (`../bd-shared/feature-branch-grouping.md` §3). Before filing anything under a grouping parent, ask whether the tree needs it: file work the tree does not need as a separate issue, and release or close every child before the roll-up.
- **Merge or close roll-up PRs promptly.** Current orchestrators hold a parent whose top-of-tree PR
  is open; older versions re-dispatch it into no-op churn. Either way an open roll-up parks the tree.
- **Re-dispatching a torn-down issue needs the orchestrator's dispatch-dedup cleared too.** The dedup record (keyed by issue ID) survives tracker-side teardown, so a re-labeled issue is counted as "needing planning" every poll but silently never dispatches. Fix: clear the dedup entry with the orchestrator's `clear_dispatch_dedup` tool (admin role), passing the tracker's issue id rather than its identifier (`get_issue_dispatch_status` shows it as `dedupEntry.issue_id`), or replace the issue with a fresh one (new ID = no dedup history) — repoint `blockedBy` onto the new issue *before* canceling the old so dependents are never transiently unblocked. Symptom: `Found N needing planning` repeating across polls with no run starting.

(Applies on **both** trackers — Linear via {{IMPLEMENT_LABEL}}, Jira via a non-empty `AI-Implement Status` + matching `AI-Implement Repo` field; "terminal" = Linear Done/Cancelled or Jira `statusCategory` = done or `AI-Implement Status` = `Merged`. See `../bd-shared/feature-branch-grouping.md`.)

---

## Phase 3: Agent Comment Templates and Posting

### Template: single gap fix

```
@agent follow-up from gap analysis:

**Gap:** {quote the gap analysis bullet verbatim}

**Resolution:** {specific, testable instruction}
- {file path and what to change}
- {expected behavior after fix}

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
- The base-side conflicting issue (whatever already landed on the PR's base): check recent merge history via GitHub MCP `list_pull_requests` with state closed, find the PR that touched the same file, read its linked issue
- The `<base branch>` placeholder: resolve to the PR's actual base ref — the repo's **Default Branch**, or a feature branch `ai-implement/feature/<key>` for a grouped child (§2i). Never hard-code `main`

If resolution is unclear, ask the user — don't leave literal `{ISSUE-ID}` in a posted comment.

### Trigger readiness gate (before every coding-agent comment)

Treat an agent comment as a dispatch, not passive prose. Before posting, capture the PR's current head SHA and the configured agent or pipeline state, then apply this gate:

1. **Wait for PR registration.** For AI-Implement, do not post `/ai-implement` while the implementation run exists but the PR association or final gap-analysis/ready signal is not yet visible.
2. **Wait for the active cycle to finish.** Do not post while implementation, post-push review, review-fix, or gap analysis for that PR is queued or running.
3. **Require current-head terminal evidence.** Confirm that no agent run or relevant check is active and that the configured pipeline reports review/gap analysis complete or ready for follow-up on the captured head SHA.
4. **Restart on head changes.** If the PR head SHA changes while waiting, discard the prior observation and repeat the gate for the new head.
5. **Post once.** Post the resolved instruction once. The comment on the PR is the record of the head SHA and the posting time.

For agents other than AI-Implement, map the same gate to that agent's ready and terminal signals. If the state is not observable, wait for an explicit ready-for-triage or completed gap-analysis signal instead of guessing.

If AI-Implement replies that it has no record of the PR (or an equivalent registration error), classify the response as a registration race: retain the original instruction, wait through this gate on the current head, and repost the same instruction once. Do not file a replacement implementation issue and do not drop the requested fix.

The trigger is accepted only when the configured agent acknowledges or queues it for the current head without an immediate registration error.

### Round cap (hard rule)

**At most three gap-fill rounds per PR.** Count every `@agent` comment that dispatches a fix
run, conflict resolutions excluded. After the third, the PR merges if CI is green and no open
finding changes a retry decision, a credential or authorization posture, or data integrity —
and every remaining finding goes into **one** follow-up issue, filed pickup-ready. Doc wording,
test hygiene, naming, and consistency nits are never merge blockers past round three.

The orchestrator keeps a separate limit: four automatic gap-fill runs per PR in a rolling 24
hours (the project's `prDispatchBudget`). At that limit it parks the issue and posts one
notice on the PR and the issue. A `{{AGENT_MENTION}}` comment from a person
still dispatches, and it counts toward the limit. The three-round cap is lower so that this
session stops and files the follow-up before the orchestrator parks the issue.

Why: two thorough reviewers re-review every delta, and on a PR with an under-specified contract
each fix produces the next finding indefinitely. Observed: a 3-file push-retry PR took five
rounds, all inside one first-match regex table; a 9-file comment-rendering PR took eight, all on
a two-producer comment contract nobody had written down. The rounds cost ~20 minutes and $3–7
each and stopped finding anything a follow-up could not hold.

**Never append residuals to an in-flight issue.** A finding from PR A that belongs in PR B's
files goes into a new follow-up issue, not into B's body. Bolting three PRs' residuals onto one
open issue turned an 11-file issue into 22 files and ten rounds — the wide-and-deep shape the
build-up rubric exists to prevent, recreated during build-down.

**Split signal at round one.** If the first review's blocking findings sit mostly at seams
between a new module and its consumers, the PR is over-shaped. Do not drive it. First file the
module / wiring / contract issues per `../bd-shared/issue-shape.md`, and name the old branch in
each as reference. Then close the PR. The linter would have flagged it before filing; the first
review is the last cheap moment to act on it.

Closing an implementation PR without a merge ends its issue: the orchestrator moves the issue
to Canceled on Linear, or sets Implementation Failed on Jira, and posts a comment that says so.
That is the wanted result for a split, because the new issues carry the work. It is the wrong
tool for a retry. To run the same issue again on the same PR, comment `{{AGENT_MENTION}}`.
The orchestrator leaves the issue alone when the closed PR is a roll-up, when the issue is a
grouping parent, or when the issue has another open or merged PR or a run in flight.

### Posting rules

- **Never wrap the agent mention in backticks** — markdown rendering can prevent the agent from recognizing it
- **Always instruct `git merge <base branch>` explicitly** for conflict resolution — the PR's base (a feature branch for a grouped child PR per §2i, otherwise the **Default Branch**; not assumed to be `main`); many coding agents default to forward-port, which leaves conflicts visible on GitHub
- **Include the build command as verification** for any typed-code change
- **Post autonomously** for agent-fixable gaps and clear-cut conflicts
- **Post via GitHub MCP** (`add_issue_comment` or PR comment equivalent) as the primary method
- **Browser MCP fallback** if GitHub MCP fails or the comment needs threading — use form input to type into the comment box, then ask for confirmation before clicking Comment

### After posting

- Verify that the configured agent accepted or queued the trigger for the recorded head (for example, a reaction, status comment, job, or check). If it reports that the PR is unknown, execute the registration-race recovery in the trigger readiness gate.
- Do not merge the PR yet — wait for the agent to resolve, then the PR re-enters triage when CI goes green

---

## Phase 4: Merge Execution

### Merge criteria (autonomous)

A PR is clean to merge when all of these are true:

- ✅ All ⚠️ Gaps are resolved (fixed, filed as follow-ups, or acknowledged as out of scope) — on a **child PR** (§2i), a residual non-load-bearing gap filed as a new child issue counts as resolved
- ✅ CI checks passing (or a known transient infra failure is the only failure)
- ✅ No merge conflicts (relaxed/advisory for **child PRs** — they resolve inside the feature branch, §2i)
- ✅ No SQL migrations (those escalate per 2e — **on every PR class, child PRs included**)
- ✅ No auth/security changes (those escalate per 2d — **on every PR class, child PRs included**)
- ✅ Verified ✅ Implemented claims hold up
- ✅ Not the **top-of-tree `feature → base` PR** — that one is a human-review gate (§2i); surface it, review the integrated feature, and merge it explicitly last, never as a routine auto-merge

Merge via GitHub MCP using squash merge as the default method. After merging:

- Verify the PR status shows merged
- Complete the linked issue per the active adapter's **Post-merge completion** section.
- **Post the issue's build-down learnings comment** (placement rule,
  `../bd-shared/learnings-comments.md`): a `# ai-implement-build-down-learnings` comment ON
  THE MERGED ISSUE with the merge-time findings — smoke fixes, review-iteration causes, what
  landing surfaced. Mirror any learnings-worthy smoke/review finding from the PR thread into
  it: the KG ingests issue comments but **never PR comment threads**, so the PR copy alone is
  invisible to the graph. An uneventful merge gets one short outcome line, not silence.
- Re-resolve `{{IMPLEMENT_LABEL}}` per `../bd-shared/pickup-label.md` before assigning the label to unblocked issues.
- Release any issues the merge unblocks, per the active adapter's **Unblock dependents** section.

### Post-merge sweep

After each merge, re-evaluate remaining open PRs:

- Do any now have conflicts against the now-updated base branch? (Check `get_pull_request` mergeable state)
- If so, post the pre-drafted agent conflict comment for each

### Transient infra failure handling

A timeout or infrastructure error on the preview deploy is transient, not a code issue. Recommendation in that case: re-run the deploy job, don't block merge. If three re-runs in a row fail, escalate — the infra provider may be degraded.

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

A fix that a child-PR review, a roll-up review, or a cross-repo review finds in a grouped tree (§2i) is planned work. Run the bd-build-up steps before you file or write anything.

1. Plan the fix with the bd-build-up steps before you file or write anything. Shape it per `../bd-shared/issue-shape.md`. Write the `## Files` block and body per `../bd-shared/issue-body.md`. Verify every anchor per `../bd-shared/anchor-verification.md`. Add acceptance tests at the tier the repo requires.
2. Show the plan to the user before filing. Wait for approval (bd-build-up Phase 2 "Present and iterate"). A fix that changes a contract, a migration, auth, or stored data is the user's decision.
3. File each fix as a child of the grouping parent. If the parent is Done, reopen it. Set the roll-up PR to draft until the fixes merge.
4. A fix that spans two repos is one issue per repo: the producer first, the consumer blocked by it. Paste the producer's contract files (recorded exchanges, argument schema) into the consumer issue before labelling it.
5. Do not write a fix PR by hand into the feature branch. Hand-written PRs skip the pipeline's independent review. If the user directs local work, use the local fix loop and get an independent review before merge.
6. After the fixes merge, run the roll-up review again before showing the roll-up PR for merge.
7. Put the finding and why it happened ("Learnings") in the fix issue body. Update the parent's build-down learnings comment.

### The local fix loop (work done outside the pipeline)

When a fix is implemented locally in-session instead of through the coding-agent pipeline
(operator direction, pipeline unavailable, or a fix to the pipeline itself — the pattern the
AII-277/278/279 round validated):

1. **File the issue first anyway** — a child under the driven parent where one exists, **without** `{{IMPLEMENT_LABEL}}` (nothing should dispatch), with the finding/learning inline in the body. Under a grouping parent, the open child holds the parent's closing work and the roll-up until step 3 closes it (§2i); a fix that is not the tree's own work is filed as a separate issue instead.
2. Implement locally (TDD; push to the PR branch under review where applicable — never to a
   pipeline-owned agent branch).
3. Close with a **completion comment naming the commits**, mark Done, and update the parent's
   canonical `# ai-implement-build-down-learnings` comment **in place**
   (`../bd-shared/learnings-comments.md`).

The tracker record must be indistinguishable in quality from pipeline-driven work — the KG
ingests both the same way.

### What not to file

- Transient infra timeouts (retry instead)
- Mock data gaps already tracked in existing issues
- Minor visual polish not affecting functionality
- Anything that duplicates an existing open issue (check first)

### Issue body standard

```
## Problem / Context
{current state, why this issue exists, what triggered it}

## Task
{specifics — components, API shapes, schema if relevant}

## Files
- Modify: `exact/path/to/existing.ts`
- Test: `tests/exact/path/test.ts`

## Acceptance Criteria
- [ ] {testable checks}
- [ ] `{{BUILD_CMD}}` passes (if typed code touched)

## Dependencies
Blocked by: {ISSUE-ID} (if any)

## Notes
{surfaced-from-PR #N, related architectural context, known gotchas}
```

`## Files` is required, in the exact bullet form of `../bd-shared/issue-body.md`. The
orchestrator's overlap guard reads it. A follow-up with no `## Files` section dispatches beside
any sibling that changes the same files.

---

## Phase 6: Close — the learnings go into the issue

**Do not file a session-summary issue.** A build-down never creates a tracker issue to report on
itself. Every finding goes into the issue it belongs to: the merged issue's build-down learnings
comment at merge time, and the capstone on the parent when a tree completes or the session closes
(`../bd-shared/learnings-comments.md`). Give the user the session roll-up in chat, not in the tracker.

### Closing step — post/update the build-down learnings comment (required)

An **autonomous write** — no approval gate. For each parent/umbrella issue driven this session, post or update its `# ai-implement-build-down-learnings` comment (**one canonical comment per issue, edited in place**; exact-match marker; never reuse `# ai-implement.yml`). Distilled, not a copy of the session log. Works on Linear (`save_comment`) and Jira (`addOrEditJiraIssueComment` on Atlassian MCP v2, `addCommentToJiraIssue` on v1). Full convention: `../bd-shared/learnings-comments.md`.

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

## Key Principles (the non-negotiables)

1. **The PR branch belongs to the AI coding agent.** Never edit a PR branch directly. Never push commits to it. All changes go through agent comments. Exception: main-branch hotfixes unrelated to any open PR.

2. **Drive to standard now.** If a gap is scoped and the agent can fix it in-session, post the comment. Don't defer real work to "future bd-build-up."

3. **Follow-up context determines state.** Discovery in bd-build-down → pickup-ready (per the active adapter) if scoped. Parked only for planning.

4. **Autonomous by default, escalate only on pattern breaks.** See the Phase 2d list. Everything else, act.

5. **The gap analysis is the primary assessment document.** Read it first, verify load-bearing claims against the diff, act on each ⚠️ item explicitly.

6. **Reading is free; writing requires care.** Read PRs, diffs, comments liberally. Write operations (agent comments, merges, issue filings) are autonomous but logged. Escalations are the exception, not the default.

7. **Every session closes with a `# ai-implement-build-down-learnings` comment on each driven parent.** Required, not optional — the durable record of outcome (incl. `closed-unmerged` failures), deltas, and harness/model provenance. A session that ends without it is not done. See `../bd-shared/learnings-comments.md`.

8. **Fixes in a feature-branch tree go through build-up, not direct filing.** A fix found in a child-PR, roll-up, or cross-repo review is planned work. Run the bd-build-up steps, get approval, then file.

---

## Common Failure Patterns

| Symptom | Likely cause | Resolution |
|---|---|---|
| API error after merge ("Failed to fetch...") | Migration not applied — code references a column that doesn't exist | Apply the pending migration; 🔴 escalation next session |
| "Not found" errors on linked-detail pages | Mock data IDs don't exist in DB | Not a code defect; check acceptance criteria |
| Preview deploy timeout | Transient infra | Re-run deploy job |
| GitHub still shows conflicts after agent ran | Agent forward-ported instead of merging | Post new agent comment instructing `git merge <base branch>` |
| `/ai-implement` says it has no record of the PR, or a follow-up overlaps an active review cycle | Agent trigger was posted before the PR reached current-head terminal readiness | Retain the instruction, wait through the Phase 3 trigger readiness gate, then post or repost once |
| Merged a migration/auth child PR because it targeted a feature branch | Treated the sandbox as a review exemption | It isn't — the change rolls up to real DB/users. Escalate migrations/auth on every PR class (§2i, §2d/§2e) |
| Gap analysis flags columns that exist | Agent didn't check current schema | Cross-reference the schema source of truth |
| Merging breaks a prod page | Code deployed before migration applied | The Phase 2e escalation exists to prevent this — the most common footgun |
| PR open >5 days with no activity | Likely stale | Check context before driving; may need rebase or close |
| A driven PR was closed without merging | Failure outcome, not a silent gap | Record it as `closed-unmerged (failure)` in the parent's `# ai-implement-build-down-learnings` comment with the concrete reason |
| A hand-written fix PR into a feature branch breaks a contract | Fix was filed as a quick follow-up, skipping the pipeline's independent review | Use the build-up steps in "Fixes found in a feature-branch tree go through build-up" above |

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
