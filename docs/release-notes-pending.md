# Pending release — what `testing` carries that `main` does not

**Status:** open. `testing` is not merged to `main` on any schedule tied to this work. The operator cuts the release when other work is ready too. This file records what the release will contain and what must be decided at that moment.

**Rule for contributors and agents:** do not propose or perform a `testing` → `main` merge, tag, or catalog repoint as part of feature work. Append to this file instead. The release procedure itself is in [Cutting a release](cutting-a-release.md).

## State at time of writing

| Item | Value |
|---|---|
| `main` release | `v2.0.0`, the `builddown` catalog entry's `version` |
| `testing` version | none: Dev installs update by commit ([`CLAUDE.md` → Conventions](../CLAUDE.md#conventions)) |
| Commits on `testing` not on `main` | 1 at `2862f08` (the back-merge, #179) |
| Release tag the merge will need | `vX.Y.Z`, chosen at the cut ([Cutting a release → The number](cutting-a-release.md#the-number)) |

## What the release carries

Grouped by skill under a bold heading per area. One line per landed PR, as `#<PR> <issue> — what changed`. Changes that ship nothing in the plugin (repo docs, workflows, ADRs) go last, under **Repo configuration (not shipped in the plugin)**.

**Planning, PR review and stuck work**
- #181 — Revise eight workflows, rename `bd-iterate` to `bd-traverse` with a compatibility notice, add the read-only `bd-icefall` draft, and include 11 eval cases and a static skill checker.

**Repo configuration (not shipped in the plugin)**
- #180 BDS-121 — `CLAUDE.md` keeps what every session needs (conventions, writing a skill, confirming a change, the bindings the skills read) and asks every PR to add its line here; the release procedure, the version model's release half and the catalog's shape move to `docs/cutting-a-release.md`, which adds drafting the notes from this list, checking the README's channel text, and resetting this file; ADR 0002 records the removed handoff block and ADR 0004 the claude.ai result behind the README's chat step, which now says **Check for updates** moves an installed `builddown` to a new release; `bd-shared/README.md`, which ships, points to `CLAUDE.md`'s Conventions for the version rule.
- #185 — The `CLA Assistant` workflow runs only from a pull request comment: the `pull_request_target` trigger failed at startup, and a maintainer now starts the check with the comment `recheck` (the same change as AII-2232).

## Decisions to make at release time

- The `bd-iterate` deprecation calls for a minor release. Keep the redirect until the next major release ([Cutting a release](cutting-a-release.md#the-number)).
- For `bd-icefall`, identify the first AI-Implement release that serves each orchestrator tool listed below.

## Items to append

Add a dated line here whenever `testing` gains something the release will need.

- 2026-12-03 — reset after v2.0.0, on `testing@2862f08` (the back-merge, #179).
- 2026-12-12 — Five skills cut back to what current models need (Opus 5.5, Sonnet 5.5, Fable 5.2), after Anthropic's "Unhobbling agent harnesses" post. `bd-build-up`, `bd-build-down` and `bd-summit-push` lose their environment tables and opening declarations, the scripted read order and connector call names, the pre-drafted conflict comments, the Key Principles recaps, and the emphasis; they keep every approval gate, the round cap, the trigger readiness gate, the filing check, and every orchestrator fact. `bd-belay-on` is rewritten around three moves (answer in the session, delegate to a sub-agent, hand off across sessions), stops only the work that depends on the answer, and names its file `belay-{topic}.md`. `bd-summit-push` drops the per-repo Blindspot Table for the KG recon and `issue-shape.md` § Rubric evolution, and reads the shared tracker adapters. `bd-build-down` § 2d item 6: the session checks a PR older than 5 days itself and escalates only when its context shifted. `bd-iterate` is renamed `bd-traverse` (a wave is a pitch; the `Iteration record` is the `Traverse record`, and the old name is still read); before a checkpoint it also measures what the checkpoint's question lets a session measure, and gives the person the evidence. `bd-iterate` stays as a redirect with a notice.
- 2026-12-12 — The same change, checked against the post's text. `bd-build-down`, `bd-build-up` and `bd-summit-push` say when a session is done. `bd-build-down` names the stops to avoid and the ones that stay (a pattern break, a fix plan in a feature-branch tree, the top-of-tree PR), and says what is scarce: gap-fill rounds and the user's attention, not the session's reading. `bd-build-up` runs filing to its end after approval. `bd-shared/ste.md` loses its check-before-you-send line. `bd-shared/session-start.md` ends with a rule to tell the user about a problem with the skills or the session (a missing shared file, a connector tool that fails with no error, a credential that does not work).
- 2026-12-12 — The same treatment for `bd-super-build-down`, `bd-smoke-jumper` and `bd-mega-build-up`. All three lose their environment tables, opening declarations and connector call names, and say when a session is done. `bd-super-build-down`: the 10-PRs-an-hour benchmark is a pace, not a limit, and the per-PR minute targets are gone; the `bd-summit-push` Mode 2 scan runs when merge order is a real question, not at a fixed 5 PRs; the never-auto-merge list is folded into the Tier 3 triggers (13); a Tier 1 candidate whose smoke test could not run is reported and not merged; the grouped-tree loop says how long to wait between cycles and when to stop; the final report is defined; the Jira notes are gone from this Linear-only skill. `bd-smoke-jumper`: `requires` drops `browser`, because a Backend/Service PR needs none and the skill reports "smoke-testing unavailable" per target; the 5–10 minute time box becomes typical costs, and an unchecked acceptance criterion rules out a clear verdict; the placeholder Workstream Profile Table gives way to checks derived from the acceptance criteria, the repo's `CLAUDE.md` and the KG; the report gains optional `KG priors` and `Not checked` sections. `bd-mega-build-up`: the Red flags list becomes six rules that do not bend; filing runs to its end after Gate 2. `bd-shared/trackers/linear.md` loses the pair-pattern line, which contradicted `decision-docs.md`. Decided 2026-12-12: in `bd-super-build-down` a skipped smoke test is reported and holds the merge.
- 2026-12-12 — `bd-icefall` added as a draft: a read-only sweep of every mapped project for stuck work (parks, dispatch dedup, a dependent nobody released, a child that holds its tree, a PR nobody triaged), with what waits on nobody kept apart from what waits on a person; it reads `list_issue_statuses`, `list_open_pulls`, `list_in_flight_jobs`, `get_tenant_health`, `list_projects`, `list_dispatch_reservations` and `get_issue_dispatch_status`, and checks for each by name. An eval suite starts (`docs/evals.md`): `plugin/evals/` holds 11 cases for `claude plugin eval` (4 triggering, 7 gates) over three standalone mock servers, and `scripts/check-skills.py` checks cross-skill paths and cited sections. The suite loads in Claude Code 2.1.335; no case has run on a model yet. `plugin/evals/` ships inside the plugin folder, because that is where the command looks for it.
- 2026-12-15 BDS-125 — `anchor-verification.md` gains a "Find every place, not only one" section with three rules for lists, removed settings, and changed functions, plus three new observed cases (AII-2407, AII-2408, AII-2419).
- 2026-12-15 BDS-126 — `plan-review.md` added to `bd-shared`: a review loop that runs after the filing check, before filing, with up to 4 rounds and a new reviewer per round; `bd-build-up` gains the simplest-design rule at the start of § Issue design and a pointer to the loop after the filing check paragraph.
- 2026-12-31 BDS-127 — `bd-kg-refresh` does a correct refresh in base mode (an orchestrator with no KG repository): a `## Base mode` section skips the snapshot PR, the base drift check and the stamp check, handles the hold cause `no-baseline`, and prints no `null` stamp. `bd-shared/kg-binding.md` defines base mode, and `bd-system-questions` question 6 looks up the refresh PR only when `kg.sourceRepo` is a repository name. Customer mode does not change.
- 2026-12-31 BDS-128 — `bd-kg-create` and `bd-mega-kg-refresh` stop at their first step in base mode (an orchestrator with no KG repository) with a message that points to `bd-kg-refresh`, `bd-kg-search` and the KG base repository; customer mode does not change.
