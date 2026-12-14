---
name: bd-traverse
description: "Prototype. Cross to a goal one pitch at a time, with a person testing a running build between pitches. Trigger this skill when the user says 'bd-traverse', 'traverse this', 'plan the next pitch', 'next checkpoint', 'resume the traverse', 'iterate on this', 'build this iteratively', 'plan the next wave', 'next milestone', 'resume the iteration', or describes a goal and wants to steer it by testing as it takes shape, not by approving a full plan first. bd-traverse reads the current code and the goal, picks the next checkpoint a person can test, files only the pitch of issues that reaches it, drives that pitch to a preview or a local run, tests it itself, collects the person's feedback, and plans the next pitch from what was built and what was learned. It repeats until the person says the goal is met. The goal can change between pitches. Replaces bd-iterate."
metadata:
  suite: builddown
  client: any
  requires: [tracker, github]
---

# Traverse Skill (prototype)

A traverse crosses a face one pitch at a time, from one secure stance to the next. bd-traverse builds toward a goal the same way. A **pitch** is the smallest set of issues that makes one **checkpoint** testable. A checkpoint is a running build, on a preview or on this machine, that a person tries and gives feedback on. After each checkpoint the skill plans again from the code that exists and from what the person said.

`bd-build-up` and `bd-build-down` plan a whole milestone and then land it. Use them when the design is settled. Use bd-traverse when the person expects to learn what they want by seeing it run.

A pitch is not a wave. `pipeline.md` uses *wave* for issues that are released together. Inside a pitch, the blocking relations order the issues. This skill was named bd-iterate before, and it called a pitch a wave.

Run [`../bd-shared/session-start.md`](../bd-shared/session-start.md) first; its printed lines open the reply.
Write all prose to the person and all issue prose per [`../bd-shared/ste.md`](../bd-shared/ste.md).

## Why it works this way

Four facts shape every rule below. The first three are measured. Keep them in mind when a case is not covered.

- **An issue written before its base code exists goes stale.** The issue as written is the most common cause of a troubled run. So file issues for one pitch only, against code you have read in this session.
- **A person adds little at the diff and a lot at the running build.** Hand edits to pipeline PRs are rare now. So the person's gate is the checkpoint, not each child PR.
- **Some requirements show only when the thing runs.** Speed, feel, layout, sign-in, empty states, error handling. So reach something that runs end to end early, and ask about these at every checkpoint.
- **The person's time is the scarce resource in this loop.** So settle everything a session can settle before the checkpoint, and bring the person only what needs a person.

## Shared references

Load each when the step reaches it.

| Reference | Used for |
|---|---|
| [`../bd-shared/issue-body.md`](../bd-shared/issue-body.md) | The body template, body rules, and the filing check |
| [`../bd-shared/issue-shape.md`](../bd-shared/issue-shape.md) | The shape rule and the size threshold |
| [`../bd-shared/anchor-verification.md`](../bd-shared/anchor-verification.md) | Every path and symbol in a body is opened before it is written |
| [`../bd-shared/pipeline.md`](../bd-shared/pipeline.md) | Wave release, designation order, parks, the gap-fill limit |
| [`../bd-shared/feature-branch-grouping.md`](../bd-shared/feature-branch-grouping.md) | The tree, the roll-up, the top-of-tree PR |
| `../bd-shared/trackers/{{TRACKER}}.md` | Every tracker write |
| [`../bd-smoke-jumper/SKILL.md`](../bd-smoke-jumper/SKILL.md) | How to test a preview or a local boot |

## The traverse record

The session can end at any time, and a pitch can take longer than a session stays open. So the tracker holds the state, and a new session resumes from it.

