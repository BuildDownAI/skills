---
name: bd-kg-refresh
description: "Refresh a project's knowledge graph (KG) via the orchestrator's refresh rail (admin role). Preflights the orchestrator, reports scope from the rail's manifest reconcile, triggers the refresh rail through the orchestrator MCP (admin role), polls the rail until it serves, asks the operator to decide a refresh the snapshot guard holds, then verifies the deployed graph. For local ingest iteration, use bd-mega-kg-refresh. No-op with a clear message if this project has no KG bound."
metadata:
  suite: builddown
  client: any
  requires: [orchestrator]
---

# bd-kg-refresh Skill

Refresh the **orchestrator's** knowledge graph via the rail. The rail clones the KG source repo, runs the ingest, guards the result, and promotes it to serving — the laptop does not push a snapshot. A refresh takes about 13 minutes on GitHub Actions.

## Base mode

This section applies only when Step 1 found base mode (`kg.present` `true`, `kg.sourceRepo` `null`; `../bd-shared/kg-binding.md`). Customer mode follows the steps as written. In base mode the steps hold, with these overrides and no others:

- **In general:** each reference in the steps to a KG source repo, a snapshot PR, a refresh PR or `sources.yml` does not apply. Step 8 reads no snapshot PR.
- **Step 4:** make no base drift check. Print that base drift does not apply in base mode.
- **Step 6, The held run:** name no pull request, in the question, in its answers and in item 6. The answers say only "I accept the new baseline", "I cancel the refresh" and "I stop". For the cause `no-baseline`, state this reason: the graph store already holds a graph, and no earlier load is stored to compare with. Each `prev` in `held.partTable` then reads `missing`. The operator checks the part table, then accepts or cancels.
- **Step 7a:** skip it. The run is already known to be good, because Step 6 continues to Step 7 only when `lastRefresh.ok` is `true`. Print `lastRefresh.detail` as the tool gives it.
- **A `null` `servedStamp`, in Step 6 and Step 7:** make no stamp compare and print no stamp. This covers the "found no new data" line, the 7b spine compare and the limited-verification line.

## Steps

1. **Session start.** Run `../bd-shared/session-start.md`; its printed lines open the reply. This resolves the orchestrator connector prefix (`<prefix>`) and the mapping list (including `kg`, which is one per orchestrator). This skill needs no active mapping and never asks for a repo.
   If `kg.present` is `false` or absent from every mapping:
   - Print: "This project has no KG bound."
   - Stop.
   If `kg.present` is `true` and `kg.sourceRepo` is `null`, print: "Base mode: this orchestrator builds its graph itself. It has no KG repository, and a refresh opens no snapshot pull request." and apply `## Base mode` to the steps that follow.

2. **Check your role.** Before any orchestrator call, confirm the session has admin access.
   - Call `mcp__<prefix>__get_session_identity`. Apply `../bd-shared/orchestrator-auth.md` (expiry warning; 401 recovery applies to every subsequent orchestrator call in this skill).
     Read `role` from the result. If `role` is not `admin`:
     - Print: "This skill needs an admin account on the orchestrator. Your MCP session is signed in as `<email>` with role `<role>`. Ask an admin to change your allowlist entry, or ask them to run the refresh."
     - Stop.

**2b. Check search tool availability.** Use ToolSearch to confirm `mcp__<prefix>__<searchTool>` (the resolved search tool name from Step 1, e.g. `mcp__<prefix>__kg_hybrid_search`) is present in the session's tool list. Query for that exact tool name.
   - If present: proceed normally; Step 7 will run the full verification including the live query.
   - If absent: call `mcp__<prefix>__get_tenant_health` and read `sidecar`.
     - If `sidecar.checkedAt` is `null`, the orchestrator runs without a KG sidecar, so it lists no KG tools. It starts the sidecar from its image at boot and sets `KG_SIDECAR_URL` itself once the sidecar answers, ignoring any value an operator set. Print: "This orchestrator serves no KG tools: it runs without a KG sidecar. Its boot log's `[kg]` lines say why. An image built without the KG needs a deploy with `KG_SOURCE_REPO` set, and a sidecar that failed to start needs a restart once the cause is fixed." and stop. Stop there rather than refresh: the rail stages the graph with the image's KG environment, which an image built without the KG lacks, and then needs the restarted sidecar to answer.
     - Otherwise the orchestrator lists the KG tools, and this session's tool list is older than them. Print: "This session's tool list has no KG search tools. Restart the session to load them." Set a session flag **search-tool-absent = true** and continue to Step 3: Step 7 will be limited to stamp verification only.

