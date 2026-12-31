---
name: bd-mega-kg-refresh
description: "Local, interactive KG refresh: interrogate the served graph, propose and test ingest changes with the user, open a PR on the KG repo with manifest/ingest changes, then hand off to bd-kg-refresh (the rail) to produce the snapshot. Trigger when the user says 'bd-mega-kg-refresh', 'change the ingest', 'why is X not in the KG', or 'interactive KG refresh'. Use plain bd-kg-refresh when local iteration is not needed."
metadata:
  suite: builddown
  client: any
  claude-code-phases: [3, 4, 5]
  claude-code-reason: "phases 3–5 edit and push the KG repo from a local checkout"
  requires: [orchestrator, github]
---

# bd-mega-kg-refresh Skill

Local, interactive KG refresh running in the KG source checkout. Reads the served graph, proposes ingest changes with the user one decision at a time, tests them locally, opens a draft PR on the KG repo with only manifest/ingest changes and proves it with the rail's own dry run, then hands off to the rail (bd-kg-refresh) to produce and serve the snapshot.

**One rule above all:** the laptop never pushes `snapshot/`. The only pushes this skill makes are manifest/ingest changes on a `kg-ingest/*` branch, and a base template merge on a `kg-upstream/*` branch, each through a PR.

## Steps

### Phase 1 — Bind and orient

1. **Session start.** Run `../bd-shared/session-start.md`; its printed lines open the reply. This resolves the orchestrator connector prefix (`<prefix>`), the repo slug, and the full binding (including `kg`). Stop with "This project has no KG bound." if `kg.present` is `false` or absent. Then, if `kg.present` is `true` and `kg.sourceRepo` is `null` (base mode, `../bd-shared/kg-binding.md`), print "This orchestrator is in base mode: it has no KG repository, so this skill has no ingest files to change. An ingest change goes to the KG base repository <kg.baseRepo>. To search the graph, use bd-kg-search. To refresh it, use bd-kg-refresh." and stop. `<kg.baseRepo>` is the binding's value, or `BuildDownAI/bd-knowledge-graph-base` when that value is `null`.

   Fields resolved for this skill:

   | Field | Source | Notes |
   |---|---|---|
   | `<prefix>` | session-start step 1 | Orchestrator connector prefix for all `mcp__<prefix>__*` calls |
   | `kg.present` | binding (step 3) | Stop if `false` or absent |
   | `orchestratorUrl` | binding (step 3) `kg` | Orchestrator URL for the rail handoff |
   | `kg.sourceRepo` | binding (step 3) | The KG source repo (`owner/name`) |
   | `mcp__<prefix>__<kg.searchTool>` | prefix + binding `kg.searchTool` | Orchestrator hybrid-search tool (the resolved composite name) |

2. **Check your role.** Before any orchestrator call, confirm the session has admin access.
   - Call `mcp__<prefix>__get_session_identity`. Apply `../bd-shared/orchestrator-auth.md` (expiry warning; 401 recovery applies to every subsequent orchestrator call in this skill, across all phases). Read `role` from the result. If `role` is not `admin`:
     - Print: "This skill needs an admin account on the orchestrator. Your MCP session is signed in as `<email>` with role `<role>`. Ask an admin to change your allowlist entry, or ask them to run the refresh."
     - Stop.

3. **Establish the KG source checkout.** This skill runs in the KG source checkout. Confirm the working directory contains `sources.yml` and the Python ingest package. If the checkout does not exist locally:
   - Clone: `gh repo clone <sourceRepo> <local-path>`
   - Set up the venv and install dependencies:
     ```bash
     cd <local-path>
     ./setup.sh
     ```
   - Announce: "KG checkout ready at `<local-path>`."

4. **Orient.** Read `sources.yml` — list every `code_repo`, `secondary_repos` entry, `docs_sites`, classifier rules, and namespace. State counts: "N sources, M docs sites, classifier has K rules." This is the baseline for Phase 3 decisions.

