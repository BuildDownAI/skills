# Build-Up — Jira Tracker Adapter

**Shared by `bd-build-up` and `bd-mega-build-up`.** Both skills delegate every tracker-touching action to this file when `{{TRACKER}}` is `jira`. Section names match the seam references in each skill exactly.

Sections marked **(mega only)** describe artifacts plain `bd-build-up` does not produce.
Everything else applies to both.

> **The trigger is a field, not a label.** A Jira issue carrying the `AI-Implement` label but **without `AI-Implement Status = Ready`** is never picked up by the pipeline. This is the single most common Jira filing mistake.

> **The only values you ever set by hand are `Ready` or `Plan Approved`.** `Planning`, `Implementing`, and `PR Ready` are **orchestrator-owned** lifecycle states — the pipeline writes them as it works an issue. `Plan Approved` is the human action that starts implementation when the mapping's `autoApprovePlans` is `false` (see the state machine in **MCP & discovery**). Hand-setting an orchestrator-owned value (e.g. filing an issue at `Planning`) **hides the issue from pickup** (it fails the dispatch predicate), so it never runs. To hold an issue back, leave the field **unset** and sequence with `Blocks` links — never park it in an intermediate status.

## MCP & discovery

Run `../../bd-shared/session-start.md`. The Atlassian connector is the one found in step 4 (by its `searchJiraIssuesUsingJql` tool). `tracker.team` from the binding is the mapping's key on the orchestrator, not a Jira project key, and no orchestrator tool shows the mapping's scope JQL, so the project to file into is the container epic's (**Container**). With no epic yet, ask once per session for the project key, offering `tracker.team` when a visible project has that key, and remember the answer.
**Tools and operations.** Every Jira call these skills make is in the table below, by its Atlassian MCP v2 name; the other files name a call by what it does and point here. Claude's Atlassian connector, which installs v2, offers some calls as tools of their own and the rest as operations: its `discover` finds an operation's inputs, and `executeRead` (a read) or `executeWrite` (a create or update) runs it, taking `name`, `cloudId` (from `getAccessibleAtlassianResources`) and `inputs`. On v2, a call that is not a tool in the session is an operation, run that way.

| Call | v2 name | On Claude's Atlassian connector |
|---|---|---|
| Search issues by JQL | `searchJiraIssuesUsingJql` | tool |
| List the sites, each with its `cloudId` | `getAccessibleAtlassianResources` | tool |
| List the projects | `listJiraProjects` | operation, `executeRead` |
| Read an issue, with its custom fields by name and its links (`view: "evidence"`) | `getJiraIssue` | tool |
| Create an issue | `createJiraIssue` | tool |
| Edit an issue's fields | `editJiraIssue` | tool |
| List an issue's comments, each with its id | `listJiraIssueComments` | tool |
| Add a comment, or edit one in place | `addOrEditJiraIssueComment` | tool |
| Attach a file to an issue | `uploadAttachmentToJiraIssue` | operation, `executeWrite` |
| List a project's issue types | `listJiraProjectIssueTypesMetadata` | operation, `executeRead` |
| Read an issue type's create fields | `getJiraIssueTypeMetaWithFields` | operation, `executeRead` |
| Link two issues | `createJiraIssueLink` | operation, `executeWrite` |
| List the transitions an issue can take now | `listJiraIssueTransitions` | operation, `executeRead` |
| Move an issue through its workflow | `transitionJiraIssue` | tool |

**On v1**, which Atlassian moves to v2's tools on March 1, 2027, each call above that v1 offers is a tool of its own under v1's name, and its inputs and answers can differ from v2's: find it with ToolSearch by what it does (`jira search jql`, `jira list projects`, `jira create issue`, `jira add comment`, …). v1's published tool lists show no call to link two issues, which § Dependencies covers. Only Atlassian's own server is supported; a community Jira server's tools have other names.
The MCP covers both Jira and Confluence; this adapter uses Jira only.

