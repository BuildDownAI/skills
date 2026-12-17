# Session Start

Shared discovery-and-binding procedure. Run once at the start of every skill session that needs the orchestrator. Stores session values (`prefix`, `team`, `defaultBranch`, `tracker`, `pickupLabel`, `kg`) for all subsequent steps in the session.

**Read this file before acting; do not run it from memory.** Every "print" in this file is a line the user sees. The printed lines open the reply, in step order, before any other output from the calling skill. A skill's own first line (an opening declaration, a `KG:` line, a table) comes after them. A step that says "stop" ends the reply after its line.

Write all prose to the user, and all issue and learnings prose, in STE — see [`ste.md`](./ste.md).

Pattern anchor: `./pickup-label.md` (tool-presence check first, printed source line) and `./kg-recon.md`.

## Step 0 — Client and tool check

Before any discovery, read the calling skill's `metadata.client`, `metadata.claude-code-phases`, `metadata.claude-code-reason`, and `metadata.requires` from its frontmatter.

**Client check (chat sessions):**

Determine whether the session is running in **chat** (claude.ai — no bash, no local filesystem) or **Claude Code** (terminal, bash available).

- **`client: claude-code`** and session is chat — print exactly:
  > bd-\<name\> needs Claude Code: \<claude-code-reason\>. Open the repo folder in Claude Code and run it there.

  Stop. No further steps run.

- **`claude-code-phases` is set** and this invocation is at the start of one of those listed phases (i.e., session-start is being called from within a listed phase) and session is chat — print exactly the same line (using `claude-code-reason`) and stop. No further steps run.

**Required-tool check:**

For each entry in the calling skill's `requires` list, check whether the tool is available in this session:

| `requires` entry | Availability check |
|---|---|
| `orchestrator` | Checked in Step 1, which also tells an orchestrator older than AI-Implement v2.0.0, or one whose Restate engine is not serving, from a missing connector |
| `tracker` | ToolSearch with the query `list_teams` (Linear), or `searchJiraIssuesUsingJql` (Jira: Atlassian MCP v2 or v1), returns at least one tool whose name ends in that suffix, outside the orchestrator prefix |
| `github` | Either a GitHub connector (ToolSearch with the query `get_pull_request` returns a tool whose name ends in `__get_pull_request`; a hit whose name merely contains the words does not count) or, in Claude Code, a shell where `gh auth status` succeeds. A chat session has no shell, so the connector is the only way there |
| `browser` | ToolSearch with the query `navigate` returns at least one tool whose name ends in `__navigate` or `__read_page` |

If a required entry is absent, print exactly:
  > bd-\<name\> needs \<tool\> in this session; it is not enabled.

Stop. No further steps run.

All checks pass — continue to Step 1.

## Step 1 — Discover the orchestrator connector

Use ToolSearch with the query `get_project_binding`. Write the query without leading underscores; a query that starts with `__` matches nothing. Count the tools whose name ends in `__get_project_binding`.

