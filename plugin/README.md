# BuildDown Skills — Plugin Reference

Quick-reference table of every skill shipped in this plugin. Trigger phrases and full step-by-step instructions are in each skill's `SKILL.md`.

| Skill | What it does |
|---|---|
| `bd-build-up` | Plan and file a milestone's worth of tracker issues from a product objective or design handoff. |
| `bd-mega-build-up` | `bd-build-up` with an adversarial design-review phase and repo ADR/glossary output. |
| `bd-high-plan` | Settle the high-level shape of a new capability as a small set of discrete steps before decomposing; the parent carries reference-doc drafts for any subsystem the repo has not documented yet. |
| `bd-summit-push` | Optimize issue sequencing and body quality before sending a batch to the AI coding agent. |
| `bd-build-down` | Drive open PRs to merge: gap analysis, agent re-runs, verdicts, minimal follow-up issues. |
| `bd-super-build-down` | Autonomous, high-throughput `bd-build-down` for lean-back runs with many PRs. |
| `bd-traverse` | **Prototype.** Cross to a goal one pitch at a time: file only the issues that make the next checkpoint testable, drive them to a preview or a local run, test the build, collect the person's feedback, and plan the next pitch from it. Replaces `bd-iterate`. |
| `bd-iterate` | **Deprecated.** The earlier name of `bd-traverse`. It prints a notice and runs `bd-traverse`. It is removed at the next major release. |
| `bd-smoke-jumper` | Autonomous PR smoke-testing — log into a preview deploy, run adaptive tests, post verdicts. |
| `bd-belay-on` | Reach a capability the session does not have: answer in the session, delegate to a sub-agent, or hand off to another session or a person, and resume with the result. |
| `bd-icefall` | **Draft.** Sweep every mapped project for stuck work: an issue or PR that should be moving and is not. Names the cause with its evidence and who clears it; separates waiting on nobody from waiting on a person. Read-only; built to run on a schedule. |
| `bd-system-questions` | Discovers the bound orchestrator MCP's tools at session start and routes questions by their descriptions. Answers questions about system health, in-flight jobs, project list, runner mode, KG refresh status, and more — any tool the server exposes is askable the day it ships (e.g. `get_issue_dispatch_status`, `get_tenant_health`, `list_in_flight_jobs`, `list_projects`, `get_runner_mode`, `get_kg_status`). |
| `bd-kg-create` | Bootstrap a new KG repo from the `bd-knowledge-graph-base` template. |
| `bd-kg-refresh` | Refresh a project's KG via the orchestrator's refresh rail: preflight, report scope, trigger, poll to serving, decide a held refresh, verify. |
| `bd-mega-kg-refresh` | Local, interactive KG refresh: merge upstream base template changes, interrogate the served graph, propose and test ingest changes with the user, PR manifest/ingest changes to the KG repo, then hand off to bd-kg-refresh for the snapshot. Triggers: "bd-mega-kg-refresh", "change the ingest", "why is X not in the KG", "interactive KG refresh". |
| `bd-kg-search` | Hybrid-search the bound KG directly without running a full build-up/build-down session. |
