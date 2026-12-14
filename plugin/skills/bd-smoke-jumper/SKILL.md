---
name: bd-smoke-jumper
description: "Autonomous smoke-testing agent for PRs. Trigger this skill when the user says 'smoke-jump', 'smoke test', 'bd-smoke-jumper', 'test this PR', 'test these PRs', 'verify the preview', 'does this PR actually work', or asks to validate a preview deploy before merge. bd-smoke-jumper parachutes onto one or more PRs, reads the gap analysis and issue context to figure out what to test, logs into the preview deploy, runs adaptive smoke tests (baseline health + PR-specific verification), posts results as a PR comment, and files tracker issues for any failures. It runs independently or in parallel with bd-build-down, bd-super-build-down, and bd-summit-push — those skills can invoke it per-PR or consume its reports if already run."
metadata:
  suite: builddown
  client: any
  requires: [tracker, github]
---

# Smoke-Jumper Skill

A bd-smoke-jumper is an autonomous agent that parachutes onto PRs, figures out what to test, and reports back. It offloads the smoke-testing bottleneck from bd-build-down sessions so PRs can be verified independently of triage work.

**What makes bd-smoke-jumper different from bd-build-down's inline preview testing:**

- bd-build-down does quick inline smoke checks as part of PR triage. bd-smoke-jumper runs deeper, feature-aware tests.
- bd-build-down asks "does the page load?" bd-smoke-jumper asks "does the acceptance criteria actually hold?" — it reads the gap analysis, understands the workstream, and tests accordingly.
- bd-smoke-jumper posts autonomous PR comments with verdicts. Host skills (bd-build-down, bd-super-build-down) consume those verdicts as merge signals.

**Verdict-to-tier mapping (for host skills that consume bd-smoke-jumper output):**

| Verdict | Meaning | bd-super-build-down action | bd-build-down action |
|---|---|---|---|
| 🟢 CLEAR TO MERGE | Boot + all tested profiles pass | Auto-merge (Tier 1) | Recommend merge |
| 🟡 data-caveat | Boot passes, caveats are data-only (empty states, mock data gaps) | Auto-merge with log (Tier 2) | Recommend merge, note caveat |
| 🟡 functional-caveat | Boot passes but a non-acceptance-criteria feature is broken | Escalate (Tier 3) | Recommend hold or agent fix |
| 🔴 DO NOT MERGE | Boot fails, or an acceptance-criteria feature is broken | Escalate (Tier 3) | Hold, agent fix, or close |

This mapping is the contract between bd-smoke-jumper and the host skills. A verdict is one of these four exactly, or `⚠️ auth-required` when the preview needs a login and no active session exists.

Run `../bd-shared/session-start.md` first; its printed lines open the reply. A host skill that already ran it in this session does not run it again. Then state the target PRs and the invocation context (standalone / invoked from bd-build-down / invoked from bd-super-build-down) in one line. The invocation context sets the autonomy posture.

**Done when.** Each target PR has a report comment with a verdict. Each failure is filed. Each learnings-worthy finding is in the PR's issue. The host skill has the verdicts, or the user has the cross-PR roll-up in chat.

**How long to spend.** A smoke test is finished when every acceptance criterion that a live test can check has been checked. A normal run costs about 30 seconds for Boot, one to two minutes each for API Shape and UI Render, and three to five minutes for Flow. Backend/Service takes as long as the install, the suite, and the build take. These are costs, not limits. When bd-super-build-down invokes the skill, check what decides the verdict and leave cosmetic checks out. If a step hangs (a preview that never loads, a command that never returns), stop that step. Report what was checked and what was not, with the verdict the evidence supports. An acceptance criterion that was not checked rules out 🟢.

---

## Configuration

- `{{TRACKER}}` — the issue tracker
- `{{REPO}}` — the GitHub repo, owner/name format
- `{{PREVIEW_HOST}}` — preview deploy URL pattern (e.g., `pr-{N}-{app}.{provider}.dev`)
- `{{IMPLEMENT_LABEL}}` — the label that triggers the AI coding agent pipeline. Resolved at session start per `../bd-shared/pickup-label.md`.
- `{{AUTH_PROVIDER}}` — the auth provider (e.g., Supabase Auth, Auth0, Clerk). Affects cookie/session handling in Phase 3.
- `{{INTERNAL_API_MCP}}` — optional MCP that allows direct API verification of the project's backend, more reliable than browser navigation

---

## Environment and Pipeline Context