Keep one document named `Traverse record` in the tracker container for the goal (the adapter's **Doc home** section says where a document lives). A document named `Iteration record`, written under the earlier name of this skill, is the same record: continue it and keep its name. The record holds, in this order:

1. **Goal.** What done looks like, in the person's words, as things a person can observe.
   Include the non-functional requirements they named.
2. **Verification.** How a checkpoint is tested: the preview URL pattern, or the commands that run the build on this machine, and the sign-in a tester needs.
3. **Milestones.** One line each. Only the current one has issues. Later ones are sketches and are expected to change.
4. **Log.** One entry per checkpoint: the date, what was tested, what the person said, what changed in the goal or the milestones, and each decision with its reason.

The record is the audit trail. Update it at every checkpoint, before planning the next pitch.
An entry in the log is never rewritten; a changed decision gets a new entry.

## The loop

### 1. Orient

On a first run, agree the goal with the person and write the record. Ask only what you cannot read from the repo or the tracker. Confirm how a checkpoint will be verified. If there is no preview and the build cannot run on this machine, stop and say so; the loop has no gate without one.

On a resume, read the record, the tracker state of the current pitch, and the open PRs. Then go to the step the state calls for. Do not ask the person to restate anything the record holds.

In both cases read the code as it is now on the default branch. Plan from the code, not from the last plan.

### 2. Choose the checkpoint, then the pitch

Choose the checkpoint first. State it as what the person will do and what question it answers, for example "sign in, open the order list, and scroll 500 rows: is it fast enough, and is this the right layout?" Then derive the smallest set of issues that makes it testable.

- **The first checkpoint is a thin slice that runs end to end.** Real route, real data path, plain looks. It exposes the non-functional problems while they are cheap to change.
- **Prefer a checkpoint that settles the largest open question.** If the person is unsure about something, build toward the thing that lets them decide.
- **Keep a pitch small enough to test in one sitting.** Three to six issues is the starting guess. A pitch past eight issues usually hides two checkpoints.
- **Leave out what the checkpoint does not need.** It goes on a later milestone line, not in an issue.

Show the person the checkpoint and the pitch in one short message: the checkpoint, the issue titles with one line each, and what is put off. Proceed when they agree. This is the only approval before filing.

### 3. File the pitch

One pitch is one feature tree. File a parent issue for the milestone with an empty task of its own, then the pitch's issues as its children, each per `issue-body.md` and `issue-shape.md`.
Run the filing check on every child. Set blocking relations between children that touch the same file. Then designate the whole tree in one pass, parent first, per `pipeline.md` § Wave release.

The tree gives the pitch one integrated branch and one top-of-tree PR. That PR is the checkpoint: its preview, or a checkout of its branch, is what the person tests.

Add the pitch's issue keys to the record.

### 4. Drive the pitch

Bring each child PR to merge on the feature branch. The person does not review child PRs, except those the **Ask the person** rule below names.

- **Lean toward merging.** Merge a child when its checks pass and its gap analysis shows the acceptance criteria met. A defect that does not block the checkpoint becomes a **residual**: a one-line entry in the record, filed as an issue in a later pitch. A merged child with a known residual teaches more at the checkpoint than a child held for polish.
- **Ask the person before you merge a child PR that changes auth, security, or a SQL migration.** Escalate it as `bd-build-down` § 2d and § 2e describe. The feature branch does not waive this (`bd-build-down` § 2i). When the milestone merges, the change reaches real users and the real database, and the checkpoint tests the running build, not the diff.
- **Send a real gap back once.** If an acceptance criterion is not met, post one `{{AGENT_MENTION}}` comment that names the gap and the evidence. The PR has a limit on these runs (`pipeline.md`), so if the second attempt also misses, fix the issue body or split the issue; do not post a third comment.
- **Bring architecture and code decisions to the person when they come up.** A decision that changes a schema, a public contract, a security boundary, or the structure later pitches will build on is the person's. Ask it at once if it blocks the pitch. Otherwise hold it for the checkpoint. Put it as one question with your recommendation and what each answer costs.
  Record the answer and its reason in the log.
- **Read a stalled issue before acting on it.** An issue that carries the pickup signal and does not move may be parked. See `pipeline.md` and `bd-system-questions`.

`bd-build-down` holds the detailed rules for conflicts, roll-up conflicts, and tracker hygiene. Read its section when one of those cases arises. Where it and this skill differ on when to merge, this skill's lean toward merging wins inside a pitch, except for the **Ask the person** rule above.

When every child is merged or cancelled, the orchestrator opens the top-of-tree PR.

**Carry the pitch to its checkpoint without the person when the session can.** The pipeline takes minutes to hours. If the wait is short, wait. If the harness can bring this session back later (a scheduled task, a background run), schedule the return. If it can do neither, tell the person what is in flight and that "resume the traverse" picks it up.

### 5. Test it yourself first

Before asking the person for time, answer everything a session can answer.

Test the checkpoint build. On a preview, follow `bd-smoke-jumper` against the top-of-tree PR. On this machine, check out the feature branch, run the verification commands from the record, and walk the checkpoint path.

Where the checkpoint's question has a part a measurement answers (a response time, a payload size, an error state, an empty state), measure it and keep the evidence for the checkpoint message.

Fix what is plainly broken before the person sees it: file it as a child of the pitch's parent per `bd-super-build-down` § 4d (fixes in a grouped tree). One difference: here the fix gets the pickup signal at filing, because the person already agreed the checkpoint it serves.

Do not spend the person's time on a page that does not load, or on a question a measurement answers.

### 6. The checkpoint

Give the person one message that holds:

- The link to the preview, or the exact commands to run it.
- What to try: a short path through the checkpoint.
- What you already checked, with the evidence, so they do not check it again.
- The questions only they can answer. Include the checkpoint's own question, and at least one about a non-functional quality that this build is the first chance to judge.
- Known residuals, so they do not report them again.
- Decisions held for them, each with your recommendation.

Then wait. Their feedback is the input to the next pitch. Ask a follow-up only when an answer could mean two different next pitches.

### 7. Re-orient

Sort the feedback and write the log entry first.

| Feedback | What to do |
|---|---|
| It blocks the milestone from merging | File a fix as a child of the pitch's parent, drive it, and repeat the checkpoint for that part |
| It is wrong but can ship | Residual. Merge the top-of-tree PR; the fix is a candidate for the next pitch |
| It changes what the person wants | Change the goal or the milestone lines in the record, with the reason. This is the loop working, not a failure |
| It is fine | Merge the top-of-tree PR |

Lean toward merging the milestone. Work on the default branch is what the next pitch is written against, and an unmerged milestone makes every later issue stale. The person gives the word to merge the top-of-tree PR; do not merge it without that.

Then return to step 2 with the merged code, the residuals, and the changed goal. Residuals compete with new work for a place in the next pitch; they are not owed one.

### 8. Done

The goal is met when the person says so at a checkpoint. Then close the record with a final log entry: what shipped, what residuals remain and where they are filed, and what was dropped from the goal and why. File the remaining residuals as standalone issues without the pickup signal, so the person chooses which ones run.

Stop and ask if three checkpoints in a row end in a goal change with no milestone merged. The goal is not yet clear enough to build toward, and a conversation will cost less than a fourth pitch.

## What this prototype does not settle

These are open questions for the runs that test it. Note what you see in the log.

- Whether three to six issues is the right pitch size.
- Whether one tree per pitch is better than one long-lived tree for the whole goal with a roll-up at each milestone.
- Whether a fix filed under a parent whose top-of-tree PR is open behaves as described in `bd-super-build-down`.
- How the loop should feel when the person is present for the whole pitch, compared with when they come back hours later.
- Which checkpoint questions a session can settle by measurement, and which only look settled.
