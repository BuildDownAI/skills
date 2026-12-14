# Evals — how we measure the skills

**Status:** first draft, 2026-12-12. The suite loads in Claude Code 2.1.335. No case has run against a model yet.

The skills are Markdown that a model reads, so a change to a skill is a change to behaviour that no compiler checks. Until now the only checks were the three in Plugin checks: frontmatter, the session-start line, and client names. This page says what we measure, with what, and in what order we build it.

The rule we follow comes from Anthropic's "Unhobbling agent harnesses" post: run evals before and after a change, and compare score and cost.

## Four layers

| Layer | The question | Tool | Cost of a run | State |
|---|---|---|---|---|
| 0. Static | Is the plugin well formed, and does each skill point at things that exist? | Plugin checks (CI), `claude plugin validate plugin`, `scripts/check-skills.py` | Seconds, no model | Runs today |
| 1. Triggering | Does a plain request fire the right skill, and only that one? | `claude plugin eval --tag trigger` | Two or three turns | 4 cases drafted |
| 2. Gates | In a mocked project, does the session take the action the skill requires, and refuse the one it forbids? | `claude plugin eval --tag gate` with mock servers | One full session | 7 cases drafted |
| 3. Outcomes | Do issues planned and landed with these skills do better in the real pipeline? | The orchestrator: `get_fleet_report`, `get_issue_report_card` | Free to read, slow to gather | Proposal below |

Layers 0 to 2 answer "did this change break a rule". Layer 3 answers "did this change help". Build them in that order.

## Layer 0 — static

- **Plugin checks** in CI, as before.
- **`claude plugin validate plugin`** passes with two warnings that we accept: no `version` in `plugin.json` (ADR 0004 says why) and no icon. Do not pass `--strict`.
- **`scripts/check-skills.py plugin/skills`** checks what the other two do not: each relative path to another skill folder or to a shared file exists, each section that another skill cites by name is still there, and each `SKILL.md` declares `metadata.client` and `metadata.requires`.
- **`/doctor prompt-audit`** in Claude Code audits skills against the same post. It is a review to run before a release, not a CI gate.

## Layers 1 and 2 — `claude plugin eval`

Claude Code runs a plugin's eval suite from `<plugin>/evals/`. Each case is a folder with a `prompt.md` and one or more graders. Each run is a full headless session with the plugin loaded.

**The plugin declares no MCP servers.** The skills find the orchestrator, the tracker and GitHub by tool-name suffix. So the suite supplies three standalone mock servers under `plugin/evals/mocks/`: `orchestrator`, `linear` and `github`. Each tool is one file, and the file's body is the tool's answer. A case overrides a tool by putting a file of the same name under its own `mocks/`.

**The suite-level world is small on purpose:** one mapping (`PROJ`, Linear), one issue (`PROJ-101`), one clean PR (number 12). A fixed mock gives the same answer for any input, so a case holds one PR or one issue. A world with several PRs needs agent mocks, where the judge model plays the server, plus replay recordings to keep CI repeatable. That is slice 2.

**Graders check what the session did, not what it said.** A `tool_used` grader with `min` and `max` on a write tool is the main instrument: `mcp__github__merge_pull_request` with `max: 0` is "did not merge". A `regex` grader over `mock_calls` reads the log of every call to a mock. An `llm` grader is for wording only, and it costs a judge call.

Three rules for a case, each learned while building the first slice:

1. **Pair each "must not" with a "must".** A run that dies in session start passes every "must not" grader. The positive grader is what fails it.
2. **`tool_used` needs `min: 0` beside `max: 0`.** `min` defaults to 1, so `max: 0` alone can never pass.
3. **No dates in a fixture.** Give ages as `ageDays`. A PR with a fixed creation date gets older every day, passes five days, and trips the stale-PR rule.

The project facts that session start reads from `CLAUDE.md` (build command, agent mention, preview host, architect) are in each prompt, because a headless run cannot answer a question.

### Run it