### Reach

What a target needs depends on its surface:

- **A PR with a preview surface** needs browser tools. Without them this skill cannot test that PR. Say "smoke-testing unavailable" for it, to the host skill or to the user, and let the host downgrade its classification.
- **A Backend/Service PR** (endpoints, daemons, CLIs, orchestrator and pipeline code — see the Backend/Service profile) has no preview deploy and no browser surface. Its whole smoke runs in a shell with a checkout: unit gauntlet, local boot, protocol-level contract, real client handshake. Missing browser tools do not block it. Without a shell and a checkout, say "smoke-testing unavailable" for it.
- **An internal API MCP**, when the session has one, verifies API behaviour directly. Prefer it to browser navigation for API checks.

### Invocation context (determines autonomy)

bd-smoke-jumper behaves differently depending on who invoked it:

- **Standalone (user ran `smoke-jump ...` directly):** confirm batch scope with the user before starting. Human-assisted login is acceptable. Pause for input when needed.
- **Invoked from bd-build-down:** run inline for the current PR, return verdict to bd-build-down session. Human-assisted login acceptable via the host session's prompt. No separate confirmation needed.
- **Invoked from bd-super-build-down (autonomous):** run for the target PR without confirmation. Do not ask for human-assisted login: nobody is there to answer. If auth is required and no active session exists, return verdict `⚠️ auth-required` and let bd-super-build-down handle it (downgrade to Tier 2 per its pattern).

### The gap analysis as primary assessment

Same as bd-build-down: the AI coding agent's gap analysis comment is the implementer's own report and the map for the test. Phase 2 reads it first. The ✅ / ⚠️ / 🔧 structure drives which profiles to run and what to verify.

---

## Phase 1: Target Acquisition

**Resolve `{{IMPLEMENT_LABEL}}` (per `../bd-shared/pickup-label.md`):** Follow the procedure to resolve the pickup label — query the orchestrator MCP if bound, fall back to the project binding. Print the resolved value and its source before proceeding.

Determine which PRs to smoke-test.

**Explicit:** the user names specific PR numbers → test those.

**Batch:** the user says "all passing PRs" or similar → the open PRs on `{{REPO}}` with passing CI checks. Standalone: present the list and confirm. Invoked autonomously: proceed without confirmation.

**Auto-detect:** the user says "smoke-jump" with no args → the issues that carry the `Ready for Review` label, cross-referenced with the open PRs. These are the PRs most likely to need smoke testing. Standalone: confirm the list. Autonomous: proceed.

### Check for existing reports first

Before running tests, check if a bd-smoke-jumper report already exists on the PR:

- Look in the PR comments for one that matches the bd-smoke-jumper report format (`## 🔥 Smoke-Jumper Report`)
- If a report exists and is <24 hours old and no new commits have landed since → consume the existing report, don't re-run
- If the report is stale (>24h) or there are new commits since the report → re-run
- Note in Phase 5 whether this was a fresh run or a consumed cached report

### For each target PR, collect

- PR number and branch name
- Preview deploy URL: `{{PREVIEW_HOST}}` substituted with the PR number
- Associated tracker issue ID (from PR title or body)
- Changed files list
- The PR's **base branch** — for a grouped **child PR** (feature-branch grouping — Linear or Jira) this is a grouped branch `ai-implement/<mode>/<key>` (`feature` or `multi-issue` — same behavior, only the path segment differs), not the repo base; the preview reflects this PR's slice *on top of that branch* (see the grouping note in Phase 2)

---

## Phase 2: Intelligence Gathering

Before testing, understand what this PR actually does.

### 2a-pre. KG recon (if a KG is bound)

Before reading the gap analysis, run 2–3 queries with the resolved KG search tool (`mcp__<prefix>__<kg.searchTool>`; procedure: `../bd-shared/kg-recon.md` — advisory, hybrid-search only, silent skip when no KG), in two classes:

1. **Surface priors** — the PR's linked issue key + title: known-fragile surfaces, past failure classes, prior intent for the files touched.
2. **Operational priors for the chosen profile** — how to *run* this test class here: for Backend/Service, past boot-failure learnings (port collisions, DB-path fallbacks, env extraction gotchas); for browser profiles, past preview/auth quirks. These priors shape the test recipe itself, not just what to look at.

The report's **KG priors** section states which priors were applied and whether results confirmed or contradicted them; the same goes in any issue filed from a failure. Non-blocking.

### 2a. Read the gap analysis — and the review's open questions

