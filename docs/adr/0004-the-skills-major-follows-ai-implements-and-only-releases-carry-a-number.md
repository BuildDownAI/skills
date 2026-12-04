# 0004. The skills major follows AI-Implement's, and only releases carry a number

**Status:** Accepted
**Date:** 2026-12-01

## Context

AI-Implement, its documentation and the skills cut v1.0.0 together, as one version meant to say the same thing in all three repositories. The skills left that version behind because of how they are delivered. Until 1.5.48, every PR that changed shipped content raised `version` in `plugin/.claude-plugin/plugin.json` and in `plugin/skills/bd-shared/VERSION`: once per cycle to a release target, then a patch per PR (BDS-60). Claude Code takes a plugin's version from `plugin.json` first, then from its catalog entry, and only when neither sets one from a `git-subdir` source's commit, and it keeps an install on its copy while that version is unchanged. So the bump was the only way a merge reached a Dev install, and it tied the skills' numbering to delivery: `testing` climbed from 1.5.0 to 1.5.48 between releases, while AI-Implement numbers only its releases. Skills v1.4.0 shipped beside AI-Implement v1.1.0, and the documentation site came to say that neither product's number says anything about the other's.

AI-Implement v2.0.0 made that pairing matter. Session start finds the orchestrator by `get_project_binding`, which v1.1.0 does not serve, so skills that drop the v1 orchestrator break its operators, while the old rule raised the skills major only for a break in the skills themselves.

## Decision

- **Only the Stable catalog entry carries a version.** `plugin.json` has none, and neither does the `builddown-dev` catalog entry, so Dev installs take their version from the commit and every merge to `testing` reaches them on their next update. Plugin checks fails a PR that adds a version to either.
- **A release's number is chosen when it is cut** and set once, on the `builddown` (Stable) catalog entry's `version`, beside its `ref`, in the release's `main`-only catalog PR, which the back-merge carries to `testing`. Claude Code's docs say not to set a version in both `plugin.json` and the entry.
- **The skills major follows AI-Implement's major.** Skills 2.x are for AI-Implement 2.x. A change that would break the skills' users ships first as a deprecation in a minor, the old path still working with a notice, and is removed at AI-Implement's next major, as Semantic Versioning's FAQ asks ("there should be at least one minor release that contains the deprecation" before a major removes it). When AI-Implement takes a major the skills do not need, the skills take it too: Semantic Versioning requires a major for a break but does not forbid one without. A break that cannot be deprecated comes back as its own decision.
- **Minors and patches are the skills' own.** A minor is new capability or a deprecation; a patch is fixes only. Each release's notes name the lowest AI-Implement version it needs, and a skill that needs a newer orchestrator tool checks for it by name first and names the AI-Implement version that adds it.
- **Session start names the plugin from Claude Code's install path.** A marketplace install lives in `plugins/cache/<marketplace>/<entry>/<version>/`, so the line reads `builddown 2.0.0` on Stable and `builddown-dev` with its commit cut to 7 characters on Dev, as the orchestrator's image tags cut theirs. Anywhere else it reads `builddown` with no version, and `bd-shared/VERSION` is removed.

## Alternatives considered

- **Keep a version bump in every PR** — the churn the skills already had: a Dev number that meant nothing between releases, and a merge that reached no Dev install without one.
- **Let either product's break raise the skills major** — the two numbers drift apart, and the pairing needs a separate compatibility statement to say which skills fit which orchestrator.
- **Move skills minors in lockstep with AI-Implement's** — every orchestrator minor would force a skills release, the same churn as the per-PR bump, now tied to AI-Implement's calendar.
- **One catalog entry per major, Stable staying on 1.x beside a new `builddown-v2`** — Stable would stop meaning the latest release, against the two-channel decision that made it the release, frozen until the next.
- **Keep `VERSION`, holding the skills major, so chat prints `builddown 2.x`** — a hand-kept file whose number session start already checks another way, by the tools the orchestrator serves.
- **Keep `VERSION`, holding the latest release number** — stale on Dev in chat, and a second copy of the Stable entry's version that changes at a different time: on `testing` before the cut, the entry on `main` after the tag.
- **Stamp the number with a build step**, as the orchestrator's image build stamps its commit — the one route to an exact number in chat, through a branch CI publishes and the catalog points at; deferred until claude.ai is an install path the skills rely on.

## Consequences

- A merge to `testing` reaches Dev installs with no edit beyond the change itself, a commit outside `plugin/` included, so some Dev updates change nothing in the skills.
- Stable moves only at a release, and the number it shows is the release's.
- Because skills 2.x need AI-Implement 2.x, they carry no branch for an older orchestrator. Session start checks once: a tool list with `get_tenant_health` but no `get_project_binding` is an orchestrator older than v2.0.0, so session start names the release the skills need, and a skill that needs the orchestrator stops there.
- The orchestrator does not report its own release yet (its `get_project_binding` answer has no version, and `/mcp` answers a fixed `serverInfo` version), so the skills check the pairing by the tools it serves rather than by a number.
- The documentation site's note that the two products' numbers say nothing about each other becomes untrue, and is corrected there separately.
- A contributor or agent following an older branch's bump rule fails Plugin checks instead of freezing Dev without a sign.
- Outside a Claude Code marketplace install (chat, the claude.ai copy synced into Claude Code, a checkout, `install.sh`), a session shows no version. Two follow-ups would close that gap: a build step that stamps the number, and telling which orchestrator line a session pairs with from the tools it serves.
- claude.ai keeps its own record of an installed plugin, and by our test and public reports does not refresh a `git-subdir` install in place, before or after this change; its plugin page no longer has a number of ours to show.
- Only the latest release and Dev are maintained for now, so no catalog entry serves skills 1.x: an operator still on AI-Implement v1.1.0 upgrades it before updating the skills.
- The first release under this model is v2.0.0, for AI-Implement 2.x.
- Amended 2026-12-03 (BDS-121): after v2.0.0's catalog PR changed the `builddown` entry on `main`, **Check for updates** on claude.ai moved an installed `builddown` from 1.4.0 to 2.0.0 (**Sync automatically** had moved nothing within 5 minutes). Every Stable release changes that entry, so a release reaches a claude.ai install this way. Dev's entry never changes: on 2026-12-01, before Dev lost its version, **Check for updates** left an installed `builddown-dev` on its old copy, and whether it now follows `testing` is unchecked.
