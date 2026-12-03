# Pending release — what `testing` carries that `main` does not

**Status:** open. `testing` is not merged to `main` on any schedule tied to this work. The operator cuts the release when other work is ready too. This file records what the release will contain and what must be decided at that moment.

**Rule for contributors and agents:** do not propose or perform a `testing` → `main` merge, tag, or catalog repoint as part of feature work. Append to this file instead. The release procedure itself is in [`CLAUDE.md` → Cutting a release](../CLAUDE.md#cutting-a-release).

## State at time of writing

| Item | Value |
|---|---|
| `main` plugin version | `1.4.0`, tag `v1.4.0` |
| `testing` plugin version | none since BDS-95, which removed the version from `plugin.json`; the last a PR set was `1.5.48` (#170) |
| Commits on `testing` not on `main` | 158 at `0f28cba` |
| Release tag the merge will need | `v2.0.0`, chosen at the cut (decision 1) |

## What the release carries

Grouped by skill. One line per landed PR.

**Knowledge-graph skills (the refresh rail)**
- #78 BDS-48 — bd-shared KG docs: the rail is the refresh; the laptop path is retired.
- #79 BDS-47 — bd-kg-refresh: the rail is the only path.
- #80 BDS-49 — bd-mega-kg-refresh: a local, interactive KG refresh.
- #82 BDS-50 — bd-mega-kg-refresh merges the base template upstream.
- #81 BDS-51 — bd-kg-refresh reports base template drift before triggering.
- #88 BDS-57 — bd-kg-refresh step 3 becomes read-only (preflight rows).
- #89 BDS-56 — bd-mega-kg-refresh fast loop queries the local graph.
- #90, #91 BDS-58 — the rail owns KG scope; the fast loop needs no scope edit.
- #94 BDS-61 — bd-kg-refresh and bd-mega-kg-refresh are admin-only.
- #95 BDS-63 — issue-shape: an emitter change in a KG repo must carry a `Snapshot delta:`.
- #96 BDS-64 — bd-mega-kg-refresh: the proof loop is a rail dry-run.
- #97 BDS-65 — bd-kg-refresh: on a guard refusal, show the part table and ask once.
- #98, #99 BDS-62 — the dry-run proof loop in bd-mega-kg-refresh (feature node).
- #101 BDS-67 — bd-kg-refresh step 7 has no path when `kg.search_tool` is absent.

**Other skills**
- #84 BDS-52 — bd-system-questions discovers the orchestrator MCP's tools.
- #85 BDS-53 — issue-body: a new operator setting declares its admin surface.
- #86, #87 BDS-55 — discovery-driven bd-system-questions and related.
- #93 — bd-high-plan docs recon.
- #105 — bd-shared anchor verification: open the file and grep the symbol before naming it in a plan or body (high-plan, build-up, mega-build-up).
- #118 BDS-79 — orchestrator-auth.md branches the 401 recovery on the literal `clientPath` values (`loopback` | `https` | `unknown`); follow-up found by the BDS-69 live checks.
- #112, #113, #114, #115, #116 BDS-69 — the project binding is one `get_project_binding` call (`bd-shared/kg-binding.md`, ADR 0001); KG-aware skills read it with the legacy `CLAUDE.md` block as fallback; new `bd-shared/orchestrator-auth.md` (48-hour refresh warning, one-line 401 recovery); bd-mega-kg-refresh reads base drift from `get_tenant_health`; remaining clone steps labelled "Needs clone".
- #106, #107, #108, #109, #110 BDS-75 — every skill resolves the pickup label from the orchestrator (`bd-shared/pickup-label.md`); shared adapters and grouping docs name `{{IMPLEMENT_LABEL}}`.
- #92 — session-state: persistent landing-session state file (`bd-shared/session-state.md`) + Claude Code statusline script (`bd-shared/tools/bd-statusline.sh`) for build-down, super-build-down, smoke-jumper.

**Connector-first setup (BDS-80 tree, #121–#138, `1.5.17` → `1.5.29`)**
- #121 BDS-81 — bd-project-setup retired; the orchestrator and the tracker are claude.ai connectors; this repo drops `.mcp.json`, the pre-approval and both `CLAUDE.md` binding blocks; ADR 0002; README `### Setup`.
- #123 BDS-82 — `.github/workflows/chat-bundle.yml` builds `builddown-skills-<version>.zip` on every push and attaches it to releases; README `### Chat (claude.ai)`.
- #124 BDS-84 — `bd-shared/session-start.md`: discovery by tool suffix, binding, tracker check, per-repo facts; the legacy `kg.*` reads are retired across eight skills and four adapters (no release ever shipped them).
- #125 BDS-85 — every SKILL.md declares `metadata.client` and `metadata.requires`; chat stops with one line when a skill needs Claude Code; the version line; ADR 0003; CONTRIBUTING and CLAUDE.md authoring rule.
- #126 BDS-83 — bd-mega-build-up writes ADR and glossary drafts into the parent issue; children land them.
- #127 BDS-80 — CONTEXT.md glossary aligned (repo folder, orchestrator mapping, chat project).
- #129 — session-start: ToolSearch queries without leading underscores; team check by `get_team`; two tracker connectors stop; version line format; README states the redirect-origin secret inline.
- #130 — the chat bundle is a plugin zip (one top-level `builddown/` folder), uploaded at claude.ai Plugins.
- #131 — no `<…>` in a skill description (the claude.ai validator rejects it); workflow check.
- #132 — session-start's printed lines open every skill's reply; workflow check on every call site.
- #133 — `bd-shared` carries a stub `SKILL.md` so claude.ai mounts the shared files.
- #134 — bd-kg-search prints the graph stamp and age; the bundle carries `bd-shared/VERSION` for chat.
- #135, #137 — `requires` checks match tool names by suffix; a signed-in `gh` satisfies `github` in Claude Code; the rail dry-run takes no `ref`.
- #136 — the `base:drift` preflight row has no value field; no hint means zero drift.
- #138 — the binding is the orchestrator's full mapping list (`get_project_binding()` with no arguments); a chat needs no `repo:` line; read-only skills never ask for a repo.

**Repo configuration (not shipped in the plugin)**
- #100 — `CLAUDE.md` bound the testing orchestrator's knowledge graph to this repo and `.mcp.json` gained the `orch-ai-implement-testing` server. Superseded by #121: both are gone; the connectors replace them.
- ADR 0001, 0002 and 0003 (`docs/adr/`) and the `CONTEXT.md` glossary: the project binding is one orchestrator call; the orchestrator is a connector and projects carry no binding; every skill declares its client and required tools. Repo docs, not shipped in the plugin.
- #77 — sync from AI-Implement. #59 — release instructions fix.

## Decisions to make at release time

1. **Version.** The number is chosen at the cut ([`CLAUDE.md` → The version](../CLAUDE.md#the-version--set-once-per-release)). The skills major follows AI-Implement's, so this release is `2.0.0`, for AI-Implement 2.x, and the tag is `v2.0.0`. Since BDS-95 the number lives only on the `builddown` catalog entry, set in decision 2.
2. **Catalog repoint.** After the merge and tag, open a `main`-only PR. Change the `builddown` entry's `ref` to the new tag, set its `version` to `2.0.0` beside the `ref` (since BDS-95, the only place Stable's number lives), and refresh its description, which still names `bd-project-setup`. Add the frozen `builddown-v1` entry: `git-subdir` at `ref: v1.4.0` and `sha: 24b242e1e0d7eec1533960a4756d5991ce1d1be1`, with no `version` (that tag's own `plugin.json` says `1.4.0`, and a version in both places lets `plugin.json` win silently), its description saying it is for AI-Implement v1.1.0, works only in Claude Code, gets no fixes, and is installed instead of `builddown`, not beside it. Leave the `builddown-dev` entry unchanged, with no `version`. Then back-merge `main` into `testing` ([`CLAUDE.md` → Cutting a release](../CLAUDE.md#cutting-a-release), step 4); since BDS-94 the two catalogs are identical, so the back-merge carries the repoint to `testing`.
3. **No binding in `CLAUDE.md`.** Since #121 this repo carries no orchestrator or tracker binding and no `.mcp.json`; nothing to confirm for `main`. The legacy `kg.*` block is retired now, not after a release (ADR 0002): no release ever shipped it.
4. **README channel text.** Done before the cut (BDS-121): *Versions and channels* lists the frozen `builddown-v1` beside Stable and Dev, with its install steps and its v1.4.0 setup. Confirm nothing else needs to change for the new tag.
5. **GitHub release notes.** Use the *What the release carries* list above as the draft, and name the lowest AI-Implement version the release needs, v2.0.0, as every skills release does from this one on ([`CLAUDE.md` → The version](../CLAUDE.md#the-version--set-once-per-release)). Name `bd-iterate` as a prototype, not yet proven in production, and give operators staying on AI-Implement v1.1.0 the frozen `builddown-v1` plugin (Claude Code only, no fixes).
6. **Catalog: add the Dev entry.** Done early on 2026-09-25 in a `main`-only catalog PR (#144, merge `8661308`). Nothing to do at release: confirm that `main`'s `.claude-plugin/marketplace.json` still holds this entry next to `builddown`:

   ```json
   {
     "name": "builddown-dev",
     "source": {
       "source": "git-subdir",
       "url": "https://github.com/BuildDownAI/skills.git",
       "path": "plugin",
       "ref": "testing"
     },
     "description": "BuildDown skills, Dev channel: follows the testing branch. Install builddown or builddown-dev, not both."
   }
   ```

7. **claude.ai updates.** Tested on 2026-12-01. The control is Plugins › Add › Manage marketplaces, the marketplace's `…` menu: **Check for updates**, **Sync automatically** ("Re-syncs on GitHub changes", on by default) and **Remove**. With Sync automatically on, the marketplace was still at `main`'s `8661308` (2026-09-25): no `testing` change started a sync, and neither did `main`'s direct push on 2026-10-19. **Check for updates** synced the marketplace to `main`'s head, but the installed `builddown-dev` stayed at `1.5.31`; only removing the marketplace (which uninstalls its plugins) and adding it again offered `1.5.48`. Anthropic's docs do not say what updates a plugin in a marketplace added from a repository, and public reports on its Claude Code tracker match what we saw: claude.ai keeps a `git-subdir` source as it was at the marketplace's last sync until the marketplace repository itself changes ([#101242](https://github.com/anthropics/claude-code/issues/101242)), and Sync automatically fires on a merged pull request that bumps a version on the default branch, not on a push ([#93825](https://github.com/anthropics/claude-code/issues/93825)). So Dev on claude.ai is not expected to update in place, before or after BDS-95. At the release: put a claude.ai account on `builddown` before the cut, run **Check for updates** after the catalog PR (decision 2) merges, and check a `builddown-dev` install at the same time. A plugin newly added to a catalog may not appear until the marketplace is re-added ([#101930](https://github.com/anthropics/claude-code/issues/101930)), which bears on `builddown-v1`. The README offers only **Check for updates**, not removing and re-adding.

## Items to append

Add a dated line here whenever `testing` gains something the release will need.

- 2026-09-14 — initial list, written after BDS-67 landed on `testing` at `1.5.4`.
- 2026-09-17 — BDS-75 tree landed on `testing` at `1.5.11` (#110). ADR 0001 and `CONTEXT.md` added. BDS-69 tree next; its four children take `testing` to `1.5.15` or `1.5.16`.
- 2026-09-17 — BDS-69 tree landed on `testing` at `1.5.15` (#116). Release decision to add: the legacy five-key `kg.*` block is read-only for one release; file the retirement issue after `v1.5.x` ships (ADR 0001).
- 2026-09-18 — BDS-79 landed on `testing` at `1.5.16` (#118).
- 2026-09-21 — BDS-80 tree landed on `testing` at `1.5.29` (#128, carrying #121–#138). Retire the "legacy block read-only for one release" decision above: the block is gone. New release step: upload the chat plugin asset (decision 6, superseded by BDS-89). Follow-ups live under AII-733 (AII-731/732/734, BDS-86, DOC-47).
- 2026-09-25 — BDS-89: install and update docs rewritten for repo-based install. `builddown-dev` catalog entry recorded in decision 6. Decisions 2 and 7 updated.
- 2026-09-25 — #144 (`main`, catalog only) added `builddown-dev` at `ref: testing` ahead of the release. Verified: Claude Code installs `builddown-dev@builddown` 1.5.31; claude.ai lists "Builddown dev · 1.5.31". Decision 6 is done; decision 7 is narrowed to a `testing`-only version change.
- 2026-10-07 — BDS-103: session file (`.bd/session.md`), `bd-shared/session-state.md`, and statusline script (`bd-shared/tools/bd-statusline.sh`) removed from landing skills (build-down, super-build-down, smoke-jumper).
- 2026-10-10 — Session-summary issues removed from build-down, super-build-down, and smoke-jumper. A session never files a tracker issue to report on itself; findings, manual steps, migrations, and unblocked dependents go into the issue's build-down learnings comment, and the roll-up goes to the user in chat (`bd-shared/learnings-comments.md` § No session-summary issues).
- 2026-11-19 — Orchestrator facts corrected at `1.5.39`: closing an implementation PR cancels its issue; a Linear park carries no label and is read with `get_issue_dispatch_status`; `blockedBy` holds dispatch; the PR gap-fill limit (4 in 24 h); `## Files` added to the follow-up, hardening, and smoke-failure bodies; Linear and Atlassian connector tool names; two broken adapter paths; the tracked `.pyc` removed.
- 2026-11-19 — Remaining inaccuracies corrected at `1.5.40`: one loop limit (three rounds) in `bd-build-down` and `bd-super-build-down`; `bd-super-build-down` declared Linear-only; the "GitHub Issues" tracker option removed; designation is one pass, parent before children; `get_project_binding` takes no arguments in `kg-binding.md`; private workspace links removed from shipped text.
- 2026-11-20 — Issue contract rewritten (lands at `1.5.47`): one size rule (split at 7 countable files or 7 criteria, or state why the issue stays whole; the linter warns at 7 and fails at 12); body rules in `issue-body.md` (verified facts, named adjacent changes, six or fewer checkable criteria, closed decisions, the acceptance bar fixed at planning); "do not script" wins over complete code blocks; the linter runs when a shell exists and by reading otherwise; `bd-summit-push` holds an issue instead of scoring it 1 to 5; a feature-branch tree is released at filing while a standalone chain keeps hand release.
- 2026-11-21 — `bd-iterate` added (lands at `1.5.47`) as a prototype: build toward a goal in waves, each wave one feature tree that ends at a checkpoint a person tests on a preview or a local run; state is kept in an `Iteration record` document in the tracker. Not yet run against a project. Release decision to add: ship it, hold it back, or mark it experimental in the README.
- 2026-12-01 — BDS-94: `testing`'s catalog made identical to `main`'s, so a back-merge is safe and carries each release's repoint to `testing`. The `#testing` and `#<ref>` install routes are retired: `builddown@builddown` from `testing`'s catalog is now Stable. Decision 2 now back-merges and adds the frozen `builddown-v1` entry; decision 7 records the claude.ai update test.
- 2026-12-01 — BDS-95: `plugin.json` carries no version and `bd-shared/VERSION` is gone, so Dev installs update by commit and Stable takes its number from the `builddown` catalog entry; session start names the plugin from Claude Code's install path; Plugin checks fails a version that would pin Dev; the version model is in `CLAUDE.md` → The version and ADR 0004. Decisions 1, 2, 5 and 7 updated.
- 2026-12-02 — BDS-121, before the cut: the skill files still hard-wrapped are unwrapped to one statement per line; `plugin/README.md` lists `bd-iterate` as a prototype, which settles the 2026-11-21 line's release decision (it ships, marked prototype), and `bd-iterate` asks the person before it merges a child PR that changes auth, security or a SQL migration, as `bd-build-down` does; session start names the frozen `builddown-v1` plugin for an orchestrator older than v2.0.0, and the README lists it with its install steps (decision 4 done). Decisions 2, 4 and 5 updated.
- 2026-12-02 — BDS-121, from the live check: the Jira skills find the Atlassian connector by `searchJiraIssuesUsingJql`, which Atlassian MCP v2 and v1 both offer as a tool, and run the calls Claude's Atlassian connector offers only as operations through its `executeRead` and `executeWrite`. Every Jira call the skills make is listed once, by its v2 name, in `bd-shared/trackers/jira.md` § MCP & discovery, with one rule there for v1. Support covers Atlassian's own server only: v2, and v1 connections until Atlassian moves them to v2's tools on March 1, 2027. Both `AI-Implement` fields belong on the create screen of each issue type a skill files into, since the connector sets a field by name only when that screen has it.