**State machine for `AI-Implement Status`:**
`Ready → Planning → Awaiting Approval → Plan Approved → Implementing → PR Ready → Merged`

`Awaiting Approval` appears only when the mapping's `autoApprovePlans` is `false` (check `list_projects` — the default is `true`, so most deployments skip it). When `autoApprovePlans` is `false`, a finished plan sets `Awaiting Approval`; a person then sets `Plan Approved` to start implementation. The values a person ever sets are **`Ready`** and **`Plan Approved`** (the latter only on a mapping whose `autoApprovePlans` is `false`). All other values are orchestrator-owned.

## Container
The container is a **Jira Epic** under a fixed Jira project (e.g. epic `PROJ-1234` in project `PROJ`). Jira forbids epics-under-epics, so every bd-build-up issue is a flat child with `parent = <epic key>`. Resolve or confirm the epic key with the operator at session start; do not create a new project. If no epic exists for this bd-build-up, create one Epic-type issue in the project and use it as the parent.

The Epic is a long-lived **tracking container** and MUST stay **un-designated** — never set `AI-Implement Status` on it. Grouping is opt-in *below* the Epic: to run a cohesive subset as a feature node, promote it into a designated **Story with designated sub-task children** (see **Feature-node grouping**). Designating the Epic itself would collapse the entire epic into one feature branch — an anti-pattern, not an option.

## Doc home (mega only)
The **repo** is the home for the grill's decisions — ADRs in `{{ADR_DIR}}`, terminology in `CONTEXT.md` (see `../decision-docs.md`). Jira carries a pointer to them, not a second copy. There is no Confluence step.

Add a `Design Decisions` section to the container epic's description holding a short index: one line per ADR written for this build-up, each with its repo path, its one-line decision statement, and a permalink to the file on the default branch. Add any glossary terms this build-up introduced. Note in the epic description that the ADRs in the repo are authoritative.

## Overlap scan
Run the shared Backlog Overlap Scan (`../overlap-scan.md`) with JQL:
- **Keyword:** `project = <PROJ> AND (summary ~ "<term>" OR description ~ "<term>")` across all statuses (do **not** filter to open — stale Backlog issues are the ones that get missed).
- **Label/component:** `project = <PROJ> AND labels = "<label>"`.
- **Container:** `parent = <epic>` to list the epic's existing children.
- **File-path:** `description ~ "<path>"` for paths Phase 1 identified.
Feed every hit into the core's classification table.

## Pickup trigger
On Jira, the pickup signal is the `AI-Implement Status` field, not a label — see `../pickup-label.md` rule 5.

To make Wave-1 issues get picked up, every one must satisfy the orchestrator mapping's poll: `(<mapping JQL>) AND cf[NNNNN] in (Ready, "Plan Approved")` (where `cf[NNNNN]` is the `AI-Implement Status` field's numeric id — see **Field discovery** below) **and** the `AI-Implement Repo` field equals the mapping's Repo Field Value (a blank value means the project's own `owner/repo` — confirm with the operator if unsure).
Concretely, on create:
1. Set **`AI-Implement Status` = `Ready`**.
2. Set the **`AI-Implement Repo` field** to the mapping's Repo Field Value. If the Repo Field Value is blank, use the project's `owner/repo`. No orchestrator tool shows the value, so confirm it with the operator once per session.
3. Ensure the issue satisfies the mapping's **scope JQL** (commonly the project + the `AI-Implement` label + the epic parent). No orchestrator tool shows the JQL either, so confirm the live scope with the operator.

### Field discovery
Before writing any JQL that references `AI-Implement Status` or `AI-Implement Repo`, find each field's numeric id in Jira's create metadata:

1. Read the create metadata for the project and issue type with `getJiraIssueTypeMetaWithFields` (§ MCP & discovery), passing `requiredFieldsOnly: false`, since by default it lists required fields only; it takes the issue type's id, which `listJiraProjectIssueTypesMetadata` lists.
2. Find the entry whose `name` equals `AI-Implement Status` exactly. Extract the numeric id from its `fieldId` (`customfield_NNNNN` → use `NNNNN`).
3. Use `cf[NNNNN]` in all JQL references to that field.
4. Repeat for `AI-Implement Repo`.