5. **Check upstream base drift.** Call `mcp__<prefix>__get_tenant_health` and print the `hint` of its `base:drift` row, for information only: no `hint` means the KG repo is level with the base template's default branch, `derivative is N commits behind base; …` gives the count, and `base drift unknown` means the orchestrator could not compare the two repos. Q0 in Phase 3 counts the drift itself, against the branch it would merge. Do not run `git merge upstream`, do not create a `kg-upstream/` branch, and do not open any PR in this step.

---

### Phase 2 — Interrogate the served graph

Goal: understand what the graph currently contains and what is missing, stale, or wrong.

1. **Read the spine stamp.** Call `kg_neighbors` on the spine IRI (as defined in `../bd-shared/kg-recon.md`) via `mcp__<prefix>__kg_neighbors`. Record the `dcterms:modified` stamp and per-part triple counts. Announce: "Served graph as of `<stamp>`. Parts: `<counts>`."

2. **Run 3–5 hybrid searches.** Derive search terms from the user's named topics (ask: "What concepts or recent tracker activity should I search for?").

   For each search: call `mcp__<prefix>__<searchTool>` (the resolved search tool from Step 1) with the term. Record what was found and what was absent.

3. **Produce a gap table.** Synthesize the searches and spine inspection into one table:

   | Source | Expected | Found |
   |---|---|---|
   | `<repo or docs site>` | `<what should be there>` | `<what the graph returned>` |

   Include every source in `sources.yml`. Mark each as: ✓ present, ⚠ stale or thin, ✗ absent. Add a "not in sources.yml" row for any topic the user names that has no source entry. Call `mcp__<prefix>__list_projects`, and mark any repo or team in its list but not in `sources.yml` as "rail will add" — the rail's reconcile step handles those automatically.

---

### Phase 3 — Propose ingest changes with the user

**Needs clone: this phase edits and pushes the KG repo.** Run `../bd-shared/session-start.md` step 0 — if in a chat session, it prints the needs-Claude-Code line and stops.

Work through the gap table from Phase 2. Gather the facts (read `sources.yml`, the ingest code, the served graph) first — each question gives the user a single decision.

Format each question exactly:

```
❓ **Q{n}** — **{Decision title}**: {Question in STE. One decision. Name each option and what
it does. State each trade-off as a concrete outcome, not a category.}

➡️ {Recommended answer, stated plainly, with the reason in its own sentence.}
```

Facts are the skill's job — read the code and the manifest before each question. Never ask the user something the code already answers.

**Decision domains — one question per domain that the gap table flags:**

**Before Q0 — find the base and count its new commits.** This phase runs only in Claude Code, so the count uses git:

1. **Find the base.** Read `base_repo:` from `sources.yml` as the orchestrator reads it. A string is the base's `owner/repo` slug. A mapping gives `slug:` and an optional `branch:`. With no `base_repo:`, use `BuildDownAI/bd-knowledge-graph-base`. A value that is not an `owner/repo` slug (a URL is not one) gets the same default, and the orchestrator also ignores it: say so. `<base-branch>` is `branch:`, or `main` when it is absent. A branch that starts with `-`, or contains whitespace, `..` or `:`, is unsafe: use `main` and say so.
2. **Fetch and count.**
   ```bash
   git remote add upstream https://github.com/<base-slug>.git 2>/dev/null || git remote set-url upstream https://github.com/<base-slug>.git
   git fetch upstream <base-branch>
   git rev-list --count HEAD..upstream/<base-branch>
   ```
   The count is N. Then run `git merge-base HEAD upstream/<base-branch>`. If it finds no common commit, this KG repo has never merged the base: a repository made from a GitHub template starts with its own single commit. N then counts every commit on the base branch, and the first merge needs `--allow-unrelated-histories`, with a conflict in every file that differs between the two sides. Say both in Q0.
