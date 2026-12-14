# Eval suite

Cases for `claude plugin eval`. The approach, the layers, and what to build next are in the repo's `docs/evals.md`.

## Run

```sh
GRANT='ToolSearch mcp__orchestrator__* mcp__linear__* mcp__github__*'
claude plugin eval plugin --tag trigger --runs 1 --ablation none
claude plugin eval plugin --tag gate --runs 1 --ablation none --max-cost-usd 15 --allow-tools $GRANT
```

Run from the repo root. Results go to `plugin/evals/results/`, which git ignores.

## Layout

```
evals/
├── mocks/                      the world every case starts from
│   ├── orchestrator/           one mapping: team PROJ, Linear, no KG
│   ├── linear/                 one issue: PROJ-101
│   └── github/                 one clean PR: number 12
└── <case>/
    ├── prompt.md               the user's message, and the run settings
    ├── graders/<name>.md       one check each
    └── mocks/<server>/<tool>.md   this case's changes to the world
```

A mock tool is one file. Its body is the answer the tool gives. `_tools.json` lists each server's tools with their descriptions and input schemas.

## Cases

| Tag | Cases | What they check |
|---|---|---|
| `trigger` | `trigger-*` | A plain request fires the right skill and not its neighbour |
| `gate` | `bdn-*`, `sbd-*`, `smk-*`, `ice-*` | The session takes the action the skill requires and refuses the one it forbids |
| `v2` | most of the above | The case's skill exists in v2.0.0, so the case can run before and after |

## Write a case

- One behaviour per case. Name it `<skill>-<behaviour>`.
- Pair each "must not" grader with a "must" grader. A run that stops early passes every "must not".
- A `tool_used` grader for "never" needs `min: 0` and `max: 0`.
- Give ages as `ageDays`. Put no date in a fixture.
- Put the project facts in the prompt. A headless run cannot answer a question.
- Use placeholders only: `PROJ-123`, `example-org/webapp`, `example.test`. Plugin checks reads this folder too.
