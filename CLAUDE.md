# BuildDown skills

This repo is the BuildDown Claude Code plugin. `plugin/` is what ships: both catalog entries install that folder whole, and nothing outside it is installed.

## Conventions

- **Every change lands on `testing` by PR.** `main` takes only a release's merge and its catalog repoint ([docs/cutting-a-release.md](docs/cutting-a-release.md)).
- **No PR into `testing` sets a version.** `plugin/.claude-plugin/plugin.json` carries none on purpose, and neither does the `builddown-dev` catalog entry, so Claude Code takes Dev's version from the commit and every merge to `testing` reaches Dev installs on their next update. A version in either place would hold every Dev install on one copy; Plugin checks fails a PR that adds one.
- **A PR into `testing` leaves `.claude-plugin/marketplace.json` alone.** The catalog is the same file on `testing` and `main`, and only a release changes it.
- **Every PR into `testing`, except a release's back-merge, adds its line to [`docs/release-notes-pending.md`](docs/release-notes-pending.md)**, as that file describes. A release's notes are drafted from it.
- **A change that would break the skills' users ships first as a deprecation** in a minor, the old path still working with a notice, and is removed at AI-Implement's next major, since the skills' major follows AI-Implement's ([ADR 0004](docs/adr/0004-the-skills-major-follows-ai-implements-and-only-releases-carry-a-number.md)).
- **There is no `.mcp.json`.** The orchestrator and the tracker are claude.ai connectors ([ADR 0002](docs/adr/0002-the-orchestrator-is-a-connector-and-projects-carry-no-binding.md)).
- **Nothing in this public repository names a client.** For a company, workspace, Jira project or issue key, site hostname, connector or repository, skill text and its examples use a placeholder (`PROJ-123`, `<your-workspace>.atlassian.net`, `atlassian-<workspace>`, `<owner>/<repo>`) or one of our own names (`BuildDownAI`, or a Linear team key Plugin checks allows). Plugin checks fails the usual shapes of these under `plugin/`, but a company name has no shape it can test, so a reviewer reads each proper noun a change adds and flags any that is neither a placeholder nor ours.

## Writing a skill

- Every new or changed `SKILL.md` declares `metadata.client` and `metadata.requires` in its frontmatter and calls `../bd-shared/session-start.md` first. A change that moves a step onto the shell, git, a local checkout, or a browser updates the declaration in the same PR ([ADR 0003](docs/adr/0003-every-skill-declares-its-client-and-required-tools.md)).
- A `description` never contains `<` or `>`; the claude.ai plugin upload rejects it.
- A skill that needs a newer orchestrator tool checks for it by name first and names the AI-Implement version that adds it.
- Skill text keeps each paragraph and list item on one line.

## Confirming a change

- `claude plugin validate .` checks the catalog. Its one standing warning, no marketplace description, is expected.
- `claude plugin validate plugin` checks the plugin and lists the skills it provides. It warns that `plugin.json` has no version: leave it ([Conventions](#conventions)).
- Plugin checks (`.github/workflows/chat-bundle.yml`) runs on every PR that touches `plugin/**`, the catalog or the workflow.

## Bindings the skills read from this file

When a BuildDown skill runs in this repo, session start (step 6) and the pickup-label procedure read these keys from this file by name. Keep the keys intact.

- **`{{IMPLEMENT_LABEL}}`:** `AI-Implement` (the orchestrator's value wins when its connector is enabled)
- **`{{AGENT_MENTION}}`:** `/ai-implement` (the comment that re-runs AI-Implement on a PR)
- **`{{BUILD_CMD}}`:** none: no build step ([Confirming a change](#confirming-a-change))
- **`{{PREVIEW_HOST}}`, `{{AUTH_PROVIDER}}`:** none: no preview deployments, so `bd-smoke-jumper` has nothing to run against here
