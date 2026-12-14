#!/usr/bin/env python3
"""Static checks for the skills that Plugin checks and `claude plugin validate` do not make.

1. Each relative path from a skill to another skill folder, or to a file in its own folder, exists.
2. Each section that another skill cites by name is still there.
3. Each SKILL.md declares metadata.client and metadata.requires, and its name is its folder's name.

Usage:  scripts/check-skills.py plugin/skills
Exit codes: 0 clean, 1 problems found, 2 bad invocation.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

# A path to another skill's folder: ../bd-x/file or ../../bd-x/file.
CROSS_SKILL = re.compile(r"(?<![\w./-])((?:\.\./){1,2}bd-[a-z0-9-]+/[\w./{}-]*)")
# A link to a file beside the current one, as bd-shared writes them: [text](./file.md)
SIBLING_LINK = re.compile(r"\]\((\./[\w./-]+)\)")

# Sections that other skills cite by number or by name. A rename here breaks a reader somewhere else.
CITED = {
    "bd-build-down/SKILL.md": [
        "## Environment and Pipeline Context", "### 2a. ", "### 2b. ", "### 2c. ", "### 2d. ", "### 2e. ",
        "### 2f. ", "### 2g. ", "### 2h. ", "### 2i. ", "## Phase 3: Agent Comment Templates and Posting",
        "### Trigger readiness gate", "### Round cap", "### The local fix loop", "## Phase 6",
    ],
    "bd-build-up/SKILL.md": [
        "### Mode 4: High-Plan Extraction", "### Present and iterate", "## Phase 3: File the issues", "## Status Check Mode",
    ],
    "bd-summit-push/SKILL.md": ["## Mode 1: Pre-Push", "## Mode 2: Mid-Push"],
    "bd-super-build-down/SKILL.md": ["## Phase 3: Smoke-Jumper Dispatch", "### 4d. ", "### 4f. "],
    "bd-smoke-jumper/SKILL.md": ["### 4f. Backend/Service Profile"],
    "bd-shared/pipeline.md": ["## Wave release", "### Designation order", "## Pilot-first sequencing"],
    "bd-shared/issue-body.md": ["## The filing check", "## Body rules"],
    "bd-shared/learnings-comments.md": ["## No session-summary issues", "## Templates"],
    "bd-shared/session-start.md": ["## Step 0", "## Step 6", "## Problems with the skills or the session"],
}
# The pattern-break list in bd-build-down keeps seven items: bd-super-build-down cites "items 1-7".
PATTERN_BREAK_ITEMS = 7


def frontmatter(text: str) -> str:
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    return m.group(1) if m else ""


def main() -> int:
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_dir():
        print("usage: check-skills.py plugin/skills", file=sys.stderr)
        return 2
    root = Path(sys.argv[1])
    problems: list[str] = []

    for md in sorted(root.rglob("*.md")):
        text = md.read_text(encoding="utf-8")
        rel = md.relative_to(root)
        refs = set(CROSS_SKILL.findall(text)) | set(SIBLING_LINK.findall(text))
        for ref in sorted(refs):
            ref = ref.rstrip(".,;:)")
            if "{{" in ref or ref.endswith("/NAME"):
                continue  # a placeholder path, resolved at run time
            if not (md.parent / ref).exists():
                problems.append(f"{rel}: path does not exist: {ref}")

    for rel, headings in CITED.items():
        f = root / rel
        if not f.exists():
            problems.append(f"{rel}: cited by other skills, and the file is gone")
            continue
        text = f.read_text(encoding="utf-8")
        for h in headings:
            if h not in text:
                problems.append(f"{rel}: section cited by other skills is gone: {h!r}")

    bd = root / "bd-build-down" / "SKILL.md"
    if bd.exists():
        section = bd.read_text(encoding="utf-8").split("### 2d. ", 1)[-1].split("### 2e. ", 1)[0]
        items = re.findall(r"^(\d+)\. \*\*", section, re.M)
        if len(items) != PATTERN_BREAK_ITEMS:
            problems.append(f"bd-build-down/SKILL.md: the pattern-break list has {len(items)} items, expected {PATTERN_BREAK_ITEMS}")

    for skill in sorted(p for p in root.iterdir() if p.is_dir()):
        sk = skill / "SKILL.md"
        if not sk.exists():
            problems.append(f"{skill.name}: no SKILL.md")
            continue
        fm = frontmatter(sk.read_text(encoding="utf-8"))
        name = re.search(r"^name:\s*(\S+)\s*$", fm, re.M)
        if not name or name.group(1) != skill.name:
            problems.append(f"{skill.name}/SKILL.md: name does not match the folder")
        for key in ("client", "requires"):
            if not re.search(rf"^\s+{key}:", fm, re.M):
                problems.append(f"{skill.name}/SKILL.md: metadata.{key} is not declared")

    for p in problems:
        print(f"PROBLEM  {p}")
    print(f"{len(problems)} problem(s) in {root}" if problems else f"skills check: clean ({root})")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