- **None found:** an enabled orchestrator can still list fewer tools. Use ToolSearch with the queries `get_tenant_health` and `get_session_identity`, and count the tools whose name ends in each:
  - **A tool ending in `__get_tenant_health`:** the orchestrator runs a release older than AI-Implement v2.0.0, which has no `get_project_binding` and no `get_session_identity`. Print exactly —
    > The orchestrator runs a release older than AI-Implement v2.0.0, and these skills need v2.0.0 or later. An admin upgrades it: follow **Before you upgrade** in the v2.0.0 release notes, then deploy the latest v2.0 release, whose own notes give any further step (https://github.com/BuildDownAI/AI-Implement/releases). After the upgrade, sign in to the connector again and start a new session.
  - **Only a tool ending in `__get_session_identity`:** the orchestrator is connected, but its Restate engine is not serving, so it lists none of its own tools. Call the `get_session_identity` tool just found (it answers without Restate) and apply `./orchestrator-auth.md`, for the caller's `role`. Then print exactly —
    > The orchestrator is connected, but its Restate engine is not serving, so it lists no tools. Its health check, the connector's address without `/mcp`, needs no sign-in and shows the engine's state under `restate`. A starting orchestrator, as after a deploy, serves within five minutes or exits; a `registration` of `declined-conflict` is retried every minute until the previous deployment's runs finish. Start a new session once the health check reads `"status": "ok"`.

    Then, when `role` is `admin`, print —
    > If the health check still reads `unavailable` after five minutes, the orchestrator's log shows why; the Restate engine's own lines start with `[restate]`.

    and for any other role —
    > If the health check still reads `unavailable` after five minutes, tell an admin of this orchestrator.
  - **Neither:** print exactly —
    > No orchestrator connector is enabled in this session. Add or enable one at claude.ai connectors.

  Stop for skills that need the orchestrator. bd-belay-on does not require the orchestrator and may continue past this line.

- **Two or more found:** print exactly —
  > Two orchestrator connectors are enabled; disable one.

  Stop. (In a Claude Code session with `.mcp.json`, "disable one" means removing one entry from the file.)

- **Exactly one found:** its prefix is the orchestrator server name for this session. Store as `<prefix>`. Every subsequent `mcp__<prefix>__*` call in this session uses it.

  Print one line: `orchestrator: <prefix>`

## Step 2 — Active mapping hint (optional)

The orchestrator holds one mapping per repository. A session works against all of them; a hint only names which one is *active* by default. Resolve the hint, if any:

- **Claude Code:** run `git remote get-url origin` and parse to `<owner>/<repo>` (strip protocol, host, and `.git` suffix; e.g. `https://github.com/BuildDownAI/skills.git` → `BuildDownAI/skills`). The folder's own repository is the hint.
- **Chat (claude.ai):** a `repo: <owner>/<repo>` line in the project instructions is the hint. The line is optional. A repo or team key named in the person's prompt (for example "for AI-Implement" or an issue key like `AII-123`) wins over the line.
- **Nothing available:** no hint. Do not ask. Read-only skills never need one; a skill that files or lands work chooses its target in Step 5.

## Step 3 — Binding

Call `mcp__<prefix>__get_project_binding()` with no arguments. The answer is the list of every mapping on the orchestrator, each with `team`, `repo`, `defaultBranch`, `tracker`, `pickupLabel`, `reviewProcess`, and `kg`. Store the whole list as `mappings` for the session. `kg` is orchestrator-wide: read it from any entry. `pickupLabel` is the orchestrator's one Linear pickup-label setting, the same on every Linear mapping and `null` on a mapping of any other tracker (`./pickup-label.md` rule 1). In the lines below, `<orchestratorUrl>` is `kg.orchestratorUrl` from any entry; it is `null` when the orchestrator has no `RUNNER_CALLBACK_BASE_URL`, and then `<prefix>` from Step 1 is printed in its place.

- **Error containing `deploy-in-progress`:** follow the "Deploy hold" rule in `../bd-shared/orchestrator-auth.md`. Stop.

- **Empty list:** print exactly —
  > orchestrator has no project mappings; add one on its admin page.

  Stop.

- **A hint from Step 2 that matches no `repo` in the list:** print exactly —
  > orchestrator \<orchestratorUrl\> has no project for \<owner\>/\<repo\>; read-only skills continue, skills that file issues stop.

  Read-only skills continue with no active mapping; planning and issue-filing skills stop here.

- **Otherwise:** the entry whose `repo` equals the hint is the `active` mapping; with no hint there is none. Print one line: `binding: <owner>/<repo> → team <tracker.team> (<tracker.kind>)` when active, or `binding: <N> mappings (<team keys, comma-separated>)` when not.

  Then name the plugin from the path you read this file from. When Claude Code installed the plugin from a marketplace, that path reads `…/cache/<marketplace>/<entry>/<version>/skills/bd-shared/session-start.md` (Claude Code's plugin cache, in `~/.claude/plugins/` unless it has been moved), where `<entry>` is the plugin installed (`builddown` or `builddown-dev`) and `<version>` is the version Claude Code recorded: the release number for `builddown`, the commit for `builddown-dev`. Name it `<entry> <version>`, and when `<version>` is a commit (12 hexadecimal characters, a hyphen, then 8 more for the plugin's path), cut it to its first 7 characters. On any other path (a chat session, a copy synced from claude.ai, a checkout, an `install.sh` install) no version is recorded where a skill can read it, so name it `builddown`. Print: `<plugin> · orchestrator <orchestratorUrl> · project <team>/<owner>/<repo>` when an active mapping exists, or `<plugin> · orchestrator <orchestratorUrl> · projects <team keys>` when not. Examples:
  `builddown 2.0.0 · orchestrator https://ai-implement-testing-orchestrator.fly.dev · project BDS/BuildDownAI/skills`
  `builddown-dev 062a895 · orchestrator https://ai-implement-testing-orchestrator.fly.dev · projects AII, KGB, DOC, KGA, BDS`

## Step 4 — Tracker connector check

The teams to check are the active mapping's `tracker.team`, or, with no active mapping, every distinct `tracker.team` across `mappings`. Group them by `tracker.kind`.

For **`tracker.kind = linear`**:

Use ToolSearch with the query `list_teams`. Count the tools whose name ends in `__list_teams`.

- **None found — no connector at all:** print exactly —
  > No Linear connector is enabled in this session; this repo's orchestrator mapping expects team \<team\>. Add or enable it at claude.ai connectors.

  Stop for skills that write to the tracker. Read-only skills continue.

- **Two or more found:** print exactly —
  > Two Linear connectors are enabled; disable one.

  Stop. (A repo that still carries a Linear entry in `.mcp.json` next to the connector is the usual cause; remove the entry.)

- **Exactly one found:** its prefix is `<tracker-prefix>`. For each team key to check, call `mcp__<tracker-prefix>__get_team(query: "<key>")`. `list_teams` returns team names, not keys, so it cannot answer this check.

  - **Any key with an empty or error answer — wrong workspace:** print exactly —
    > The Linear connector is signed into a workspace without team \<keys\>; this orchestrator's mappings expect it. Reconnect the connector to that workspace.

    with the missing keys comma-separated. Stop for skills that write to the tracker. Read-only skills continue.

  - **All found:** print one line: `tracker: Linear team <key> ✓`, or with several keys `tracker: Linear teams <keys> ✓`.

For **`tracker.kind = jira`**:

Find the Atlassian connector by its JQL search tool, `searchJiraIssuesUsingJql`, which both Atlassian MCP v2 (the version Claude's Atlassian connector installs) and v1 offer as a tool of its own. Use ToolSearch with the query `searchJiraIssuesUsingJql` and collect the tools whose name ends in `__searchJiraIssuesUsingJql`. Count the connectors among them, one per prefix before that suffix, so a v1 connector left enabled beside a v2 one counts as a second. The orchestrator's `list_projects` is a different tool and does not count.

- **None found — no connector at all:** print exactly —
  > No Atlassian connector is enabled in this session; this orchestrator's mapping \<team\> uses Jira. Add or enable it at claude.ai connectors.

  Stop for skills that write to the tracker. Read-only skills continue.

- **Two or more found:** print exactly —
  > Two Atlassian connectors are enabled; disable one.

  Stop.

- **Exactly one found:** list the Jira projects it can see, for each site its `getAccessibleAtlassianResources` returns, with `listJiraProjects`, run as `./trackers/jira.md` § MCP & discovery says (on Claude's Atlassian connector, an operation run with `executeRead`). A Jira mapping's `tracker.team` is its key on the orchestrator, which the admin chooses freely, not a Jira project key: several mappings can share one Jira project, told apart by the `AI-Implement Repo` field. So this check does not look for a project with that key, and the Jira adapters choose the project to file into (`./trackers/jira.md` § MCP & discovery).

  - **An empty or error answer — wrong workspace:** print exactly —
    > The Atlassian connector sees no Jira projects; this orchestrator's Jira mappings need the site they poll. Reconnect the connector to that site.

    Stop for skills that write to the tracker. Read-only skills continue.

  - **Projects listed:** print one line: `tracker: Jira ✓ (<N> projects visible)`

For **`tracker.kind = filesystem`**:

The mapping's issues are Markdown files in a directory on the orchestrator's own host (`directory` in its config), and no connector reaches them. Print one line: `tracker: filesystem <team> (no connector)`. A skill that writes to the tracker, with this mapping as its target (Step 5), prints exactly —
  > Mapping \<team\> keeps its issues as files on the orchestrator's host, and no connector reaches them; file and update them there.

and stops. Read-only skills continue.

## Step 5 — Downstream hand-off and the target mapping

The session values from steps 1–4 serve as the source for:

- **`./pickup-label.md`** (rule 1): reads `pickupLabel` from the target mapping when it is a Linear mapping, or from any Linear entry while there is no target; a Jira or filesystem target gets its label from rule 2. No second `get_project_binding` call needed.
- **`./kg-recon.md`**: guard on `kg.present` from any step-3 entry; search tool is `mcp__<prefix>__<kg.searchTool>`. The graph is one per orchestrator.
- **`./orchestrator-auth.md`**: precondition is `<prefix>` from step 1.

**Target mapping.** Where another file says "the binding" or "`tracker.team` from the binding", it means the *target* mapping, chosen this way:

- A read-only skill (KG search and refresh, system questions) has no target. It works against the whole orchestrator and never asks.
- A skill that files issues or lands pull requests needs one target per action. Take it, in order, from: a team key or repo the person named in the prompt or in the issue key at hand; the active mapping from step 3; otherwise ask once per session, listing the mappings as `<team> → <repo>`, and remember the answer. A Linear issue key starts with its mapping's team key; a Jira issue key starts with a Jira project key, which names no mapping, so for a Jira issue take the mapping whose `repo` equals the issue's `AI-Implement Repo` value, and otherwise ask. One mapping on the orchestrator means no question. A landing skill with no target scans every mapped repo.

## Step 6 — Per-repo facts

The following facts are not yet carried by the binding (AII-731 adds them as a fast follow; once it ships, read them from the step-3 response first, falling back to `CLAUDE.md` only for values the binding does not carry):

- `{{BUILD_CMD}}` — build/type-check command
- `{{PREVIEW_HOST}}` — preview deploy URL pattern
- `{{AUTH_PROVIDER}}` — auth provider name
- `{{ARCHITECT_NAME}}` — human who owns risky changes
- `{{AGENT_MENTION}}` — comment trigger for the AI coding agent

Read each from the repo's `CLAUDE.md` when present. If a fact is absent from `CLAUDE.md` and the calling skill requires it:

- **Claude Code:** ask once per session and offer to append the resolved value to `CLAUDE.md`.
- **Chat:** ask once per session.

## Problems with the skills or the session

This rule holds for the whole session, not only at its start. When a skill or the session's environment does not work as a skill says, tell the user: one line when it happens, and one list in the session's last message. An unattended run puts the list in its end-of-run report.

Report, for example: a shared file that is not present, a connector tool that is absent or that fails with no error, a credential or a role that does not work, a step that does not match what the orchestrator or the tracker does.

Do not work around a problem without saying so. The next session meets the same problem, and the maintainers of the skills can fix only what they hear about. Do not file the report in the project's tracker (`./learnings-comments.md` § No session-summary issues).