If no field has that name, the field is off that issue type's create screen, which is all the create metadata lists, or the mapping names it by an override. Ask the operator to put both fields on the create screen of every issue type this skill files into, since Claude's Atlassian connector sets a field by name only when that screen has it. Until then, set the field by id (`{ "customfield_NNNNN": { "value": "Ready" } }`), taking the id from an issue that already has the field set (`getJiraIssue` with `view: "evidence"` maps each set field's name to its id) or from the operator. Jira takes a field set by id while it is off the screen only when the field is associated with that project and issue type; if Jira refuses the id too, ask the operator to associate the field with them. Do **not** guess: a scan on the wrong field reports an empty queue and no error.

## Wave staging
The release rule is `../pipeline.md` § Wave release. In Jira terms:
- **Feature-branch tree:** every agent-routed issue `AI-Implement Status = Ready` at filing, the Story first, then every sub-task. The `Blocks` links hold each one until its blockers are done.
- **Standalone wave 1:** `AI-Implement Status = Ready` (see Pickup trigger).
- **Standalone wave 2+:** create with `AI-Implement Status` **unset** — literally empty, not `Planning` or any other placeholder (those are orchestrator-owned, so the issue would never run). The pipeline ignores an unset field. A session sets it `Ready` when every blocker is done.
- Pilot-first sequencing (`../pipeline.md`) maps to: file all siblings but set `AI-Implement Status = Ready` on **only the pilot**; leave the rest unset until the pilot's PR lands, then set them `Ready`.

## Architect routing
Create the issue assigned to the architect with `AI-Implement Status` **unset** so the pipeline never picks it up. Do not rely on the label for exclusion — the Status field is the gate.

## Dependencies
Create a Jira **"Blocks" issue link**. For "Issue B blocked by Issue A", create the link so that **A is the inward (blocker) issue and B is outward** — i.e. "A blocks B". The pipeline (`isBlockedByIncomplete`) skips an issue that has an inward "Blocks" link to an issue that is neither `done` nor at `AI-Implement Status` = `Merged`. Get the direction right or the dependency will not serialize.

**The exact call.** The link is `createJiraIssueLink` (§ MCP & discovery). Its inputs are `linkType`, `inwardIssue` and `outwardIssue`, and with `linkType: "Blocks"` the inward issue blocks the outward one. Do not translate them through "blocks"/"is blocked by" prose in your head:

```
executeWrite({ name: "createJiraIssueLink", cloudId: "<cloudId>", inputs: { linkType: "Blocks", inwardIssue: "<BLOCKER>", outwardIssue: "<BLOCKED>" } })
# "PROJ-124 is blocked by PROJ-123":
executeWrite({ name: "createJiraIssueLink", cloudId: "<cloudId>", inputs: { linkType: "Blocks", inwardIssue: "PROJ-123", outwardIssue: "PROJ-124" } })
```

A connector with no link call cannot make the link: ask the person to add each "Blocks" link in Jira, naming the blocker and the blocked issue, then verify it as below.

**Verify every link you create, before filing anything that depends on it.**
Fetch the *blocked* issue with its links (`getJiraIssue` with `view: "evidence"`); the blocker must appear under `inwardIssue` on a `Blocks` entry. If it appears under `outwardIssue`, the link is backwards — and the *blocker* is now the one that will not dispatch.
There is no MCP tool to delete a link; a backwards link has to be removed in the Jira UI, so a wrong direction costs a human round-trip.

The failure looks like this: the issue sits at `Ready` for polls on end with no run, and the orchestrator log says `[jira] Skipping PROJ-NNN: blocked by an incomplete issue`. Observed 2026-09-09: four links created backwards held the one issue that was meant to unblock the whole chain.

> Default link-type name is "Blocks". An instance that renamed it will fail open (the issue dispatches as if unblocked) — confirm the link type name if dependencies don't hold.

## Required create fields
Jira create demands more than Linear. Always provide: `project`, `parent` (epic), issue type (see Issue type), `summary`, `description`, `priority`, the `AI-Implement Repo` field, `AI-Implement Status` (for Wave 1), and labels (`AI-Implement` + any sync key). Custom-field IDs are **instance-specific**: discover them by name (see **Field discovery**), since no orchestrator tool shows the mapping's overrides. Never hardcode field IDs in a filed issue.

Each Jira instance may require additional fields on create. If a create call fails citing a required field, ask the operator for the value and retry — do not guess.

## Issue type
Derive from the work kind: **Feature → Story · Improvement → Task · Bug → Bug.**

## Issue URL
`{siteUrl}/browse/{KEY}` (e.g. `https://<your-workspace>.atlassian.net/browse/PROJ-123`).
Use this for the human "reference design context" link in issue bodies.

## Status check
For Status Check Mode: list the epic's children (`parent = <epic>`), group by `AI-Implement Status`, surface blockers via "Blocks" links. When asked "where's the design?", read the epic description's `Design Decisions` index and follow it to the ADRs in the repo.

## Red flags (Jira-specific)
- **Filed with the `AI-Implement` label but no `AI-Implement Status = Ready`.** → Never picked up. Set the Status field.
- **Filed with `AI-Implement Status = Planning` (or `Implementing`/`PR Ready`).** → Orchestrator-owned states. The issue is invisible to pickup, so it never runs, and under a grouping parent it holds the parent forever. Human-set values are `Ready` and `Plan Approved` (the latter only when the mapping's `autoApprovePlans` is `false`).
- **Feature-node child filed without `AI-Implement Status` set, or with the wrong `AI-Implement Repo` value.** → **Outside the group**, yet it **holds its parent**: the orchestrator never dispatches it into the tree, and once the designated children are done, the parent's closing work and the roll-up wait while it is open (`../feature-branch-grouping.md` §3). Designate every intended child (non-empty Status + matching Repo), and file work that should not hold the tree outside it. "It's just a sub-task" and "the epic groups it" are the rationalizations that cause this.
- **`AI-Implement Status` set on the container Epic.** → Collapses the whole epic into a single feature branch. Keep tracking Epics un-designated; designate the Story feature node instead.
- **Issue description rendered as raw markdown.** → Jira uses ADF; rely on the MCP's markdown conversion and **verify rendering on the pilot issue** before filing the wave.
- **Hardcoded custom-field IDs.** → Instance-specific; discover them by name (see **Field discovery**). Never hardcode.
- **"Blocks" link created in the wrong direction.** → `inwardIssue` is the blocker, `outwardIssue` is the blocked issue. Fetch the blocked issue's `issuelinks` after every link and confirm the blocker is under `inwardIssue`; a backwards link needs the Jira UI to delete.

## Feature-node grouping

Jira reached feature-branch parity with Linear in AI-Implement #64. The shape is identical; only designation and hierarchy differ.

**Designation is a field, not a label — and there are two predicates. Keep them separate:**
- **Group designation** (counts toward grouping — gates its parent, joins the ancestor chain, rolls up, can be an auto-merge parent) = `AI-Implement Status` **set to any non-empty value** *and* `AI-Implement Repo` = the mapping's Repo Field Value. This is **broader** than dispatch: a child already at `Implementing` / `PR Ready` / `Done` is *still designated*, so a parent whose designated children are all terminal is **feature-node-ready**, not "none designated → skip", once no child without designation is still open.
- **Candidate dispatch** (worked *this* poll) = `AI-Implement Status` ∈ {`Ready`, `Plan Approved`} + Repo match. Do **not** tell operators grouping needs Status = Ready — Ready is only for this poll's dispatch.

The "any non-empty value" designation predicate describes how the orchestrator **reads** state — children it has already advanced to `Planning`/`Implementing`/`PR Ready` stay designated. It is **not** a menu of values you may write: when *you* designate an issue by hand, set **`Ready`** (or leave the field unset for a held issue, with `Blocks` links doing the sequencing). `Plan Approved` is also human-settable but only when the mapping's `autoApprovePlans` is `false` and a finished plan is awaiting approval. Hand-parking a child in `Planning` to "designate without dispatching" hides it from pickup *and* holds its parent forever: a designated child that never runs never finishes.

**Terminal** = `fields.status.statusCategory.key === 'done'` (Done/Closed + Won't-Do/Cancelled), or `AI-Implement Status` = `Merged`, which the orchestrator sets when the issue's PR merges.
**Hierarchy** = `effectiveParentKey = native parent ?? Epic Link` (classic Epic Link is the best-effort fallback).

**Canonical shape: a designated Story with designated sub-task children, under an un-designated tracking Epic.** The Story owns `ai-implement/feature/<slug(STORY-KEY)>`; its designated sub-tasks PR **into that branch**, not the Default Branch; the Story's own closing work is `Blocks`-linked from all its sub-tasks and runs **last** on the same branch. When the sub-tasks are all terminal, the Story is the top of the tree → its feature branch → the single human-gate PR `[ai-implement] Feature branch ready for review`. The Epic stays un-designated, which halts the ancestor walk at the Story — so the Epic is never a feature branch.

**Multi-issue mode.** A Story whose **description** carries a **fenced** `# ai-implement.yml` block with `feature_branch.mode: "multi-issue"` owns `ai-implement/multi-issue/<slug(STORY-KEY)>` instead — for grouping *otherwise-unrelated* issues as one reviewable unit. Identical to the above except the branch path segment; the `AI-Implement Status` / `AI-Implement Repo` designation and Epic rules are unchanged.
Write examples as `# ai-implement.yml (example)` (a bare marker is stripped from that issue's spec).

**Two sub-task prerequisites (config, not code — the provider hardcodes no issuetype filter):**
1. **Field context:** `AI-Implement Status` and `AI-Implement Repo` must be available on the **sub-task** issue type, or sub-task children cannot be designated.
2. **Scope JQL:** the mapping's scope JQL must **not** exclude sub-tasks (no `issuetype != Sub-task`, no Story/Task/Bug-only allowlist). Otherwise designated sub-tasks are *discovered* as gating children but never *dispatched* onto the feature branch — the group hangs.

**Nesting:** Story + sub-tasks is a single-level group (sub-tasks can't have children). Deeper recursion needs team-managed native Story→Story parenting; classic Jira can't parent Story-to-Story, so classic instances use multiple independent single-level feature-node Stories under one tracking Epic. Both are fine
— the orchestrator caps chains at depth 5 regardless.

**Build the whole tree first, then designate it in one pass, parent first.** Create every child and wire every `parent` link and every `Blocks` link. Then designate the **parent**, then every child. The two races this order avoids are in `../pipeline.md` § Designation order.

**Roll-ups (shared):** an internal roll-up (parent is itself a feature node) is a direct `git merge`, **no PR**, with an identifier-free commit so GitHub-for-Jira / Smart Commits don't auto-close the parent early. A **roll-up conflict** surfaces as a child that is terminal but whose work is missing from the parent feature branch — resolve with a manual `git merge`, never `@agent`. The top-of-tree `feature → base` PR is the human gate, never auto-merged.

**Failure-mode split:** the gating-children query fails **closed** (a transient Jira error defers the whole candidate batch that poll, so a feature-node parent never dispatches closing work onto base ahead of its children); the branch-targeting ancestor walk fails **open** (nesting collapses — a leaf targets the Default Branch, a feature node still gets its own branch cut from the Default Branch, only losing its position under any ancestor).

Full model: `../feature-branch-grouping.md`.