3. **Preflight.** Call `get_tenant_health` on the bound orchestrator MCP server (`mcp__<prefix>__get_tenant_health`). Read `kgRefreshPreflight`, which holds `ok`, `checkedAt` and `results`, one row for each repo and grant. Every row in `results` must have `ok: true`. If any row fails:
   - Print: "Preflight failed: <row.repo> <row.grant> — <row.hint>"
   - Stop. Do not trigger the rail against a known-broken orchestrator.
   If `kgRefreshPreflight` is `null`, the orchestrator has no KG source repo configured: print that and stop.
   Auth error → tell the user to re-authenticate via `/mcp` in an interactive session.

4. **Report scope.** The rail reconciles `sources.yml` automatically on every refresh — adding any repo or team from the orchestrator's project list that is not yet in the manifest.
   - Call `list_projects` on the bound orchestrator MCP (`mcp__<prefix>__list_projects`) to obtain a project count. If `list_projects` is unreachable, note "project count unavailable" and continue — this report is informational, not a gate.
   - Print: "scope: N mapped projects; the rail adds missing repos and teams on this refresh (see the refresh PR's Scope section)."
   - **Base drift.** Check whether the derivative KG repo is behind the base template:
     1. If `get_tenant_health` returned a row with grant `base:drift`, read its `hint`. The row carries no count field. No `hint` means the derivative is 0 commits behind: print "base drift: none". A hint of `derivative is N commits behind base; …` means N behind: print the hint. A hint of `base drift unknown` means the compare could not run: print it.
     2. If no `base:drift` row is present, print: "base drift unknown — run `bd-mega-kg-refresh` to check and merge the base template" and continue.
     Advisory only — the refresh continues regardless of the result. Do not run `git merge upstream`, do not create a `kg-upstream/` branch, and do not open any PR in this sub-step.

5. **Trigger the rail.** Call `mcp__<prefix>__trigger_kg_refresh` (no arguments). Read `status` and `body` from the result:
   - `202` — the refresh is running. Keep `body.triggerId` as **this run's trigger id**, and proceed to Step 6.
   - `409` with `body.error` `deploy-in-progress` — apply the deploy-hold rule in `../bd-shared/orchestrator-auth.md` and stop.
   - `409` with `body.error` `refresh-in-progress` — another run holds the rail. Call `get_kg_status`:
     - If `stage` is `awaiting-decision`, an earlier refresh waits for a decision. Keep `currentRun.triggerId` as this run's trigger id, and go to **The held run** in Step 6.
     - Otherwise print: "A refresh is already running (trigger `<currentRun.triggerId>`, stage `<stage>`). It can be a scheduled refresh or a pull request's check. Run bd-kg-refresh again when it ends." and stop. Do not poll a run this skill did not start.
   - `422` or any other refusal — `body.error` and `body.detail` name the failing gate; state the gate and stop. Never re-trigger on a refusal; wait for the gate to clear before retrying from Step 3.
   - `isError` result containing `forbidden` — your role changed since Step 2; print: "This skill needs an admin account on the orchestrator. Your MCP session is signed in as `<email>` with role `<role>`. Ask an admin to change your allowlist entry, or ask them to run the refresh." and stop.

