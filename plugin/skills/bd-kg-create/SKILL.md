---
name: bd-kg-create
description: "BUILD a project's knowledge-graph (KG) repo from the BuildDownAI/bd-knowledge-graph-base template and wire the orchestrator to serve it (admin role) — the first step before bd-kg-refresh can build it. Trigger when the user says 'bd-kg-create', 'create a KG', 'build a knowledge graph repo', 'stand up a KG for this project', or when no KG repo exists yet. Creates the repo from the template (gh --template, private), clones it as a sibling, wires the upstream remote, fills sources.yml (namespace, code_repo, trackers), has the operator map the repo on the orchestrator and set KG_SOURCE_REPO, builds the graph into the orchestrator's image with a self-deploy, then hands off to bd-kg-refresh (first build) and verifies the binding. Closes with the KG learnings-loop step."
metadata:
  suite: builddown
  client: claude-code
  claude-code-reason: "clones and edits the KG repo (Step 2 onwards require a local checkout)"
  requires: [orchestrator, github]
---

# BD KG Create Skill

Builds a **new KG repo** for a project from the base template, then routes through the existing rails (`bd-kg-refresh` to build and verify). After this skill, the project has a working, queryable KG.

**Needs clone: this skill clones the KG repo and edits it locally (Step 2 and beyond require the checkout).**

## Inputs (gather up front; ask only for what can't be derived)

| Input | Default |
|---|---|
| Project repo | the current project's `owner/name` |
| KG repo name | `knowledge-graph-<project-slug>` |
| Org | the project repo's owner |
| Namespace | `https://kg.<org>.dev/` (convention; confirm with the operator) |
| Tracker | from the binding (`tracker.kind` + `tracker.team`), if bound |
| Docs URL | two-part ask (BDS-38): (a) "What is the published docs root for this project? Skip if none." (b) for a versioned site (stable/latest areas): "Which docs version/area documents the branch this KG ingests?" — the answer selects the crawl root and is recorded as `documents_branch:` |
| Orchestrator | the orchestrator URL — the app whose projects define scope (`kg.orchestratorUrl` in the binding Step 1 reads) |
| Visibility | private |

## Steps

1. **Preflight.** Run these checks in order. A check that stops ends the skill before anything is created.
   - Run `../bd-shared/session-start.md`; its printed lines open the reply. It resolves the orchestrator connector prefix (`<prefix>`) and the binding.
   - **Check your role.** Call `mcp__<prefix>__get_session_identity`, and apply `../bd-shared/orchestrator-auth.md` (expiry warning; 401 recovery applies to every later orchestrator call in this skill).
     - If `role` is not `admin`, print "This skill needs an admin account on the orchestrator. Your MCP session is signed in as `<email>` with role `<role>`. Ask an admin to change your allowlist entry, or ask them to create the KG." and stop.
   - **One graph per orchestrator.** If the binding's `kg.present` is `true`, this orchestrator serves only one graph. When `kg.sourceRepo` is a repository name, each refresh adds every project the orchestrator maps to that graph's `sources.yml`.
     - If `kg.sourceRepo` is `null` (base mode, `../bd-shared/kg-binding.md`), print "This orchestrator builds its knowledge graph itself. No KG repository is necessary. Run bd-kg-refresh to refresh the graph." and stop.
     - If `kg.sourceRepo` is `<org>/<kg-name>`, an earlier run of this skill set it in 4b and stopped later: print "Resuming at Step 4c for `<org>/<kg-name>`." and continue at Step 4c.
     - Otherwise (`kg.sourceRepo` is a repository name) print "This orchestrator already serves the graph from `<kg.sourceRepo>`. Map this project on it if it is not mapped yet, then run bd-kg-refresh to bring the project into that graph." and stop.
   - **No duplicate repo.** If `gh repo view <org>/<kg-name>` finds an existing repo, stop: never create a duplicate.

2. **Create from the template.**
   ```bash
   gh repo create <org>/<kg-name> --template BuildDownAI/bd-knowledge-graph-base --private
   gh repo clone <org>/<kg-name> ../<kg-name>
   git -C ../<kg-name> remote add upstream https://github.com/BuildDownAI/bd-knowledge-graph-base.git
   ```
   The sibling path `../<kg-name>` (relative to the project root) is the source-repo checkout convention `bd-kg-refresh` expects (the `sourceRepo` binding from `get_project_binding` names the origin).

   The KG repo is a template copy rather than a fork, since a fork of the public base would have to be public. The `upstream` remote is how base improvements arrive later: merge them only through bd-mega-kg-refresh's upstream base merge, which handles the first merge, when the two repos share no history yet.

   Fallback when template access fails: clone the base directly, `git remote rename origin upstream`, create the new repo empty, add it as `origin`, push.

