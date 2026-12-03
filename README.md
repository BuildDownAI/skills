# BuildDown Skills

Claude Code skills that orchestrate the [AI-Implement](https://github.com/BuildDownAI/AI-Implement) pipeline from the human/PM side — planning issues, optimizing batches, driving PRs to merge, and smoke-testing previews.

AI-Implement turns a labeled Linear ticket into a PR. These skills handle everything around that: how the tickets get written, what order they go out in, how the resulting PRs get verified and landed, and how to leave the board cleaner than you found it.

---

## Why these skills

If you're using AI-Implement (or a similar ticket-to-PR pipeline), you'll quickly hit four recurring questions:

1. *"I have a design or objective — how do I turn it into well-scoped tickets the agent can one-shot?"*
2. *"I have a stack of planned tickets — what order should they go out in, and which ones will fail without more context?"*
3. *"I have a pile of open PRs from the agent — which ones merge, which need another pass, and which are blockers?"*
4. *"Did the preview actually work, or did the agent just make the diff look right?"*

Each skill in this repo answers one of those questions, with a consistent autonomy model and shared assumptions about your tooling (issue tracker MCP, GitHub MCP, browser automation MCP, AI coding agent that responds to PR comments).

---

## The skills

### `bd-build-up` — plan a milestone's worth of issues

Turns a product objective, design handoff, or convergence plan into a sequenced, dependency-aware set of tracker issues ready for the AI coding agent. **Plan first, file second** — bd-build-up always presents the proposed breakdown for your review before creating anything in the tracker.

Trigger: *"bd-build-up"*, *"plan the issues"*, *"break this down into issues"*, *"convergence plan"*, *"build from this design"*.

### `bd-summit-push` — strategize the batch before sending

Sits between bd-build-up (planning) and bd-build-down (landing). Takes a set of planned or filed issues and optimizes their sequencing, dependency graph, and issue-body quality for maximum one-shot success rate through the agent pipeline. Also runs pre-flight risk scans during bd-build-down to anticipate architectural blindspots.

Trigger: *"bd-summit-push"*, *"optimize the push"*, *"plan the assault"*, *"what order should we send these"*.

### `bd-build-down` — drive open PRs to merge

An active sprint-closure session: survey the tracker and open PRs, assess each against its gap analysis, drive gaps to resolution autonomously via PR comments to the agent, merge clean PRs, file minimal follow-up issues only for real blockers. Runs autonomously by default; escalates only on pattern breaks.

Trigger: *"bd-build-down"*, *"drive PRs to merge"*, *"PR triage"*.

### `bd-super-build-down` — autonomous, lean-back bd-build-down

bd-build-down's faster cousin. Same mission and rules, tuned for throughput: batch escalations (presented once at the end), minimal narration, mandatory bd-smoke-jumper dispatch, explicit session-abort triggers for unattended runs. Use when you've got 5+ PRs and won't be watching every step.

Trigger: *"bd-super-build-down"*, *"autonomous bd-build-down"*, *"overnight bd-build-down"*, *"just land everything"*.

### `bd-smoke-jumper` — autonomous PR smoke-testing

Parachutes onto one or more PRs, reads the gap analysis to figure out what to test, logs into the preview deploy, runs adaptive smoke tests, posts a verdict comment, and files tracker issues for failures. bd-build-down does quick inline checks; bd-smoke-jumper does the deeper feature-aware verification. Runs standalone or is dispatched per-PR by the bd-build-down skills.

Trigger: *"smoke-jump"*, *"smoke test"*, *"test this PR"*, *"verify the preview"*.

### `bd-mega-build-up` — deep bd-build-up with adversarial grilling and decision records

bd-build-up's heavier cousin. Same AI-Implement pipeline awareness and issue-shape discipline, but adds an adversarial design-review phase (senior-engineer pushback before any issues get filed), and decision records (ADRs and glossary terms) that travel with the work. Supports both Linear and Jira via swappable tracker adapters (`trackers/linear.md`, `trackers/jira.md`).

Use bd-mega-build-up when scope is non-trivial (≥ 8 issues, multi-system, schema changes, or new architecture) or when the decisions need to live as documentation. Use plain `bd-build-up` for smaller, well-trodden work.

Trigger: *"bd-mega-build-up"*, *"deep bd-build-up"*, *"grill me on this"*, *"thorough bd-build-up"*, *"I want the senior eng review"*.

### `bd-belay-on` — formalize tool handoffs mid-session

A climbing term: *belay on* means the safety system is engaged and the climber can proceed. This skill formalizes pausing one tool (chat, CLI, code-execution) to gather information from another (code-reading agent, browser, etc.) and resuming cleanly when results come back. Each build skill anticipates bd-belay-on points; this skill is what produces the handoff prompt and integrates the results.

Trigger: *"bd-belay-on"*, *"hold while I check"*, *"sending to {tool}"*, *"back from recon"*.

---

## How they fit together

```
   ┌─────────────────────────────────┐
   ▼                                 ▼
┌──────────┐              ┌──────────────────┐
│ bd-build-up │◄─ design,    │ bd-mega-build-up    │◄─ design,  adversarial grilling
│          │   objective  │                  │   objective + written plan docs
└──────────┘              └──────────────────┘
     │                              │
     └──────────────┬───────────────┘
                    │ plan reviewed, issues filed
                    ▼
┌─────────────┐
│ bd-summit-push │   sequence + harden issue bodies
│  (pre-push) │
└─────────────┘
     │
     ▼  agent picks up issues, opens PRs
     │
┌────┴──────────────────────────┐
▼                               ▼
┌────────────┐       ┌────────────────────┐
│ bd-build-down │  or   │ bd-super-build-down   │   triage + drive to merge
└────────────┘       └────────────────────┘
  │  dispatches per-PR          │ mandatory per-PR
  ▼                             ▼
           ┌──────────────┐
           │ bd-smoke-jumper │   verdicts → merge signals
           └──────────────┘

  bd-belay-on  ─── cross-cutting: pause/resume tool handoffs anywhere above
```

**Feature-branch grouping awareness.** When AI-Implement parent/child *feature-branch grouping* is in play, a designated parent with designated children becomes a feature node (the pickup label designates an issue on Linear; on Jira, the AI-Implement Status field with a matching AI-Implement Repo): children PR into its `ai-implement/feature/<key>` branch, and the tree rolls up to one human-reviewed `feature → base` PR. `bd-build-up`, `bd-mega-build-up`, `bd-summit-push`, `bd-build-down`, `bd-super-build-down`, and `bd-smoke-jumper` are grouping-aware. Full model: [`plugin/skills/bd-shared/feature-branch-grouping.md`](plugin/skills/bd-shared/feature-branch-grouping.md).

---

## Requirements

These skills assume a workflow with:

- **[Claude Code](https://docs.claude.com/en/docs/claude-code)** — the harness that loads and runs skills.
- **An issue tracker MCP** — Linear is the assumed default; Jira is supported through Atlassian's own MCP server, which Claude's Atlassian connector installs (v2; v1 connections until Atlassian moves them to v2's tools on March 1, 2027).
- **GitHub MCP** — for PR survey, comment posting, and merging.
- **Browser automation MCP** — for bd-smoke-jumper and inline preview checks (Chrome DevTools MCP, Playwright MCP, etc.).
- **An AI coding agent that responds to PR comments** — [AI-Implement](https://github.com/BuildDownAI/AI-Implement) is the reference implementation; anything that opens a PR from a labeled ticket and re-runs from a `/ai-implement` (or equivalent) comment will work.

The skills are tooling-agnostic where possible — service names appear as `{{TRACKER}}`, `{{CODING_AGENT}}` etc. in the skill files. Substitute as needed.

---

## Installation

### Setup

Two one-time steps before you use the skills:

1. **Add the connectors at [claude.ai › Customize › Connectors](https://claude.ai/customize/connectors/yours).** Add your orchestrator (e.g. the AI-Implement testing instance) with **Add › Add custom connector**, using its MCP address (`<orchestrator URL>/mcp`). Add your tracker (e.g. Linear) from the **Discover** tab with **Connect**. Add each one once per account, from the web UI. Before a custom connector can authenticate, the orchestrator must allow the claude.ai callback origin: `fly secrets set MCP_ALLOWED_REDIRECT_ORIGINS=https://claude.ai,https://claude.com --app <your-app>`. Claude Code needs nothing; loopback callbacks are accepted by default. A registration rejected with `invalid_redirect_uri` before the sign-in screen means that origin is missing. New connectors are added and removed from the web; they are enabled and disabled per-session from the mobile app. The connectors load automatically in Claude Code when you sign in with that account — no project `.mcp.json` entry needed. One tracker connector is bound to one workspace at a time; if a repo's mapping expects a different workspace, the session-start check will name the one to reconnect to.

2. **Install the plugin.** Follow the Claude Code or Chat (claude.ai) install steps below.

**Switching the orchestrator, the Linear workspace, or the project:**

- **Orchestrator:** ask its admin to add your email to its allowlist (admin UI › Access). Add its MCP address (`<orchestrator URL>/mcp`, not `/admin#projects`) as a custom connector. Keep only one orchestrator connector enabled, on claude.ai and in Claude Code `/mcp`. With two enabled, each skill stops with `Two orchestrator connectors are enabled; disable one.`
- **Linear workspace:** disconnect and reconnect the Linear connector on claude.ai, and choose the workspace. In Claude Code, run `/mcp` › Linear › Reauthenticate. The session-start line `tracker: Linear team <key> ✓` confirms it.
- **Project:** the orchestrator maps each Linear team to a repository (admin UI › Projects). An admin changes the mapping there. No file in your repo changes.

Full steps: [Switch to a different orchestrator, workspace, or project](https://docs.builddown.ai/latest/skills/project-setup#switch-to-a-different-orchestrator-workspace-or-project).

### Chat (claude.ai)

Three steps to use BuildDown skills in a claude.ai chat project:

1. **Add the orchestrator connector once for the organisation.** In [claude.ai › Customize › Connectors](https://claude.ai/customize/connectors/yours), add your orchestrator (e.g. the AI-Implement testing instance) as a custom connector — one addition covers every project in the org. The `MCP_ALLOWED_REDIRECT_ORIGINS` secret from `### Setup` step 1 must be in place first.

2. **Add the plugin from the repository.** In **Plugins** (`claude.ai/plugins`), open **Add › Add marketplace › Add from a repository** and enter `BuildDownAI/skills`. Then add `builddown` (Stable) or `builddown-dev` (Dev). Add only one. A Team or Enterprise org marketplace requires a private repo. Each member adds this public repo to their own account instead.

   To look for a new version, open **Add › Manage marketplaces**, open the `skills` row's **…** menu, and select **Check for updates**. This refreshes the marketplace, but an installed plugin can stay on its old version afterwards; Claude Code updates as described under [Updating](#updating).

3. **Optional: add `repo: <owner>/<name>` to the chat project's instructions.** The skills read every project mapping from the orchestrator at session start, so a chat works against all of them. Read-only skills (KG search, system questions) never need a repo. A skill that files issues or lands pull requests takes its target from the prompt, then from this line, and otherwise asks once which team, listing the mappings.

At the start of each session the skills print the orchestrator they resolved, so you can confirm the right connector is active. The same line names the plugin: a Claude Code marketplace install also shows its channel and installed version, and chat or any other install shows `builddown` with no version (see [Versions and channels](#versions-and-channels)).

> **Migrated from zip?** If you uploaded the zip before, you have a `builddown` plugin under "Created by you" on claude.ai. Remove it there. In Claude Code, the marketplace copy loads instead of `builddown@synced`.

### Claude Code

This repo is a **Claude Code plugin marketplace**.

**Stable** (plugin `builddown`):

```
claude plugin marketplace add BuildDownAI/skills
claude plugin install builddown@builddown
```

**Dev** (plugin `builddown-dev`):

```
claude plugin marketplace add BuildDownAI/skills
claude plugin install builddown-dev@builddown
```

A branch cut from `testing` carries the same catalog as `main`, so adding the marketplace at that branch (`#<ref>`) installs Stable or Dev, never the branch's own skills. To try a branch before it merges, install it from a managed clone: see [Install from GitHub (managed clone)](#install-from-github-managed-clone).

### Versions and channels

Which channel you're on depends on how you installed:

| Plugin | Channel | How you installed |
|---|---|---|
| `builddown` | **Stable** — pinned to the latest release tag | `marketplace add BuildDownAI/skills` + `install builddown@builddown` |
| `builddown-dev` | **Dev** — tracks `testing` | `marketplace add BuildDownAI/skills` + `install builddown-dev@builddown` |
| `builddown-v1` | **Frozen** — skills v1.4.0, for AI-Implement v1.1.0; Claude Code only, no fixes | `marketplace add BuildDownAI/skills` + `install builddown-v1@builddown` |
| — | Pin to a specific tag | `./install.sh --from-git <url>@v1.0.0` |
| — | Unversioned | `./install.sh` from a checkout, or manual copy |

**Stable** changes only when a release ships, and its version is the release number. **Dev** follows `testing`: its version is the commit it installed, and every new commit on `testing` is an update, including changes that haven't been through a release and some that change nothing in the skills. Check which version you have with `/plugin list --enabled`; for a Claude Code marketplace install, the line session start prints after `binding:` shows it too (`builddown 2.0.0`, `builddown-dev 062a895`).

#### Moving between channels

Your channel is the plugin you installed: `builddown` (Stable), `builddown-dev` (Dev) or `builddown-v1` (frozen, for AI-Implement v1.1.0). Releases in this repo cannot switch it for you — switching is something you do locally.

To move from Dev to Stable:

```
claude plugin marketplace remove builddown
claude plugin marketplace add BuildDownAI/skills
claude plugin install builddown@builddown
```

To move to Dev:

```
claude plugin marketplace remove builddown
claude plugin marketplace add BuildDownAI/skills
claude plugin install builddown-dev@builddown
```

If you added `BuildDownAI/skills#testing` before, move to Dev the same way. The `testing` branch now carries the same catalog as `main`, so `builddown@builddown` from it is Stable, and its next update replaces your Dev skills with the release.

To stay on AI-Implement v1.1.0 (Claude Code only), install `builddown-v1`, which is skills v1.4.0 and gets no fixes:

```
claude plugin marketplace remove builddown
claude plugin marketplace add BuildDownAI/skills
claude plugin install builddown-v1@builddown
```

Its skills are set up by running `bd-project-setup` in your project, as the [v1.4.0 README](https://github.com/BuildDownAI/skills/blob/v1.4.0/README.md) describes, not by the connector setup above.

> **Removing a marketplace uninstalls the plugins installed from it.** The third line is not optional — without it you'll have no skills installed.

### Script install (symlink / copy)

If you'd rather not use the plugin system:

```bash
git clone https://github.com/BuildDownAI/skills.git builddown-skills
cd builddown-skills
./install.sh
```

By default this **symlinks** the skills into `~/.claude/skills/`, so a future `git pull` updates them instantly.

### Options

```
./install.sh                       # symlink into ~/.claude/skills (user-global)
./install.sh --project <path>      # install into <path>/.claude/skills (project-local)
./install.sh --copy                # copy files instead of symlinking
./install.sh --force               # overwrite existing skill dirs
./install.sh --prune               # remove stale/renamed BuildDown skills no longer in source
./install.sh --from-git <url>      # install from a managed clone (accepts <url>@<ref>)
./install.sh --ref <ref> --update  # pin/refresh the managed clone to a branch/tag/SHA
./install.sh --dry-run             # show what would happen, change nothing
./install.sh --uninstall           # remove this repo's skills from the target
./install.sh -h | --help
```

### Install from GitHub (managed clone)

`--from-git` clones (or refreshes) into a managed source dir at `~/.claude/_sources/builddown` and installs from there, so your install never rides a random working copy on a dev branch:

```bash
# Latest default branch, refreshed on each run
curl -fsSL https://raw.githubusercontent.com/BuildDownAI/skills/main/install.sh | bash -s -- \
  --from-git https://github.com/BuildDownAI/skills.git --update

# Pin to a specific branch/tag/SHA (e.g. to test a feature branch)
./install.sh --from-git https://github.com/BuildDownAI/skills.git@ai-implement/feature/bds-1 --update
```

To re-point a managed install at a different ref later, re-run with the new `@<ref>` (or `--ref`) and `--update`. Add `--prune` to drop any skills that were renamed or removed between refs.

### Stale-install cleanup

Every BuildDown `SKILL.md` carries `metadata.suite: builddown` in its frontmatter. On install, the script reports any **marked** skill in the target that's no longer in the current source (e.g. an old un-prefixed `build-down` left behind after the `bd-` rename) and, with `--prune`, removes it. Skills without the marker are never touched.

### Manual install

If you'd rather not run the script, each skill is a self-contained directory under `plugin/skills/`. Copy or symlink whichever ones you want into `~/.claude/skills/` (or `<project>/.claude/skills/`):

```bash
ln -s "$PWD/plugin/skills/bd-build-down" ~/.claude/skills/bd-build-down
ln -s "$PWD/plugin/skills/bd-build-up"   ~/.claude/skills/bd-build-up
# ...etc
```

### Updating

#### Plugin install

Auto-update is off by default for third-party marketplaces. To enable it, open `/plugin` › Marketplaces › Enable auto-update.

To update manually:

```
claude plugin marketplace update builddown
claude plugin update <plugin>@builddown
```

Replace `<plugin>` with `builddown` or `builddown-dev`.

#### Script install

If installed with symlinks (the default):

```bash
cd builddown-skills && git pull
```

If installed with `--copy`, re-run `./install.sh --copy --force` after pulling.

### Uninstalling

```bash
./install.sh --uninstall
```

This only removes skills whose names match this repo's `plugin/skills/*/` directories, and (in symlink mode) only if the symlink still points into this clone — it won't touch unrelated skills you've installed.

---

## License

Apache 2.0 — same as AI-Implement.
