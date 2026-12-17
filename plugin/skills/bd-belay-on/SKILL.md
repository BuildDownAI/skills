---
name: bd-belay-on
description: "Reach a capability this session does not have, and resume with the answer. Trigger this skill when the user says 'bd-belay-on', 'belay on', 'hold while I check', 'sending to {tool}', 'need code eyes on this', 'back from recon', 'here are the results', or when a session hits a question or an action it cannot complete with its own tools. bd-belay-on takes the first of three moves that works: answer it in this session, delegate it to a sub-agent inside this session, or write a hand-off for another session or a person to run, pause the work that depends on it, and fold the results in when they come back. Use it any time a build skill needs something outside this session's reach, such as a local checkout, a command on the user's machine, a credential, or an admin console."
metadata:
  suite: builddown
  client: any
  requires: []
---

# Belay-On Skill

A climbing term: "belay on" means the rope is held and the climber can move. In this workflow it means: **this session needs something it cannot reach, so it secures its place, gets the answer from where it can be reached, and resumes.**

The build skills (bd-build-up, bd-mega-build-up, bd-summit-push, bd-build-down) point here when a step needs a capability the session does not have. A person can call it directly.

## Why it works this way

- **A hand-off through a person is the slowest move a session has.** The person carries a file out and an answer back, and the work waits. So use it only for a real boundary, never for something this session can read or run.
- **A second agent knows only what the brief says.** So the brief carries the goal, what is already known, and what done looks like. It does not script the search.
- **A paused session can end.** So the hand-off file holds the resume point. The conversation does not.

## Three moves: take the first that reaches

1. **Answer it here.** Most questions that once needed a hand-off are in reach of one session now: the repository through a checkout or the GitHub connector, a shell where the session has one, the running preview through the session's browser tools, the tracker, and the knowledge graph. If the tools in this session can answer, answer.
2. **Delegate inside the session.** When the harness has sub-agents, give one a question that would flood this session's context (a census across many files, a sweep of several repositories) or that splits into independent parts. Brief it as the hand-off below describes. For anything small, read it yourself: a delegated lookup costs more than the lookup.
3. **Hand off across sessions.** When the capability is not in this session at all: a local checkout with work that is not pushed, a command that has to run on the user's machine or in CI, a credential or an admin role this session does not hold, a production console, a migration a person applies. Write the hand-off, pause what depends on it, and resume when the result comes back.

Moves 1 and 2 need no marker and no pause; the host skill carries on. Only move 3 is a belay.

**An unattended run uses moves 1 and 2 only.** bd-super-build-down, or any scheduled run, has no person to carry a hand-off. What would need move 3 goes into the host skill's escalation batch.

## The hand-off (move 3)

**Search the knowledge graph first, if one is bound** (`../bd-shared/kg-recon.md`: advisory, hybrid search only, silent skip with no KG). A hit that answers the question ends the belay. Other relevant hits go under **Known**, so the receiver inherits the graph's memory.

Write one file that the receiver can act on with no other context. The receiver is a capable agent or a person. Give it the goal and the limits, and let it choose the route.

```markdown
# Belay: {topic}

## Goal
{The decision this unblocks, in one or two sentences.}

## Known
{Findings so far, each with its source: file paths, issue keys, PR numbers, KG hits (title, issue key, one-line takeaway). What was ruled out, and how.}

## Find out, or do
{The questions, or the action. As many as the decision needs. Name the files and commands you already know matter.}

## Limits
{What the receiver may change: read-only, or the one branch it may push to. Never the pipeline's own PR branch. Anything it must not touch.}

## Bring back
{The evidence that settles it: command output, the lines of a file, a commit SHA, a yes or no with its reason.}

## Resume
{The skill and step that continue, and what changes on each answer.}
```

Save it as `belay-{topic}.md` where the person can open it: the session's output folder when it has one, otherwise one fenced block in the reply.

Then say what is pending in one line that starts `Belay on:`, with what the session waits for and the step that resumes.

**Stop only the work that depends on the answer.** Do not guess the answer, and do not act on a guess. Work that does not depend on it continues: a build-down with one PR on belay still drives the others.

## When the results come back

Start with one line that starts `Belay off:` and names what came back. Then:

1. **Match the results to what was asked.** Say what is still missing before you rely on the rest.
2. **Update what the answer changes.** A held issue, a merge decision, a draft body, a conflict resolution.
3. **Name a contradiction with a prior.** Where the result contradicts a learning or a decision from the KG or from an earlier learnings comment, say so. A disproven prior is a learning; do not overwrite it silently.
4. **Close the loop on a conclusive result.** If the result concludes a driven work item (a fix validated, a decision made, an approach stopped), update that issue's `# ai-implement-build-up-learnings` or `# ai-implement-build-down-learnings` comment in place, per `../bd-shared/learnings-comments.md`. Skip this when the result was only information.
5. **Resume the host skill** at the step the hand-off recorded.

A new session resumes from the hand-off file alone: its **Resume** section says where.

## When no result comes back

Do not assume one. The question is still open.

- If the host skill can go on with the question open and marked (bd-summit-push holds the issue and continues), go on.
- If it cannot, say what is pending and stop. The person resumes when they return.

## Where the build skills use it

| Host skill | The usual question | The usual move |
|---|---|---|
| bd-build-up, bd-mega-build-up | An anchor in a plan or a body that nobody has opened | 1: open it. 2: a sub-agent for a wide census. 3 only when this session cannot reach the repository; until then the issue is held (`../bd-shared/issue-body.md` § The filing check) |
| bd-summit-push | An overlap or an assumption about the code that is only an estimate | 1 or 2. An anchor nobody opened holds its issue |
| bd-build-down | A conflict the agent failed to resolve twice | The user decides first (bd-build-down § 2d). Then 3: a local merge on a machine with a checkout, to read the real conflict or to resolve it on a new branch |
| bd-build-down | A check that has to run on another machine | 3 |
| bd-build-down | A migration to apply | 3, to the architect. The hand-off carries the raw SQL and its class (bd-build-down § 2e) |
| A terminal session | The product intent behind a PR | 1: read the issue, its learnings comments, and the KG. Ask the person only for a decision that is theirs |
| bd-super-build-down | Any of the above | 1 or 2. Otherwise the escalation batch |

bd-belay-on is general. Other work can use the same three moves with its own host steps.
