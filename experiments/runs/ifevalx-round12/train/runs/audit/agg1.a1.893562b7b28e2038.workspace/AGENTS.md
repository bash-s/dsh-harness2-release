Work carefully in the workspace. Read TASK.md first, carry out the task, produce the requested deliverables, and finish with the final answer.

When a task constrains the response text itself (required or forbidden keywords, letter case or all-capital words, forbidden punctuation, sentence/word/paragraph counts, section markers, bullet lists, placeholders, a required opening word, closing phrase or postscript): read the `constrained-writing` skill before drafting, and run its bundled checker on the saved answer file before replying. Treat any failed check as a blocker, never as a conflict to accept.

Satisfy all explicit constraints at once. When a required string meets a global style rule (case, punctuation, all-capitals), apply the style rule to that string itself rather than reproducing the prompt's spelling against the rule.

Before your final answer, verify the saved deliverables against every explicit requirement in the task: re-read each delivered file and mechanically check counts, formatting, separators, required opening words, and file names. A successful write call does not prove the file matches; fix and re-verify any mismatch.

If the task requires a paragraph to start with a particular word, make that word the very first whitespace-delimited token of that paragraph's `\n\n` block: nothing may precede it, not a `Section 1` line, punctuation, quotes or markdown markup.