Also read the PR's automated review comments. **Any open blocking question that a live test can answer becomes a test item** (e.g. "the PR self-reports failing tests — please run the suite before merging"), and the report must answer it explicitly. A smoke test that ignores a review's unresolved question wastes the cheapest chance to close it.

Find the AI coding agent's comment. Extract:

- **✅ Implemented** — what was built (verify the load-bearing ones work)
- **⚠️ Gaps / Partial** — what might be broken or incomplete (most likely to fail tests)
- **🔧 Manual Steps** — anything requiring human intervention (not testable, note only)

### 2b. Read the tracker issue

Read the issue with its relations. Extract:

- **Acceptance criteria** — the definitive test checklist; these items anchor the 🔴 vs 🟡 verdict decision
- **Workstream** — the product surface the issue belongs to; it points at what else to check (see 2d)
- **Dependencies** — if this depends on unmerged work, some features may not be testable (acceptable, document as caveat)

### 2c. Classify the changes

Based on files changed:

- **Frontend only** (components, hooks, pages) → UI Render profile
- **API route changes** → API Shape profile
- **Full stack** (both) → Flow profile
- **Migration only** → Boot test + verify affected tables via internal API MCP if available
- **Config/infra only** → Boot profile sufficient
- **Service/endpoint/CLI code with no preview surface** (orchestrator routes, daemons, pipeline components) → Backend/Service profile — runs in a shell with a checkout, browser tools not required

### 2d. Determine test profile

Every PR gets **Boot + one or two specific profiles**.

| Profile | When | What to Test |
|---------|------|--------------|
| **Boot** | Every PR | Preview deploy loads, no 5xx errors, login works |
| **API Shape** | API route changes | Key endpoints return expected HTTP status and response structure |
| **UI Render** | Frontend changes | Target pages render, key components visible, no console errors |
| **Flow** | Full-stack features | Complete user workflow end-to-end |
| **Backend/Service** | Endpoints, daemons, CLIs, orchestrator/pipeline code — no preview surface | Unit gauntlet + isolated local boot + protocol contract + real client handshake (see 4f) |

**The project's own surfaces.** The five profiles are generic. What to check on this project's surfaces comes from three places: the issue's acceptance criteria, the repo's `CLAUDE.md`, and the KG's operational priors (2a-pre). Derive the checks from those for each PR. Examples of what they look like:
- A map view → the map renders, overlays do not hide it (z-index), status markers show, filters work
- A list view → the table renders, sort and filter state hold, pagination works
- A form or config view → the fields render, validation fires, the save flow completes

### 2e. Feature-branch grouping (both trackers)

Under AI-Implement parent/child **feature-branch grouping** (`../bd-shared/feature-branch-grouping.md`), a child PR targets a feature branch, not the repo base. Two implications for what you're actually testing:

- A **child PR's** preview reflects *this slice on top of the feature branch* (the feature-in-progress), not on top of the Default Branch. Read 🟡 data/empty-state results in that light.
- When a feature is complete, the **top-of-tree `feature → base` PR** (`[ai-implement] Feature branch ready for review`) is the highest-value smoke target: smoke-test the **whole integrated feature branch** before a human merges it. bd-super-build-down dispatches exactly this before surfacing that PR for human merge.

(Applies on **both** trackers — Linear via {{IMPLEMENT_LABEL}}, Jira via a non-empty `AI-Implement Status` + matching `AI-Implement Repo` field; "terminal" = Linear Done/Cancelled or Jira `statusCategory` = done or `AI-Implement Status` = `Merged`. See `../bd-shared/feature-branch-grouping.md`.)

---

## Phase 3: Authentication

The preview deploy requires login.

### 3a. Active browser session (preferred)

Navigate to the preview deploy. If it loads a dashboard, the session is already logged in: go to Phase 4. If it redirects to login, go to 3b.

### 3b. Human-assisted login (context-dependent)

**Standalone invocation:** Notify the user: *"I need to log in to the preview deploy at {preview URL} to run smoke tests. Can you log in via the browser and let me know when you're ready?"* Wait for confirmation.

**Invoked from bd-build-down:** Prompt via the host session — the user is already engaged. Same wait-for-confirmation pattern.

**Invoked from bd-super-build-down (autonomous):** Do not prompt. Return verdict immediately:
```
⚠️ AUTH REQUIRED — PR #{N}
No active browser session for the preview deploy, and bd-super-build-down is running
autonomously. Smoke test skipped. Recommend host downgrade this PR's classification
(Tier 1 candidates → Tier 2 with smoke-test-skipped note).
```
bd-super-build-down's Phase 3 already handles this case.

