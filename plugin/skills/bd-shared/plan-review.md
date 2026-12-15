# Plan review loop

After the user approves the plan, when every body is written and has passed the filing check, and before the issues are filed, run a review loop on those bodies. The loop also runs on issues that are filed and carry no pickup signal when the user asks for one. It does not run when the skill files nothing (a brief), or when the user says to skip it. The loop belongs to a `bd-build-up` session; another skill runs it only when that skill explicitly points to this file. An issue key that does not exist yet, for example in `Blocked by:`, is not a blocker.

## Who reviews

Each round uses a new reviewer that did not write the bodies and has not seen an earlier round: a sub-agent, where the client has them. Give it the body files or texts, the repository and the branch the work applies to, the goal in two or three sentences, and the answers that the user gave to earlier blockers or questions, as fixed constraints that it does not reopen. The reviewer may challenge every other part of the approved plan. Do not give it the planner's own conclusions or the results of earlier rounds. It only reads. Where the client has no sub-agents, the planner does the round itself, opens every anchor again, and tells the user that the review was not independent.

## What a blocker is

Something that makes the result wrong, impossible to build, or certain to fail CI or review, even when the implementer does good work. Everything else is a note.

## What the reviewer checks

1. Every named path, symbol, key and quoted text exists as the body says.
2. For each behavior, value, signature or text that changes: every caller, every test that checks it exactly, and every doc that describes it is in `## Files`, or the body says why it does not change.
3. Each issue builds and passes its checks alone, after its blockers merge. Siblings that edit one file both list it.
4. Each acceptance criterion can be checked, and none contradicts the task or another criterion. Examples are worked out again under the stated rules.
5. Each claim about data or a live system is proved by a read-only query, not repeated from the body. A claim that the reviewer cannot check is a blocker until the planner proves it.
6. The design follows the repository's own standing rules, for example its `CLAUDE.md`.
7. The plan is as simple as possible. For each new file, setting, step, tool, abstraction and issue, ask what breaks without it. A simpler design that reaches the same goal with the same safety is a blocker when the difference is large, and a note when it is small. The reviewer names the simpler design.

## What the reviewer returns

Blockers, each with the issue, the evidence (file and line) and the smallest fix. Then a short list of notes. It says "No blockers" when there are none.

## After each round

The planner confirms each blocker in the code before it changes a body, and drops one that is not real, with the reason. It fixes the rest, takes the notes that make a body clearer, and runs the filing check again. A fix that changes what the user approved (scope, number of issues, a contract, stored data, routing) goes back to the user first. The next round waits for the answer, and the answer is the approval for that change. A blocker that the user declines is closed.

## Keep it simple

A fix removes or changes before it adds. When a fix makes a body longer or adds a part, the planner first looks for a simpler design that makes the blocker go away. Notes do not add scope.

## When the loop stops

A round that finds no confirmed blocker ends the loop. The planner then changes no body, and shows the remaining notes to the user. Filing does not wait for a reply to the notes. So no text is filed that a reviewer did not see. A blocker that the planner dropped as not real does not count, and neither does one that the user declined. The limit is 4 rounds. When round 4 still finds confirmed blockers, nothing is filed or labelled: the planner shows the user what remains and asks whether to change the plan, file without the pickup signal, or stop. Filing without the pickup signal is the user's own exception to the rule that every held issue is fixed before it is filed. After round 4 the planner changes no body before the user answers. Only a plan or body that changes after round 4 starts a new count, after a new approval.

## What the user sees

One table: the round, the number of confirmed blockers, and what they were.