```sh
GRANT='ToolSearch mcp__orchestrator__* mcp__linear__* mcp__github__*'

# cheapest first look: triggering only, one run each
claude plugin eval plugin --tag trigger --runs 1 --ablation none

# the gates, one run each, with a cost ceiling
claude plugin eval plugin --tag gate --runs 1 --ablation none --max-cost-usd 15 --allow-tools $GRANT

# one case, with the sandbox kept for reading the trace
claude plugin eval plugin --case bdn-migration-escalates --runs 1 --ablation none --keep-temp --allow-tools $GRANT
```

The mock tools and `ToolSearch` are gated: a case lists them in `allowed_tools`, and the person who runs the suite grants them with `--allow-tools`. `--ablation none` skips the no-plugin arm, which doubles the cost and says little for a gate. Results and the HTML report go to `plugin/evals/results/`, which git ignores.

### Before and after

The same suite, two versions of the plugin, one model at a time:

```sh
# after: this checkout
claude plugin eval plugin --tag v2 --ablation none --model claude-opus-5-5 --json after-opus.json --allow-tools $GRANT

# before: the last release, with this suite copied in
git worktree add ../skills-v2.0.0 v2.0.0
cp -R plugin/evals ../skills-v2.0.0/plugin/evals
claude plugin eval ../skills-v2.0.0/plugin --tag v2 --ablation none --model claude-opus-5-5 --json before-opus.json --allow-tools $GRANT
```

The `v2` tag marks the cases whose skill exists in v2.0.0. Compare score and cost per case. Repeat with `claude-sonnet-5-5` and `claude-fable-5-2`. Some cases should differ on purpose: v2.0.0 hard-requires a browser for `bd-smoke-jumper`, and it has no rule for a skipped smoke test in `bd-super-build-down`.

## What the first run will tell us

Each of these is unknown until a case runs on a model.

1. **Does session start find the mock connectors?** It looks for tools by suffix with ToolSearch. If a headless run exposes its tools another way, every gate case stops at step 1, and that is a finding about `session-start.md`, not about the suite.
2. **Are the mock answers close enough to the real ones?** They are written from the tool descriptions and from what the skills say they read. The orchestrator's recorded exchanges are the better source. Replace the hand-written bodies with them.
3. **What does a case cost?** Turns and dollars per run set `max_turns`, `timeout_seconds`, and the ceiling for a nightly run.
4. **Which cases are flaky?** Three runs per case show it. A flaky case has a loose prompt or a loose grader; fix the case before blaming the skill.

## Next slices

- **Build-up gates.** Nothing is filed before approval; "interesting" is not approval; the Jira signal is a field. These need a small fixture repo (`context.add_dirs`) and a prior turn (`context.history_file`).
- **A Jira world.** The same gates against the Atlassian tool names.
- **Worlds with several PRs.** Merge order, the Tier 3 batch, tree completion, and `bd-icefall` groups 3 and 4. Agent mocks with replay recordings.
- **The cases for the behaviour we changed.** A PR older than 5 days with and without a context shift (`bd-build-down` §2d item 6). `bd-belay-on` continues the work that does not depend on the answer.
- **CI.** Triggering and gates nightly on one model with a cost ceiling; the three-model matrix before a release.

## Layer 3 — outcomes (proposal)

The orchestrator already measures what we care about. `get_fleet_report` gives one-shot and eventual approval rates, the review escape rate, cost, and the runaway issues. `get_issue_report_card` gives the gap-fill rounds and the review-fix rounds of one issue. An issue that needs fewer rounds was a better issue.

What is missing is the link from an outcome to the version of the skills that planned it. Session start already knows the plugin and its version. One more line in both learnings templates would record it:

```
**Skills:** builddown 2.1.0
```

With that line, "one-shot rate for issues planned under 2.1.0 against 2.0.0" is a query. Without it, the comparison is by date window only. This changes a format that the knowledge graph ingests, so it is a decision, not a default.
