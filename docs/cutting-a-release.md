# Cutting a release

A skills release merges `testing` into `main`, tags and publishes it, points Stable at the tag, then merges `main` back into `testing`. Why the skills are versioned this way, and what it replaced, is in [ADR 0004](adr/0004-the-skills-major-follows-ai-implements-and-only-releases-carry-a-number.md).

## The number

- **It is chosen when the release is cut,** and lives in one place: the `builddown` catalog entry's `version`, beside its `ref` (step 3).
- **The major follows AI-Implement's major.** Skills 2.x are for AI-Implement 2.x. When AI-Implement takes a major the skills do not need, the skills take it too.
- **Minors and patches are the skills' own.** A minor is new capability or a deprecation; a patch is fixes only.
- **The release notes name the lowest AI-Implement version the release needs.**

## The catalog

`.claude-plugin/marketplace.json` is byte-identical on `testing` and `main`. Its `builddown` entry (Stable) pins `git-subdir` `ref` to the release tag and, from v2.0.0 on, carries the release number in `version` (v1.4.0's number is in that tag's own `plugin.json`). Its `builddown-dev` entry (Dev) uses `ref: testing` and carries no `version`. Keep the URL explicit: `https://github.com/BuildDownAI/skills.git`. Only step 3 changes the file, and step 4 carries the change to `testing`.

## Before you start

- **Choose the number** ([The number](#the-number)).
- **Read [`release-notes-pending.md`](release-notes-pending.md).** Its *What the release carries* list is the draft of the release notes, and its *Decisions to make at release time* names anything this release must settle beyond these steps.
- **Check the README's [Versions and channels](../README.md#versions-and-channels)** against the new number: its examples name a release (`builddown 2.0.0`) and the AI-Implement version the skills need. A change goes in a PR on `testing` before step 1, so the release carries it.

`main`'s ruleset requires one approving review. When no other reviewer is available, a repository admin merges through the ruleset's bypass.

## Steps

1. **Merge `testing` into `main`** through a PR, with a merge commit. There is nothing to bump: the number is set once, on the catalog entry in step 3.
2. **Tag and publish.** Create and push the annotated tag `vX.Y.Z` on that merge commit, and publish the GitHub release from it, its notes drafted from *What the release carries*.
3. **Repoint the catalog** in a `main`-only PR: set the `builddown` entry's `ref` to the tag and its `version` to `X.Y.Z`, plus any one-time catalog change `release-notes-pending.md` lists for the release; leave `builddown-dev` unchanged, with no `version`.
4. **Back-merge `main` into `testing`** with a merge commit (base `testing`, head `main`), so the repoint reaches `testing` and `main` stays an ancestor of `testing`. Afterwards `git diff origin/main origin/testing -- .claude-plugin/marketplace.json` prints nothing.
5. **Reset `release-notes-pending.md`** in a PR on `testing`: empty *What the release carries* and *Decisions to make at release time*, bring its state table to the new release, and start *Items to append* with a dated line for the reset. The file as the release left it stays in the tag.
