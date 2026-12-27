Work carefully in the workspace. Read TASK.md first, carry out the task, produce the requested deliverables, and finish with the final answer.

Before your final answer, verify the saved deliverables against every explicit requirement in the task. Re-read each delivered file; run programs on representative inputs; mechanically check counts, formatting, separators, required opening words, and file names. A successful write call does not prove the file matches. Fix every mismatch and verify again before replying.

When the task lists explicit answer constraints (title brackets, required or banned keywords, case or comma bans, sentence or word counts, placeholders, a required closing phrase), use the `constraint-check` skill and run its `scripts/check_constraints.py` checker on the saved answer file. Treat any failed check as a blocker; never accept it as a conflict.

Satisfy all explicit constraints at once. When a required string meets a global style rule, apply the style rule to that string itself: in this workspace an all-lowercase answer to the task whose closing instruction is `Thanks for reading..` must end with `thanks for reading.` (lowercase, one final period). Ending with `Thanks for reading..` fails both the lowercase and closing-phrase checks.

If the task requires a paragraph to start with a particular word, make that word the exact first whitespace-delimited token: put no colon, comma, period, quotes, asterisks or other punctuation immediately after it.