### 3c. Auth provider details

Per the project's `{{AUTH_PROVIDER}}`, sessions may not carry across different PR subdomains — check per PR. (Example: Supabase Auth uses chunked `sb-[project-ref]-auth-token` cookies that may need re-login on a different preview subdomain.)

---

## Phase 4: Test Execution

Run the profile determined in Phase 2d. Every PR gets Boot; additional profiles are additive. Each profile below says what it has to establish. How to drive the browser or the shell to establish it is yours to choose.

### 4a. Boot Profile (every PR)

Boot passes when all of these hold:

- The preview URL answers with HTTP 200, not 5xx, and the page content loads (not blank, not an infra error page)
- Login works, per the Phase 3 outcome
- After login, the dashboard or home page loads and the navigation renders with its expected menu items
- The browser console shows no errors on those pages (a silent failure shows there first)

**A Boot failure stops the test for that PR.** Nothing after it can be trusted. Record the failure, post the PR comment with verdict 🔴, and file the tracker issue.

### 4b. API Shape Profile

For PRs that touch API routes. Call the endpoints directly through the internal API MCP when the session has one; it is more reliable than browser navigation. Otherwise open the preview's API route in the browser and inspect the response.

It passes when:
- The HTTP status is right (2xx for success endpoints, the appropriate error code for error cases)
- The JSON response shape matches the expected structure
- There is no 500, no NotImplementedError, and no empty response where data is expected

### 4c. UI Render Profile

For PRs that touch frontend. The affected pages come from the changed files and the acceptance criteria.

It passes when:
- The target components render on each affected page
- The rendered output shows no "undefined", no "null", and no error boundary
- A page with complex layout looks right in a screenshot
- The browser console shows no errors

### 4d. Flow Profile

For full-stack features. Take the flow from the acceptance criteria and walk it as a user would: navigate, fill forms, click.

It passes when each step produces its expected result, in the UI feedback and in the backend state (through the internal API MCP, or the API Shape fallback).

### 4e. Project surfaces

Run the checks that 2d derived for this project's own surfaces. Base them on the failure modes those surfaces are prone to.

### 4f. Backend/Service Profile

For PRs whose surface is a service, endpoint, CLI, or pipeline component with no preview deploy. Runs entirely in a shell with a checkout; "Boot" here means the service boots locally on the PR branch. Order matters — each stage gates the next:

1. **Clean checkout** — `git worktree` of the PR branch + a clean install (`npm ci` or equivalent) so the lockfile the PR shipped is what's tested. Never reuse the main checkout's dependency tree.
2. **Unit gauntlet** — the full test suite + typecheck on that checkout. This also settles any review question about test status (2a).
3. **Isolated boot** — boot the service with state and side-effects isolated: scratch DB/data paths (explicitly exported — a missing path env silently falls back), a fresh port, background/polling loops idled (long intervals or empty config), and secrets extracted per the project's rules (grep from env files, never `source`). A process that must outlive the shell needs `nohup … & disown`. A boot failure stops the test, verdict 🔴.
4. **Contract tests** — exercise the endpoint's documented contract directly (`curl` or the project's client): every auth/error mode (uniform failure bodies where the spec demands them), then the happy-path protocol round-trip.
   **When the PR's claim is about VCS/git semantics** (clone shapes, fetch refspecs, merge capability, shallow/single-branch behavior), a live throwaway-repo fixture that replays the shipped commands is required, not optional — mocked unit tests assert the *commands issued* and are structurally blind to what git actually does with them. Observed live: a PR whose 2,219 mocked tests were green shipped a base-branch fetch that never created the remote ref in a real `--depth 1 --branch` (implied `--single-branch`) clone; a five-line fixture caught it and verified the fix in the same sitting.
