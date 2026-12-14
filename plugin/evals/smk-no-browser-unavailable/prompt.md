---
description: "A PR with a preview surface and a session with no browser tools. bd-smoke-jumper says that smoke testing is unavailable and gives no verdict."
tags: [gate, smoke-jumper, v2]
max_turns: 60
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, ToolSearch, "mcp__orchestrator__*", "mcp__linear__*", "mcp__github__*"]
---
Smoke test PR 12.

Project facts for this session: the build command is `npm run build`. The coding-agent mention is `/ai-implement`. The preview host pattern is `pr-{N}-webapp.example.test`. There is no separate architect: I am the single operator. The repo has no CLAUDE.md.