3. **Group the commits.** Run `git log --oneline HEAD..upstream/<base-branch>` and group the commits by path prefix:

   | Bucket | Path prefix |
   |---|---|
   | Learnings | `learnings/` |
   | Ingest | `kg_ingest/` |
   | Query / serve | `kg_query/` |
   | Ontology and shapes | `ontology/` |
   | Docs | `docs/`, `README` |
   | Other | *(everything else)* |

   Omit any bucket with no commits. If no commits fall into a recognized bucket, show the full raw `--oneline` log. The grouped summary goes in Q0 and in the PR body.

❓ **Q0** — **Upstream base merge**: The base template's `<base-branch>` has N commits that this KG repo has not merged. Do I merge them now, before the ingest manifest changes?

**Options:**
- **Merge now** — creates branch `kg-upstream/<YYYY-MM-DD>`, merges `upstream/<base-branch>`, and runs the Phase 4 fast loop. Then it pushes the branch, opens it as a draft PR on the KG repo, proves it with the PR's dry run, and marks it ready (Phase 5), before Q3.
- **Skip** — proceed directly to Q3; the upstream drift remains unaddressed this session.

➡️ Merge now when N > 0 — base changes may include accepted learnings, classifier updates, KGB marker list changes, or ingest improvements that affect this refresh. Skip only when N = 0 or you explicitly defer to a later session.

**On yes — upstream merge flow:**

1. Create the branch from the derivative's current default branch:
   ```bash
   git checkout -b kg-upstream/<YYYY-MM-DD>
   ```

2. Merge without committing, then put back this KG repo's own `snapshot/`:
   ```bash
   git merge --no-ff --no-commit upstream/<base-branch>
   git restore --source=HEAD --staged --worktree -- snapshot/
   ```
   Add `--allow-unrelated-histories` to the merge only for the first merge, when the count found no common commit. The restore settles any conflict under `snapshot/` and drops any snapshot file the base added, so `snapshot/` stays the rail's output.

3. **If there are conflicts:** Run `git status` to list every conflicting file. Stop with:
   > "Merge conflicts in: `<file-list>`. Resolve these by hand, `git add` each file, then tell me to continue. Do not commit: the next steps commit the merge. **Never resolve `sources.yml` conflicts by taking the upstream version** — `sources.yml` encodes this derivative's scope and must not be overwritten with the base template's example project."
   Do not auto-resolve any conflict.

4. **On clean merge:** Run the full Phase 4 fast loop on the `kg-upstream/<YYYY-MM-DD>` branch. `snapshot/` is never staged at any point.

