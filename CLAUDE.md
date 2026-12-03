# Project configuration

The orchestrator and the tracker are claude.ai connectors; the skills resolve this repo's binding from `get_project_binding` at session start.

This repo's skills (bd-build-up, bd-build-down, bd-summit-push, etc.) help a human plan work — decomposing objectives into issues and driving them. They reference external services through `{{PLACEHOLDER}}` tokens. This file binds those placeholders to the concrete tools for **this** project.

## AI-Implement label handoff — testing orchestrator

The skills don't run inside AI-Implement; they file issues that it later picks up. This binds that handoff.

- **`{{IMPLEMENT_LABEL}}`:** `AI-Implement` (the label a finished issue gets so the orchestrator implements it; the orchestrator's value wins when the orchestrator MCP is bound)
- **Pickup target:** AI-Implement **testing** instance (not production) — admin UI at `https://ai-implement-testing-orchestrator.fly.dev/admin#projects`
- **Team it polls:** `BDS` — so labeled BDS issues are safe to experiment with; they do not touch the production AI-Implement backlog (team AI-Implement / AII-*).
- **Feature-branch grouping behaviour** the skills must respect (parent/child feature nodes, child PRs into `ai-implement/feature/<key>`, internal roll-ups vs the top-of-tree human-gate PR): see `plugin/skills/bd-shared/feature-branch-grouping.md`.

## GitHub repo — `{{REPO}}`

- **`{{REPO}}`:** `BuildDownAI/skills`
- **GitHub MCP:** `github` — add to `.mcp.json` if PR operations are needed (e.g. for bd-build-down runs against this repo's own PRs)

## AI coding agent — `{{AGENT_MENTION}}`

- **`{{AGENT_MENTION}}`:** `/ai-implement` (comment trigger that re-runs Claude Code in gap-fill mode on a PR)
- **`{{CODING_AGENT}}`:** AI-Implement testing instance (same as the handoff target above)

## Decision records — `{{ADR_DIR}}`

- **`{{ADR_DIR}}`:** `docs/adr/` — bd-mega-build-up's grill writes ADRs here, and terminology into a root `CONTEXT.md`. These are committed; they are canonical reference, not session working notes. (The old `{{PLAN_DIR}}` binding retired with the implementation-plan phase.)

## Skill authoring rules

Every new or changed `SKILL.md` must declare `metadata.client` and `metadata.requires` in its frontmatter and call `../bd-shared/session-start.md` first; a change that moves a step onto the shell, git, a local checkout, or a browser must update the declaration in the same PR (see `docs/adr/0003-every-skill-declares-its-client-and-required-tools.md`). A `description` never contains `<` or `>`; the claude.ai plugin upload rejects it.

**Nothing in this public repository names a client.** For a company, workspace, Jira project or issue key, site hostname, connector or repository, skill text and its examples use a placeholder (`PROJ-123`, `<your-workspace>.atlassian.net`, `atlassian-<workspace>`, `<owner>/<repo>`) or one of our own names (`BuildDownAI`, our Linear team keys). Plugin checks fails the usual shapes of these under `plugin/` when they are neither: a Jira-style key, a Jira project key in JQL, an Atlassian site host, an `atlassian-` or `linear-` connector name, and a GitHub owner in a URL or before one of our repositories. Anything else, a company name above all, has no shape it can test, so a reviewer reads each proper noun a change adds and flags any that is neither a placeholder nor ours.

## Build verification — `{{BUILD_CMD}}`

- **`{{BUILD_CMD}}`:** *(not applicable — this repo contains skill definitions and shell scripts only; no compile or test step)*

## Preview deployment — `{{PREVIEW_HOST}}` / `{{AUTH_PROVIDER}}`

- *(not applicable — this repo has no preview deployments; bd-smoke-jumper is not used here)*

## Releasing

`testing` and `main` have different jobs. Keep the branch-specific rules below separate.

### The version — set once per release

- **No PR into `testing` sets a version.** `plugin/.claude-plugin/plugin.json` carries none, and neither does the `builddown-dev` catalog entry, so Claude Code takes Dev's version from the commit and every merge to `testing` reaches Dev installs on their next update. A version in either place would hold every Dev install on one copy; Plugin checks fails a PR that adds one.
- **A release's number is chosen when it is cut** and lives in one place: the `builddown` catalog entry's `version`, beside its `ref` ([Cutting a release](#cutting-a-release), step 3).
- **The major follows AI-Implement's major.** Skills 2.x are for AI-Implement 2.x. A change that would break the skills' users ships first as a deprecation in a minor, the old path still working with a notice, and is removed at AI-Implement's next major. When AI-Implement takes a major the skills do not need, the skills take it too.
- **Minors and patches are the skills' own.** A minor is new capability or a deprecation; a patch is fixes only. Each release's notes name the lowest AI-Implement version it needs, and a skill that needs a newer orchestrator tool checks for it by name first and names the AI-Implement version that adds it.
- Why this model, and what it replaced (a patch bump in every PR): [ADR 0004](docs/adr/0004-the-skills-major-follows-ai-implements-and-only-releases-carry-a-number.md).

### The catalog — the same file on both branches

- `.claude-plugin/marketplace.json` is byte-identical on `testing` and `main`. Its `builddown` entry (Stable) pins `git-subdir` `ref` to the release tag and, from v2.0.0 on, carries the release number in `version` (v1.4.0's number is in that tag's own `plugin.json`). Its `builddown-dev` entry (Dev) uses `ref: testing` and carries no `version`. Keep the URL explicit: `https://github.com/BuildDownAI/skills.git`.
- It changes only in a release's catalog PR on `main` (step 3 below), and the back-merge (step 4) carries the change to `testing`. A PR into `testing` leaves it alone, so the two copies never differ.

### On `testing` — where every change lands

- Every change lands here first, by PR, and leaves the version alone ([The version](#the-version--set-once-per-release), above).

### On `main` — where releases live

- No direct commits: changes arrive by merging `testing`, except for catalog repoint PRs.

### Cutting a release

1. Merge `testing` → `main` with a merge commit. There is nothing to bump: the number is set once, on the catalog entry in step 3.
2. Choose the number by [The version](#the-version--set-once-per-release) above. Create and push the annotated tag `vX.Y.Z`, and publish the GitHub release from it, its notes naming the lowest AI-Implement version the release needs.
3. Repoint `main` catalog in a `main`-only PR: set the `builddown` entry's `ref` to the tag and its `version` to `X.Y.Z`, plus any one-time catalog change `docs/release-notes-pending.md` lists for the release; leave `builddown-dev` unchanged, with no `version`.
4. Back-merge `main` into `testing` with a merge commit (base `testing`, head `main`), so the repoint reaches `testing` and `main` stays an ancestor of `testing`. Afterwards `git diff origin/main origin/testing -- .claude-plugin/marketplace.json` prints nothing.