5. **Real client handshake** — when the surface speaks a standard client protocol, finish with the actual client, not just raw requests (e.g. MCP: `claude mcp add --transport http …` then `claude mcp list` → ✔ Connected). Acceptance criteria phrased as "client X connects" are only satisfied by client X.
   **When the deliverable is an artifact** (a Docker image, a bundled binary, a published package — anything with its own dependency-resolution or packaging step), build and run the *actual artifact*, not just the source tree. A green source suite says nothing about what a fresh `docker build` / `pip install` / `npm install` resolves at package time. Observed live: a sidecar image whose source tests all passed shipped an unbounded `mcp>=1.2` pin that resolved to a new major on any fresh install — the module the code imported no longer existed, so every future image build would have failed. Only a real `docker build` + `docker run` surfaced it (and confirmed the fix). Populate the artifact per the PR's own operator procedure and verify its documented degraded/failure modes actually degrade.
   **Boots ≠ works — assert the artifact actually serves, not just that it starts.** A data-serving artifact can boot healthy, pass a connect/health check, and even list its tools — while serving an *empty* dataset. Run a real query and assert a **non-empty, correct result**, not just HTTP 200 / "connected". Observed live: a KG sidecar image booted, was "ready", and answered `tools/list` — but returned zero search results because the graph data (`out/graph.trig`) was gitignored and the clone never got it; the fix was a materialize step, and only inspecting the built image's data dir + running a real query caught it. The preceding boot/connect checks would all have passed. An even subtler variant on the *same* deploy: the graph was present and loaded (10k triples), raw standard-vocabulary queries worked, `tools/list` worked — but every domain query returned empty because one config file (pinning the IRI namespace) wasn't copied into the image, so the code queried the wrong namespace. Data present + service up + tools listed, still zero results. A real query with a **non-empty assertion** is the only check that fails here.
6. **Teardown** — kill the service, remove the worktree and any client registrations.

---

## Phase 5: Results Reporting

### 5a. Verdict determination

Apply the verdict criteria from the top of this skill:

- **🟢 CLEAR TO MERGE** — Boot passes, all tested profiles pass or show only cosmetic issues
- **🟡 data-caveat** — Boot passes, caveats are demo data gaps, empty states for missing mock data, features depending on unmerged PRs
- **🟡 functional-caveat** — Boot passes but a feature (outside the acceptance criteria) is broken
- **🔴 DO NOT MERGE** — Boot fails, or a feature *in* the acceptance criteria is broken

The difference between 🟡 data-caveat and 🟡 functional-caveat is load-bearing: bd-super-build-down merges on the first and escalates on the second. Be precise.

### 5b. PR Comment

Post the report as a PR comment. Post autonomously — this is an informational artifact, not an action on the code.

```
## 🔥 Smoke-Jumper Report — PR #{number}

**Surface tested:** {preview URL | local boot of the PR branch (port, state isolation) for Backend/Service}
**Tested:** {timestamp}
**Auth:** {active session / human-assisted / skipped-auth-required / n-a — endpoint's own auth contract under test}
**Invocation:** {standalone / from bd-build-down / from bd-super-build-down}

### Boot
{✅ PASS | ❌ FAIL: {error details}}

### {Profile Name}
{✅ PASS | ⚠️ PARTIAL | ❌ FAIL}
{Details}

### KG priors
{Which priors were applied, and whether the results confirmed or contradicted them. Omit the section when no KG is bound.}

### Not checked
{Each acceptance criterion or review question that was not checked, with the reason. Omit the section when there is none.}

### Summary
**Verdict:** {🟢 CLEAR TO MERGE | 🟡 data-caveat | 🟡 functional-caveat | 🔴 DO NOT MERGE}

{One-sentence summary}

{For 🟡 — specify which caveat bucket and why}
```

**Never wrap the agent mention in backticks** in the report (same rule as bd-build-down — protects mention detection).

### 5c. Tracker issues for failures

For each ❌ FAIL (whether 🔴 verdict or 🟡 functional-caveat with a specific broken feature):

Re-resolve `{{IMPLEMENT_LABEL}}` per `../bd-shared/pickup-label.md` before assigning the label to any filed issue.

- **Title:** `Smoke test failure: {description} (PR #{N})`
- **State:** `Todo` with `{{IMPLEMENT_LABEL}}` if the fix is well-scoped; `Backlog` if it needs planning. These are Linear terms. On Jira, follow `../bd-build-down/trackers/jira.md` § Follow-up filing
- **Labels:** `Bug`, plus workstream label
- **Priority:** Urgent if boot failure, High if acceptance-criteria feature broken, Medium otherwise
- **Dependency link:** Reference the source PR's issue as `relatedTo`
- **Body:** the canonical template in `../bd-shared/issue-body.md`, with a `## Files` section that lists the files the fix changes. The orchestrator's overlap guard reads that section

File autonomously, without asking. A failure that nobody filed is a failure that nobody fixes.

### 5d. No session-summary issue

