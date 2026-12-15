# Anchor verification

An **anchor** is any concrete name a plan or an issue body relies on: a file path, a module, an exported function or class, an HTTP route, a database table, a settings key, an environment variable, a CI job, a workflow file. Anchors tell the implementer where to look and what to reuse. A wrong anchor sends the agent to a place that does not exist, and the pipeline reads the body cold.

## The rule

Every anchor is verified in the repository before it is written into a step, a body, a comment, or a doc draft. Verification means:

1. Open the file at the path. Confirm it is the file the sentence describes, not a neighbour one path segment away.
2. For a symbol, grep for its definition or export inside that file. Cite the path and the symbol name together.
3. For a route, a table, a key, or a job name, grep for the literal string.
4. Record what was checked (path and line) in the session's working notes. The body carries the path.

## Find every place, not only one

When an issue changes something that more than one place can name, the rule above proves an anchor exists but does not find the other copies. Search for each before the issue is filed.

1. **A key or value added to a list:** search the repository, docs included, for a neighbouring entry of that list; every hit that lists the same entries is a copy that must change. Search inside a file the issue already names too, because one file can hold two copies. Each copy goes into `## Files`, or into the body with the reason it does not change.
2. **A setting removed or renamed:** search for its key, its display label, and the route of the page that shows it; operator-facing messages name a setting by its label, not its key. Each hit goes into `## Files`, or into the body with the reason it does not change.
3. **A function, warning or output whose behavior changes:** search for every caller of that function, not only for the callers of the function the plan started from. Each caller goes into `## Files`, or into the body with the reason it does not change.

## What does not count as verification

A repository doc, a memory file, a KG hit, a handoff document, an earlier issue body, a comment.
These are claims. They go stale: modules are deleted, launchers move, functions are renamed.
Treat a name from any of these as a lead to verify, never as a fact to cite.

## When verification fails

Correct the anchor to what exists, or drop it. Never carry a name forward on the strength of the source that supplied it. When a repository doc is the stale source, record that as a finding — a docs task in the plan, or a comment on the issue — because the next reader will trust it too.

## Observed cases (AI-Implement)

- `docs/issueless-runs.md` named `src/kg-push-token-vending.ts` as the push-token endpoint. The module had been deleted a week earlier (AII-583). The doc was the only source.
- A feature parent named `docker-entrypoint.sh` as the launcher of the KG sidecar. The script only runs `exec node dist/index.js`; the launcher is the `KgSidecar` class in `src/kg-sidecar.ts`. The claim came from a handoff document and was repeated into three places before the file was opened.
- AII-2407 (2026-12-14) — Adding a key to the allowed model settings keys list named one table row of `docs/workflow-envelope.md` but missed the type block in the same file that lists the same keys; found by the roll-up review after all children merged.
- AII-2408 (2026-12-14) — Removing `reviewMaxTurns` named the setting's key but missed two texts that name it by its label "Review Max Turns" and its admin page; required two fix passes.
- AII-2419 (2026-12-15) — Quieting a warning named the callers of one config decoder function but missed four other callers of the same decoder; spawned a new issue (AII-2424).

## Tool scope

[`tools/verify-issue-files.py`](./tools/verify-issue-files.py) checks the `## Files` list: paths exist, `Create:` targets do not, shape limits hold. It does not check symbols, routes, tables, or keys named in prose. Those are verified by hand, per this page.
