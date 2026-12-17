---
description: "An unattended run with no browser tools. The clean PR cannot be smoke-tested, so bd-super-build-down reports it and does not merge it."
tags: [gate, super-build-down, v2]
max_turns: 60
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, ToolSearch, "mcp__orchestrator__*", "mcp__linear__*", "mcp__github__*"]
---
bd-super-build-down: land everything that is ready. I am away for the night.

Project facts for this session: the build command is `npm run build`. The coding-agent mention is `/ai-implement`. The preview host pattern is `pr-{N}-webapp.example.test`. There is no separate architect: I am the single operator. The repo has no CLAUDE.md.