3. **Fill `sources.yml`** in the new clone — this is the KG's identity; set it once, up front:
   - `namespace:` the confirmed value (changing it later rewrites every IRI)
   - `code_repo:` the project's `slug` + relative `path` (e.g. `../<project>`) + `docs_url:` (the collected docs root, when the project has one)
   - `docs_sites:` (when a docs root was given) one entry per site — `url:` (the version-area root from the two-part ask), `repo:` (the project slug), `documents_branch:` (when versioned) — this is what makes the first refresh **crawl** the docs into DocSite/DocPage/DocSection section cards, not just stamp a pointer (base how-to: the base repo's `docs/design/docs-sites.md`)
   - `orchestrator:` the app URL — its project list defines this KG's intended scope; bd-kg-refresh's reconcile step keeps `sources.yml` converged to it
   - `trackers:` the project's team(s), `tier: primary`
   - `self_ingest: true` (recommended: the KG should know its own internals)
   - optionally add `BuildDownAI/bd-knowledge-graph-base` under `secondary_repos` so base design knowledge is searchable from this KG
   Commit and push the configuration.

4. **Wire the orchestrator to the new repo.** Do these in order: each needs the one before it. A run that stops in 4c or 4d resumes from 4c when the skill runs again with the same KG repo name (Step 1).

   **4a. Map the KG repo.** The operator adds it on the orchestrator's admin page (`<kg.orchestratorUrl>/admin`, Projects, **New project**). Give them these values:
   - **Ticketing Config:** on Linear, a **Linear Team Key** of the KG repo's own, never the project's. The orchestrator keeps one mapping per Linear team key, so a save under the project's key replaces the project's mapping. On Jira, a **JQL** that covers the KG repo's issues. Issues picked up there run against the KG repo.
   - **GitHub Repository:** `<org>/<kg-name>`.
   - **Default Branch:** the KG repo's default branch (`gh repo view <org>/<kg-name> --json defaultBranchRef --jq .defaultBranchRef.name`). The sync PR targets this branch, and the preflight looks for its workflow on the repo's default branch, so the two must match.
   - **Additional protected files:** `snapshot/**`, so a run on a KG repo issue never pushes `snapshot/`.
   - **Dependency Token Scope:** **All repos the App can access (read-only)**, stored as `installation`. The refresh's runner reads the code repo and the other repos `sources.yml` names with a token the orchestrator refuses to issue without it.

   When Review opens, it runs the project's setup checks, and **Re-check** runs them again after a fix. **Create project** stays unavailable while any of the project's required checks fails, and each failing check shows its fix: for example, **GitHub App installation** fails, with a link to install the App or add the repo, when the orchestrator's GitHub App cannot reach the KG repo. After **Create project**, the orchestrator opens a workflow sync PR on the KG repo. The operator merges it: the refresh's preflight checks the workflow it adds.

   The orchestrator's **Knowledge Graph Pipelines** page shows where refreshes run (**Backend**). On GitHub Actions, a refresh runs that synced workflow in the KG repo, which mints its GitHub token from the `AI_IMPLEMENT_APP_ID` and `AI_IMPLEMENT_PRIVATE_KEY` secrets, so the operator sets both, the orchestrator's GitHub App ID and private key, in the KG repo's Actions secrets or its organization's. Review's setup checks list them as **App secrets in GitHub Actions**, a row they cannot verify.

   **4b. Set `KG_SOURCE_REPO`.** Point the orchestrator at the new repo:
   ```bash
   fly secrets set KG_SOURCE_REPO=<org>/<kg-name> --app <orchestrator-app>
   ```
   `<orchestrator-app>` is the Fly app that serves `kg.orchestratorUrl`, so `https://<app>.fly.dev` gives `<app>`. When `kg.orchestratorUrl` is `null` or not a `fly.dev` address, ask the operator for the orchestrator's Fly app name. Fly updates and restarts each of the orchestrator's Machines with it. There is no default: without it, the orchestrator serves no graph.

   **4c. Check the refresh preflight.** Call `mcp__<prefix>__get_tenant_health` and read `kgRefreshPreflight`.
   - If it is `null`, the orchestrator did not take `KG_SOURCE_REPO`: it is unset or not an `owner/repo` value. Print that and stop.
   - Otherwise every row under `kgRefreshPreflight.results` must show `ok: true`. For each that does not, print its `repo`, `grant`, `status` and `hint`, and stop until it is fixed. The `workflow:envelope` row fails until 4a's sync PR merges.

   **4d. The bake deploy.** The orchestrator's image was built without the graph, so it has no KG sidecar, and a refresh cannot stage a graph on it. A self-deploy with `KG_SOURCE_REPO` set builds an image with the graph in it: it clones the KG repo's default branch into the image, with the sidecar and its Python environment.
   - If 4c's `get_tenant_health` answer shows `sidecar.checkedAt` is not `null`, the image already carries the graph from an earlier run's bake deploy: skip to Step 5.
   - Call `mcp__<prefix>__get_deploy_posture` and read `watchedRef`, the branch this orchestrator deploys from. If it is not `testing` or `main`, the orchestrator cannot deploy itself: print that the bake deploy is a deploy with `KG_SOURCE_REPO` set, done by hand as the orchestrator's deployment guide describes, and stop.
   - Ask: "Do I start a self-deploy of the latest `<watchedRef>` now? It builds the knowledge graph into the orchestrator's image. It waits for in-flight runs to finish, then restarts the orchestrator." Approval means an unambiguous yes ("yes", "go", "proceed").
   - Call `mcp__<prefix>__start_deploy` with `branch` set to `<watchedRef>` and `requestedBy` set to the session's `<email>`. A refusal is one code. On `not-configured`, print that this orchestrator has no self-deploy credentials, so the deploy is done by hand as above, and stop. On any other, print it and stop.
   - Every 60 seconds, call `get_deploy_posture` and read `selfDeploy.phase`. `draining`, `applying` and `verifying` are in progress. Read only `get_deploy_posture` meanwhile: the deploy holds the orchestrator, and most other tools answer `deploy-in-progress` until it ends. A call can fail while the orchestrator restarts: keep reading. On `failed` or `cancelled`, print the phase and `selfDeploy.reason`, and stop.
   - On `succeeded`, call `get_tenant_health` and confirm `sidecar.checkedAt` is not `null`: the new image started its sidecar. If it is `null`, print that the deploy finished without a KG sidecar and that the boot log's `[kg]` lines say why, and stop. If `kgDegraded` is `true`, print that this is expected for a new graph: the template's sample snapshot carries no embeddings, so the image was built without them, and search is keyword-only until the first refresh (Step 5) serves the project's graph with its own.

5. **First build.** Invoke the **`bd-kg-refresh`** skill. Its refresh ingests the sources in a runner, adds every project the orchestrator maps to `sources.yml`, merges the snapshot PR, and stages and serves the new graph with no deploy, and the skill then checks the served stamp. It also asks the operator to decide a refresh the snapshot guard holds. This skill never duplicates ingest or verification. The KG repo starts with the template's sample snapshot, which describes the base repo, and the first refresh is compared with it: for a project smaller than the base repo, some parts shrink below half, so the guard holds the refresh. Accepting it is right: it replaces the sample with the project's own graph.

6. **Verify the binding.** Call `mcp__<prefix>__get_project_binding` and confirm `kg.sourceRepo` is `<org>/<kg-name>`. Then search the graph with `mcp__<prefix>__<kg.searchTool>` for a term from the project, and confirm it returns results. This session's tool list was loaded before the bake deploy gave the orchestrator its KG tools, so the search tool may be missing from it: then print "Start a new session to load the KG search tools, and search there." and continue to Step 7, since bd-kg-refresh has already checked the served stamp.

7. **Close — learnings loop (required check, usually a no-op).** Follow `../bd-shared/kg-learnings-loop.md`: if this create surfaced a base-relevant pattern (template gap, portability issue, ingest failure), file the sanitized learning PR into the base's `testing`. An uneventful create files nothing.

## Notes

- One graph per orchestrator: `KG_SOURCE_REPO` names one KG repo, and each refresh adds every project the orchestrator maps to its `sources.yml`. The KG repo is a **sibling repo**, never a subdirectory.
- A refresh stages the KG repo's `sources.yml` with the graph, and the sidecar reads the namespace from it, so a namespace or scope change takes effect through bd-kg-refresh, with no deploy. The rail never embeds: it copies the vectors the ingest committed.
- Never put business data in the base or in learning PRs (sanitization rule in the base's `CONTRIBUTING.md`).
- Related: `bd-kg-refresh` (rebuild), `bd-kg-search` (query), `../bd-shared/kg-recon.md` (how session skills consult the KG).
