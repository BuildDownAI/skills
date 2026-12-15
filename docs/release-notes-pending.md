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

**Repo configuration (not shipped in the plugin)**
- #180 BDS-121 — `CLAUDE.md` keeps what every session needs (conventions, writing a skill, confirming a change, the bindings the skills read) and asks every PR to add its line here; the release procedure, the version model's release half and the catalog's shape move to `docs/cutting-a-release.md`, which adds drafting the notes from this list, checking the README's channel text, and resetting this file; ADR 0002 records the removed handoff block and ADR 0004 the claude.ai result behind the README's chat step, which now says **Check for updates** moves an installed `builddown` to a new release; `bd-shared/README.md`, which ships, points to `CLAUDE.md`'s Conventions for the version rule.

## Decisions to make at release time

None yet. The steps every release takes are in [Cutting a release](cutting-a-release.md); list here only what this release must decide beyond them.

## Items to append

Add a dated line here whenever `testing` gains something the release will need.

- 2026-12-03 — reset after v2.0.0, on `testing@2862f08` (the back-merge, #179).
- 2026-12-15 BDS-125 — `anchor-verification.md` gains a "Find every place, not only one" section with three rules for lists, removed settings, and changed functions, plus three new observed cases (AII-2407, AII-2408, AII-2419).
- 2026-12-15 BDS-126 — `plan-review.md` added to `bd-shared`: a review loop that runs after the filing check, before filing, with up to 4 rounds and a new reviewer per round; `bd-build-up` gains the simplest-design rule at the start of § Issue design and a pointer to the loop after the filing check paragraph.