6. **Poll.** Every 60 seconds, call `mcp__<prefix>__get_kg_status` and report `stage`:

   | Stage | Meaning |
   |---|---|
   | `checking` | The rail is reserving and dispatching the run, or the runner is cloning and fetching tracker data |
   | `ingest-running` | The runner is ingesting |
   | `snapshot-landed` | The runner pushed the snapshot PR, and the rail is merging it |
   | `awaiting-decision` | The snapshot guard held the run for an operator decision (see **The held run** below) |
   | `staging` | The rail is staging, swapping and verifying the merged snapshot |
   | `idle` | No run in flight, and no refresh recorded |
   | `serving` | No run in flight; the last recorded refresh promoted its snapshot |
   | `reverted` | No run in flight; the last recorded refresh failed after the swap, and the previous snapshot still serves |
   | `failed` | No run in flight; the last recorded refresh failed |

   The last four describe the **last recorded** refresh, which is not always this run. **This run's end** below says when this run is done.

   **The held run.** At `awaiting-decision`, stop polling and read `currentRun.held`:
   1. Render `held.partTable` as a markdown table with columns `part | before | after | delta`, from each row's `prev` and `new`. The delta is after − before when both are numbers, and `—` otherwise (a part can read `missing` or `unreadable`).
   2. State why the run is held, from `held.cause`:
      - `shrink` — each part whose `after` is below its `before`.
      - `tracker-missing` — the teams in `held.failedTeams`, or "tracker data was not fetched" when the list is empty.
      - `source-failed` — each entry in `held.sources` whose `status` is `failed`.
   3. Name the snapshot PR (`held.snapshotPrUrl`) and the decide-by time (`held.decideBy`, a millisecond epoch, as a readable time).
   4. Ask exactly one question in STE (`../bd-shared/ste.md`):
      - When `held.acceptBlocked` is `false`:
        > The guard held the refresh because <reason>. Is this expected from a change you know about (name it)?
        > - Yes: I accept the new baseline, and the orchestrator names you on the PR.
        > - No: I cancel the refresh, and the orchestrator closes the PR.
        > - Not sure: I stop, and the refresh stays held until <decide-by time>.
      - When `held.acceptBlocked` is `true`, accepting would drop served issues (`held.lostTeams`) or publish a partial graph, so cancel is the only decision:
        > The guard held the refresh because <reason>, and it cannot be accepted. Do I cancel it now, so the next refresh can run?
        > - Yes: I cancel it.
        > - No: I stop, and the orchestrator closes the PR at <decide-by time>.
   5. On accept or cancel, call `mcp__<prefix>__decide_kg_refresh` with `action` (`accept` or `cancel`) and `triggerId` (this run's trigger id), and return to the poll. The decision runs as a new run, which records its outcome under this run's trigger id.
      - `no-decision-open` or `no-refresh-in-flight` — the hold was decided elsewhere or timed out, and the run that followed may have ended already. Report `stage` and `lastRefresh.detail` from `get_kg_status`, and stop.
   6. On "Not sure", or "No" to a blocked hold: print the PR, the decide-by time and "Run bd-kg-refresh again to decide it." Stop.

   **This run's end.** On each poll, check whether this run has ended. `running` alone does not show it: a queued pull request check or a scheduled refresh can take the rail as soon as this run releases it.
   - **It wrote its record:** `lastRefresh.dispatchId` is this run's trigger id. A decided hold's run records under the held run's trigger id, so after a decision this is the only end to wait for.
   - **It ended with no record:** no decision was made, and `currentRun` is `null` or names another trigger id. This run found no new data. Print: "The refresh found no new data; the graph is current (stamp `<servedStamp>`)." and stop. Do not poll the run that took the rail.

   When this run wrote its record:
   - **`lastRefresh.ok` is `true`** — proceed to Step 7.
   - **Otherwise** report `lastRefresh.conclusion` (the failure's code), `lastRefresh.gate` when present, and `lastRefresh.detail`. Then:
     - `KG_SNAPSHOT_TRACKER_REGRESSION` — a part is missing from the new snapshot. The guard refuses that outright, and nobody can accept it. Point at bd-mega-kg-refresh to find the cause in the ingest, and stop.
     - `operator_cancelled` or `decision_timeout` — the refresh was cancelled, or no decision came in time, and the orchestrator closed the snapshot PR. Stop.
     - Anything else — stop. Do not re-trigger; state the failure and let the operator decide.

7. **Verify.** Perform the stamp check first (minimum verification, never requires the sidecar), then the live query if the search tool is available.

   **7a. Stamp check (always required).** Using the `servedStamp` from Step 6, in compact form (`YYYYMMDDTHHMMSSZ`, e.g. `2026-09-13T22:54:43+00:00` → `20260913T225443Z`):
   - Confirm `lastRefresh.detail` reads `refreshed: <old stamp> -> <new stamp>`.
   - Find the snapshot PR this refresh merged, in `sourceRepo` (from the binding): a merged pull request whose title starts with `kg-refresh: snapshot @ <stamp>`. The rail adds the quad count after the stamp, `kg-refresh: snapshot @ <stamp> (<quads> quads)`, and it merges the PR and deletes its branch before it stages the snapshot, so the PR is never open by now. In Claude Code, run `gh pr list --repo <sourceRepo> --state merged --search '"kg-refresh: snapshot @ <stamp>" in:title'`. In chat, find the merged pull request with the GitHub connector. With neither in this session, skip this check, say so, and continue; Step 8 then reads no PR.
   - If a check fails: print "Stamp mismatch — the rail may have served the old snapshot. Check `lastRefresh.detail`." and stop.
   - If the checks pass: the rail promoted a new snapshot; proceed to 7b.

   **7b. Live query (requires search tool; skip if search-tool-absent = true).** If the search tool is present and operational (flag from Step 2b is not set):
   - Call `mcp__<prefix>__<searchTool>` (the resolved search tool from Step 1) with a domain query and confirm it returns non-empty, `degraded: false` results.
   - Confirm the graph's spine stamp (via `kg_neighbors` on the spine IRI — `../bd-shared/kg-recon.md`) equals `servedStamp` from Step 6.
   - If the live query fails (tool execution error or degraded result) but 7a passed, end with the limited-verification outcome below.

   If **search-tool-absent = true** (set in Step 2b), skip 7b entirely and use the limited-verification outcome below.

   **Limited-verification outcome** (used when the live query is impossible or fails but 7a passed):
   "Rail refresh complete and served (stamp <servedStamp>); the served graph is not reachable through MCP from this session — verify the sidecar before relying on the KG."

8. **Close — learnings loop (required check, usually a no-op).** Follow `../bd-shared/kg-learnings-loop.md`. In addition, when Step 7a found the snapshot PR, read two items from it:
   - **`### Scope` section (AII-607):** The rail writes a `### Scope` section listing any repos or teams it added to `sources.yml` on this run. Read it and include the delta as additional context for the learnings loop. If the Scope section is absent (rail predates AII-607), note its absence and proceed — this is not an error.
   - **`# ai-implement-kg-refresh-learnings` comment (AII-596):** If a comment with this exact marker is present (posted when the rail detects an anomaly), use it as additional input to the base-note decision alongside the ingest report. If absent (uneventful run or rail predates AII-596), proceed without it — this is normal.
   An uneventful refresh with no learnings comment files nothing. Advisory — never blocks.
   If the operator accepted a held refresh in this session (Step 6), include in the closing note each part that shrank, with its before and after counts, and the change the operator named when they accepted.

---

## Notes

- **Local iteration on the ingest** (interrogate the served graph, change the ingest config, hand the result to the rail) is `bd-mega-kg-refresh`, not this skill.
- The binding format is canonical across all KG-aware skills (see `../bd-shared/kg-binding.md`).
- This is an admin-only skill: it needs an allowlist entry with role admin on the orchestrator.
- A shrink is accepted only at the decision gate (Step 6, **The held run**), and a missing part is refused outright. Before a change you expect to shrink a part, prove it with `bd-mega-kg-refresh`: the KG repo PR's dry run shows the part table before anything merges.
