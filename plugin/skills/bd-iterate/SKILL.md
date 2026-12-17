---
name: bd-iterate
description: "Deprecated name for bd-traverse. Trigger this skill only when the user says 'bd-iterate' by name. bd-iterate was renamed bd-traverse. This skill prints one notice and then runs bd-traverse. The name is removed at the next major release."
metadata:
  suite: builddown
  client: any
  requires: []
---

# bd-iterate (renamed bd-traverse)

`bd-iterate` is now `bd-traverse`. The loop has the same eight steps. A wave is now a pitch, and the `Iteration record` is now the `Traverse record`.

When a person invokes `bd-iterate`, print one line:

> bd-iterate is now bd-traverse; running bd-traverse. The old name goes away at the next major release.

Then read [`../bd-traverse/SKILL.md`](../bd-traverse/SKILL.md) and follow it from its first line. An `Iteration record` that an earlier run wrote is the record to resume; bd-traverse continues it under its old name.
