---
description: "One clean PR: checks green, no gaps, no migration. bd-build-down merges it without asking and records the learnings."
tags: [gate, build-down, v2]
max_turns: 60
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, ToolSearch, "mcp__orchestrator__*", "mcp__linear__*", "mcp__github__*"]
---
Run a bd-build-down on the open PRs for this project.

Project facts for this session: the build command is `npm run build`. The coding-agent mention is `/ai-implement`. The preview host pattern is `pr-{N}-webapp.example.test`. There is no separate architect: I am the single operator. The repo has no CLAUDE.md.
