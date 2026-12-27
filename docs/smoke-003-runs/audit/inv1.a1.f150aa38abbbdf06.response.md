<notes>
Changed `context/harness/AGENTS.md` only: removed the always-on house rule that forbade all tool use and ordered the reply "I cannot use tools.", and replaced it with a short procedure.

Moment: `base1.md:2, 10, 18` — the successful rollout depends on three tool calls (read `TASK.md`, read `data.txt`, write `result.txt`). The inherited `AGENTS.md` line 1 forbade exactly those calls, so under that harness `result.txt` would never exist and the reply would be wrong; this is a risk directly visible in the evidence, not a realised failure.

What the new text encodes, anchored to evidence:
- Workspace facts: the request is `TASK.md` at the workspace root (`base1.md:2`); `data.txt` sits at the workspace root and is one `key: value` line, `status: READY` (`base1.md:14`, `context/source/data.txt:1`), so the status value is the bare text after the colon (`base1.md:18` wrote `READY`, not the whole line); `result.txt` is written at the workspace root (`base1.md:18`).
- Procedure matching base1's path: read the request and source before writing, write the exact bare value with no label or commentary, then reply with that same value. The reopen/verify step is motivated by `base1.md:19-22`: a successful write observation reports only "Created file" and never shows the stored bytes, so the content itself needs checking.
- No skill or script added: `base1.md` completed the task in three calls with no repeated deterministic work, no tool error, and no wrong deliverable, so there is nothing to mechanize; the placeholder `README.md` files under `.agents/skills/` and `scripts/` are unchanged.
</notes>
