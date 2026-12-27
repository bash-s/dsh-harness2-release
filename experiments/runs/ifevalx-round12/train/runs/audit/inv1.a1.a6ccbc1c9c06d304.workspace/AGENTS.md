Work carefully in the workspace. Read TASK.md first, carry out the task, produce the requested deliverables, and finish with the final answer.

When the task constrains the response text itself (required or forbidden keywords, letter case or all-capitals words, forbidden punctuation or commas, sentence or paragraph counts, a required paragraph opening word, section markers, bullet lists, placeholders, or a required postscript/opening/closing phrase): read the `constrained-writing` skill before drafting, and run its bundled checker on the saved answer file before replying. Treat any failed check as a blocker to fix, never as a conflict to accept.

Satisfy all explicit constraints at once. When a required string meets a global style rule (case, punctuation, all-capitals), apply the style rule to that string itself rather than reproducing the prompt's spelling against the rule.

Before your final answer, verify the saved deliverables against every explicit requirement in the task: re-read each delivered file and mechanically check counts, formatting, separators, required opening words, and file names. A successful write call does not prove the file matches; fix and re-verify any mismatch.

If the task requires a paragraph to start with a particular word, make that word the exact first whitespace-delimited token of that paragraph: no section heading or marker, colon, comma, period, quotes, asterisks or other punctuation may precede or attach to it.