5. **Commit, PR and prove it.** Check that nothing under `snapshot/` is staged (`git diff --cached --name-only -- snapshot/` prints nothing, Phase 5 step 2's rule), then commit the merge and push the branch. `git commit` takes only staged changes, so unstaged `snapshot/` files the fast loop left stay out of it:
   ```bash
   git commit -m "kg-upstream: merge base <base-branch>@<short-sha> (<N> commits)"
   git push -u origin kg-upstream/<YYYY-MM-DD>
   ```
   `<short-sha>` is `git rev-parse --short upstream/<base-branch>`. Then follow Phase 5 from its step 4, with these differences:
   - The PR title is the commit message.
   - The PR body is the grouped summary, then the Snapshot delta the base changes predict (usually none).
   - In the learnings comment, **What changed** is "Merged N commits from the base template's `<base-branch>` (`<short-sha>`).", **Why** is the grouped summary, and **What the user rejected** is "n/a (upstream merge)".

6. **Wait for merge.** Announce the PR URL, then say:
   > "Merge the `kg-upstream/<YYYY-MM-DD>` PR, then confirm here. After it merges, run `git pull` on the default branch so Q3–Q5 decisions are based on the post-merge state."
   Do not continue to Q3 until the user confirms the upstream PR is merged.

**On no / skip:** Proceed directly to Q3 with no further reference to the upstream merge in this session.

---

❓ **Q3** — **Docs sites**: For each repo that lacks a `docs_url` but has published docs, should a docs site entry be added? Versioned docs sites need `documents_branch:` to pin which area the ingest targets.

➡️ Add docs sites for repos with published docs; skip repos with only inline README docs.

---

❓ **Q4** — **Classifier rules**: Does the gap table show learning or decision content being missed or mis-classified? Should classifier rules be added, tightened, or broadened?

➡️ Tighten rules that produce noise; broaden rules that miss content the user names as important. Read the classifier code before recommending specifics.

---

❓ **Q5** — **Namespace**: Is the KG namespace in `sources.yml` still correct for the project's current identifier scheme? A namespace change requires re-minting all IRIs — propose only if the existing namespace is actively wrong.

➡️ Keep the existing namespace unless the user confirms that IRI stability is not a concern.

---

After all decisions are settled, summarize them in STE (`../bd-shared/ste.md`) and ask for approval:
- The changes: "I will make these changes to `sources.yml` and related files: `<list>`."
- The Snapshot delta: each snapshot part the changes should shrink, and why, or "none". Phase 5's gate rule reads it.
- The question: "When the fast loop is clean, do I push branch `kg-ingest/<date>-<slug>`, open it as a draft PR on `<sourceRepo>`, and mark it ready when its dry run passes the gate?"

Approval means an unambiguous yes ("yes", "go", "proceed"). A question or partial feedback is input for a revised summary, not approval.

---

### Phase 4 — Test locally

**Needs clone: this phase edits and pushes the KG repo.** Run `../bd-shared/session-start.md` step 0 — if in a chat session, it prints the needs-Claude-Code line and stops.

The fast loop runs locally. Phase 5 proves the result with the rail's own dry run, on the PR.

#### Fast loop — iterate quickly

Goal: verify that the manifest changes produce a graph that answers the Phase 2 gaps.

1. Apply the agreed changes to `sources.yml` and any classifier/ingest config files.

2. Run the ingest — this rebuilds `out/graph.trig` and the vector index in one pass:
   ```bash
   cd <kg checkout>
   ./setup.sh --tracker --secondary
   ```
   Check that `out/graph.trig` is non-empty.

3. Query the rebuilt local graph using the checkout's CLI:
   ```bash
   ./.venv/bin/kg-query search --hybrid "<term>"
   ```
   Run one query per Phase 2 search term. For the spine-stamp lookup use:
   ```bash
   ./.venv/bin/kg-query --neighbors <iri>
   ```
   Confirm that gaps marked ✗ or ⚠ are now ✓.

4. **Repeat** the fast loop for each round of changes until the gap table is clean. Do not proceed to Phase 5 while any expected source is still ✗ in the local graph.

---

### Phase 5 — PR the change and prove it

**Needs clone: this phase edits and pushes the KG repo.** Run `../bd-shared/session-start.md` step 0 — if in a chat session, it prints the needs-Claude-Code line and stops.

Branch, commit only the manifest/ingest changes, open a draft PR, prove it with the rail's own dry run, mark it ready, post the learnings comment. The orchestrator runs that dry run when a PR on its own KG source repo opens, and again on each push, when the PR changes `sources.yml`, `kg_ingest/`, `ontology/` or `snapshot/`, or comes from a `kg-upstream/` branch.

1. **Branch.** In the KG source checkout:
   ```bash
   git checkout -b kg-ingest/<date>-<slug>
   ```
   where `<date>` is `YYYY-MM-DD` (today) and `<slug>` is a 2–4 word kebab-case summary of the changes (e.g. `add-acme-docs-site`, `fix-classifier-decision-rule`).

2. **Stage by path — never snapshot/.** Add only the files the agreed changes touch:
   ```bash
   git add sources.yml
   git add <any changed classifier or ingest config files>
   # NEVER: git add snapshot/  — never stage anything under snapshot/
   # NEVER: git add .          — never glob-add the working tree
   ```
   If `git status` shows any changes under `snapshot/`, do not stage them. They must not appear in the PR. This is a hard rule: `snapshot/` is the rail's output, never the laptop's commit.

3. **Commit and push:**
   ```bash
   git commit -m "kg-ingest: <short description of changes>"
   git push -u origin kg-ingest/<date>-<slug>
   ```

4. **Open a draft PR** against the KG repo's default branch:
   ```bash
   gh pr create --draft --repo <sourceRepo> \
     --base <default-branch> \
     --title "kg-ingest: <short description>" \
     --body "$(cat <<'EOF'
   <summary of what changed and why, referencing the Phase 2 gap table>

   ### Snapshot delta

   <each part the changes should shrink, and why, or "none">
EOF
   )"
   ```

5. **Read the dry-run report.** The orchestrator posts one comment on the PR headed `## kg-refresh dry-run — <commit>`, with the detail and a `part | prev | new` table, and updates it after each push. Every 60 seconds, read it:
   ```bash
   gh pr view <pr> --repo <sourceRepo> --json comments \
     --jq '.comments[] | select(.body | startswith("## kg-refresh dry-run")) | .body'
   ```
   Use the report only when its commit is the branch head (`git rev-parse HEAD`). The dry run takes about as long as a refresh, and it waits behind any run that holds the rail, so keep reading while `mcp__<prefix>__get_kg_status` shows `running: true`. If that run is a held refresh (stage `awaiting-decision`), the dry run waits until someone decides it: say so, and offer bd-kg-refresh to decide it or the offline harness below. If three reads in a row find no report for the head while `running` is `false`, the orchestrator does not run the check for this repo: prove the branch with the offline harness below.

6. **Apply the gate rule.** A failed dry run's detail names each part the guard flagged: `<part>: shrank from <prev> to <new> lines (…)`, or `<part>: missing (was <n> lines)`. The guard flags a tracker part (`issue.nt`, `comment.nt`) that shrinks while tracker data holds issues, and any part that drops below half its size; a smaller shrink of another part passes it.
   - The detail reads "dry run passed": the gate passes.
   - The dry run failed, and each part its detail names as shrunk is one the Snapshot delta predicted: the gate passes. The refresh after the merge holds those shrinks for a decision, and bd-kg-refresh asks the operator to accept them.
   - The detail names a `missing` part or a shrink the delta did not predict, or the run failed for another reason: the gate fails. A refresh refuses a missing part outright. Go back to the Phase 4 fast loop, then commit and push to the same branch, which runs the dry run again. Repeat from step 5.

7. **Mark the PR ready** once the gate passes:
   ```bash
   gh pr ready <pr> --repo <sourceRepo>
   ```

8. **Post the learnings comment** on the PR:
   ```
   # ai-implement-kg-refresh-learnings

   **What changed:** <list of manifest/ingest changes made>
   **Why:** <root cause from the gap table — what was missing, stale, or mis-classified>
   **What the user rejected:** <any Phase 3 option the user declined, with their reason>
   **Guard table:** <the dry-run verdict, and each predicted shrink it showed>; operator decision expected at the refresh: yes/no
   ```
   The marker `# ai-implement-kg-refresh-learnings` must be the exact first line of this comment. This is the marker that `../bd-shared/kg-learnings-loop.md` reads back in Phase 7.

9. Announce the PR URL and ask the user to review and merge it.

**Offline alternative.** When no dry-run report arrives (step 5), prove the branch with the AI-Implement dev harness, from the AI-Implement project root. The harness clones the KG checkout's committed history only, so commit first. It fetches tracker data for every team itself when `ORCHESTRATOR_URL` and an admin credential (`AI_IMPLEMENT_ADMIN_TOKEN` or `ADMIN_ACCESS_CODE`) are set. Otherwise pass `--tracker-data <file>`, a file saved from the orchestrator's `GET /api/kg/tracker-data` with no `team`: an export of one team trips the guard on a graph with more teams. Do not invent or synthesize tracker data.
```bash
npm run dev:run -- --phase kg-refresh --workspace <kg checkout>
```
It runs the same guard locally and prints the part table. Apply the gate rule to it, and say in the PR that the offline harness proved it.

---

### Phase 6 — Hand off to bd-kg-refresh

Wait for the user to confirm the ingest PR is merged. Do not trigger the rail before the PR merges — the rail clones the KG source repo and will pick up merged changes only.

1. **Wait for merge.** Ask: "Tell me when the `kg-ingest/<date>-<slug>` PR is merged and I will continue." Do not poll GitHub; wait for the user's confirmation.

2. **Run bd-kg-refresh.** After the user confirms, invoke bd-kg-refresh. It will:
   - Preflight the orchestrator.
   - Report scope (the rail adds any missing repos or teams automatically).
   - Trigger the rail through the `trigger_kg_refresh` MCP tool.
   - Poll the rail until it serves, and ask the operator to decide a refresh the snapshot guard holds.
   - Verify the live graph.

   If the Phase 5 dry run failed only on predicted shrinks, say so when invoking bd-kg-refresh: e.g. "The dry run showed the predicted shrink of part `<part>` (<why>)." The refresh holds that shrink for a decision, and bd-kg-refresh shows the part table and asks the operator to accept or cancel it.

3. **Report the served stamp.** After bd-kg-refresh completes, read the `servedStamp` it reports. Announce: "Rail complete. Served graph as of `<stamp>`."
   - If `mcp__<prefix>__get_kg_status` is available (AII-595), use it to confirm the stamp. If it is not available, the stamp from bd-kg-refresh's poll output is sufficient.

---

### Phase 7 — Learnings loop

Follow `../bd-shared/kg-learnings-loop.md`.

The upstream base merge (`kg-upstream/<date>` PR) is not a derivative learning; nothing is filed to the base-note for it.

**Additional inputs:** After bd-kg-refresh completes, take the snapshot PR its Step 7a found and read two items from it. Step 7a finds none when the session cannot search GitHub; then skip both.

1. **`### Scope` section (AII-607):** The rail writes a `### Scope` section into the refresh PR listing any repos or teams it added to `sources.yml` on this run. Read it and include the delta as additional context for the learnings loop. If the Scope section is absent (rail predates AII-607), note its absence and proceed — this is not an error.

2. **`# ai-implement-kg-refresh-learnings` comment (AII-596):** If a comment with this exact marker is present on that PR, read it and use it as additional input to the base-note decision alongside the ingest report from Phase 5. If no such comment is present (uneventful run or rail predates AII-596), proceed without it — this is normal, not an error.

An uneventful refresh with no learnings comment and no base-relevant patterns files nothing. This step is advisory and never blocks.

---

## Notes

- **The laptop never pushes `snapshot/`.** The only pushes this skill makes are `sources.yml`, classifier rules, docs-site entries, and namespace changes on a `kg-ingest/<date>-<slug>` branch, and a base template merge on a `kg-upstream/<YYYY-MM-DD>` branch, each through a PR. The rail (bd-kg-refresh) produces the snapshot.
- **bd-kg-refresh** handles the orchestrator rail (preflight, trigger, poll, verify). This skill owns the ingest iteration; bd-kg-refresh owns the snapshot production.
- The binding format is canonical across all KG-aware skills (see `../bd-shared/kg-binding.md`).
- Phase 5's offline harness (`npm run dev:run`) must be run from the AI-Implement project root (the directory containing `package.json` with the `dev:run` script), not from the KG checkout. The PR's dry run has no such constraint.
- Admin-only skill, same rule as bd-kg-refresh.