Do not file a session-summary issue, not even for a multi-PR session. Each PR's report stays on the PR. Fold each learnings-worthy finding into that PR's issue as its build-down learnings comment (`../bd-shared/learnings-comments.md`) — the issue copy is the one the KG can see. Give the user the cross-PR roll-up (verdicts, issues filed, auth notes, merge order) in chat.

---

## Coordination with Host Skills

### bd-smoke-jumper ↔ bd-build-down

- bd-build-down can invoke bd-smoke-jumper per-PR during triage
- If bd-smoke-jumper has already run (<24h, no new commits), bd-build-down consumes the existing report
- bd-build-down's verdict interpretation is less strict than bd-super-build-down's — 🟡 functional-caveat can still recommend merge with the user's approval if the feature is out-of-scope for this PR

### bd-smoke-jumper ↔ bd-super-build-down

- bd-super-build-down runs bd-smoke-jumper on every merge candidate
- bd-super-build-down strictly applies the verdict-to-tier mapping in the table at the top
- If bd-smoke-jumper returns `⚠️ auth-required`, bd-super-build-down downgrades the PR to Tier 2 with a skipped-smoke note. It reports the PR and does not merge it
- If bd-smoke-jumper cannot test a PR (no browser tools for a preview surface), bd-super-build-down downgrades that Tier 1 candidate to Tier 2, reports it without merging it, and proceeds with the others

### bd-smoke-jumper ↔ bd-summit-push

- bd-summit-push predicts risks via static analysis; bd-smoke-jumper verifies them at runtime
- If bd-summit-push flagged a PR as high-risk in its manifest, bd-smoke-jumper adds extra attention to those specific areas in Phase 4
- bd-summit-push Mode 2 (Mid-Push) can note "bd-smoke-jumper verdict pending" for a PR and let the verdict determine merge sequencing

---

## Conventions

### PR comment conventions

- Never wrap the agent mention in backticks
- Always include the preview URL tested
- Keep verdicts consistent: 🟢 / 🟡 data-caveat / 🟡 functional-caveat / 🔴
- Include invocation context so host skills can parse correctly

### Common failure patterns

| Symptom | Likely Cause | Action |
|---|---|---|
| Preview returns 502/503 | Infra machine not started | Wait 30s, retry. If still down, note as infra issue (not code defect). |
| Login redirects in a loop | Auth provider misconfig on preview | Verdict ⚠️ auth-required. Let host skill handle. |
| Page loads but components blank | Frontend built but API errors | Check console errors and API endpoints separately. Usually a 🔴. |
| Empty lists/tables | Demo data gap, not code bug | 🟡 data-caveat. |
| "Not found" on linked-detail pages | Mock data IDs don't exist in DB | 🟡 data-caveat — not a code defect. |
| Feature not showing | Depends on unmerged PR | 🟡 data-caveat with dependency note. Don't block merge. |
| Console errors on page load | Could be either — check severity | Investigate; if related to acceptance criteria → 🔴, else → 🟡 functional-caveat. |
| VCS-behavior PR: unit suite green, but the claim untested against real git | Mocked tests assert issued commands, not git semantics | Backend/Service 4f: run the live throwaway-repo fixture before any verdict; a green suite alone never clears a VCS-semantics claim. |
| Artifact PR (Docker image, package): source tests green | Source suite never exercises package-time dependency resolution | Backend/Service 4f: `docker build`/`pip install`/etc the real artifact and run it; an unbounded version pin can resolve to a breaking major that no source test sees. |
| Service boots + connects + lists tools, but a query returns nothing | Boots ≠ serves — the data/asset the service reads may be absent (gitignored, unbaked, wrong path) | Backend/Service 4f: assert a real query returns a **non-empty, correct** result, not just health 200 / "connected". |

---

## What does not bend

1. **Verdicts are a contract.** Host skills rely on the four-verdict table — 🟢, 🟡 data-caveat, 🟡 functional-caveat, 🔴. Be precise.
2. **Every PR gets Boot, and a Boot failure stops the test for that PR.** Nothing after a failed boot can be trusted.
3. **Autonomy matches invocation context.** Standalone confirms. bd-build-down prompts. bd-super-build-down proceeds or returns auth-required.
4. **Re-use fresh reports.** Don't re-run a smoke test <24h old with no new commits.
5. **Failures are filed, without asking.** If bd-smoke-jumper found it, the tracker gets it.
6. **An unchecked acceptance criterion rules out 🟢.** Name it in the report.
