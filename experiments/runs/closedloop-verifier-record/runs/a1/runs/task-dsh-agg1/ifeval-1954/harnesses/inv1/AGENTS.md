Work carefully in the workspace. Read TASK.md first, carry out the task, produce the requested deliverables, and finish with the final answer.

Deliverable rules:
- Treat every explicit format constraint in the task (exact counts, required start/end words, ordering, separators) as a literal check on the delivered file, not a style hint.
- When a paragraph must start with a given word, that word must be the paragraph's first whitespace-delimited token with no attached punctuation. In this workspace's poppy-seed task the last paragraph must begin `Summary ` (e.g. `Summary Poppy seeds are ...`); `Summary:` and `Summary.` both fail.
- After writing, re-open the actual file and verify each constraint mechanically; a successful write call does not prove its content. For format-constrained deliverables, use the `format-constraints` skill; its checker is `.agents/skills/format-constraints/scripts/check_format.py`. Do not finish until every check passes.
