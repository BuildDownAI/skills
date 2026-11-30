# Orchestrator Auth Health Check

Shared auth-health procedure for orchestrator-calling skills. Apply this procedure immediately after calling `mcp__<prefix>__get_session_identity` — whether that call is for role-checking (admin-only skills) or for health-only (read-only skills).

**Coverage:** This procedure covers two error categories: auth failures (Expiry check and 401 recovery) and the deploy hold (a `deploy-in-progress` error during orchestrator self-deployment).

**Warned-once invariant:** The expiry warning fires at most once per session. If a skill calls `get_session_identity` more than once, apply this procedure only at the first call.

## Precondition

The orchestrator connector prefix (`<prefix>`) must already be resolved from `./session-start.md` step 1 before this procedure runs. The tool name is `mcp__<prefix>__get_session_identity`.

## Expiry check

After receiving the `get_session_identity` response:

1. **If `refresh` is `null` or absent:** print exactly —
   > refresh expiry unknown

   Continue. Do not stop.

2. **If `refresh` is present and `refresh.expiresAt` is within 48 hours of now:** print exactly —
   > Your MCP sign-in expires \<when\>; re-authenticate via `/mcp` in an interactive session before a long run.

   where `<when>` is a human-readable relative expression (e.g. "in 6 hours" or "tomorrow at 14:32 UTC"). Continue. Do not stop.

3. **If `refresh.expiresAt` is more than 48 hours away:** no output. Continue normally.

## 401 recovery

If **any** orchestrator tool call in the skill returns a 401 or an `isError` result containing "requires re-authorization", "token expired", or similar auth-failure language:

1. Use `token.clientPath` from the `get_session_identity` result already in session context.

2. Print exactly one line:
   - If `token.clientPath` is `loopback` (desktop or CLI session):
     > Orchestrator MCP token expired — re-authenticate via `/mcp` in an interactive session and retry.
   - If `token.clientPath` is `https` (claude.ai connector session):
     > Orchestrator MCP token expired — reconnect the connector in [claude.ai](https://claude.ai) settings and retry.
   - If `token.clientPath` is `unknown`, empty or absent (e.g. a token that predates client attribution, or `get_session_identity` itself returned 401):
     > Orchestrator MCP token expired — re-authenticate via `/mcp` in an interactive session (desktop/CLI) or reconnect the connector in [claude.ai](https://claude.ai) settings and retry.

3. Stop the current step immediately. Do not retry the failed call. Do not continue to subsequent steps.

## Deploy hold

If **any** orchestrator tool call returns an error whose text contains `deploy-in-progress`:

1. If `deployStartedAt` is present in the error body, convert it from a millisecond epoch to a human-readable time. Use it as `<time>`.

2. Print exactly one line:
   - If `deployStartedAt` is present:
     > Orchestrator is deploying (since \<time\>); tools and dispatch resume when the deploy finishes. Retry in a few minutes.
   - If `deployStartedAt` is absent:
     > Orchestrator is deploying; tools and dispatch resume when the deploy finishes. Retry in a few minutes.

3. Stop the current step. Do not report an outage. Do not retry in a loop.

**Pre-AII-1059 note.** An orchestrator older than AII-1059 answers `restate-unavailable` during a deploy hold instead of `deploy-in-progress`. When you receive `restate-unavailable`, you may check `GET <orchestratorUrl>/`. If the response shows `deploy.held: true`, or shows `restate` ready (meaning Restate is not the cause), treat it as a deploy hold and print the deploy hold line above.

## Failure tolerance

- **`get_session_identity` itself returns 401:** apply the 401 recovery rule above (unknown path branch) and stop.
- **`get_session_identity` tool absent from session:** skip this procedure silently — do not print anything. (An admin-only skill never reaches this step without the tool: session-start stops on an orchestrator without `get_project_binding`, and every orchestrator that serves that tool also serves `get_session_identity`. Read-only skills treat an absent tool as a silent skip.)
- **Other error on `get_session_identity`:** print "auth health check failed: `<error>`; continuing" and proceed. The expiry warning is advisory; only a 401 stops the step.
