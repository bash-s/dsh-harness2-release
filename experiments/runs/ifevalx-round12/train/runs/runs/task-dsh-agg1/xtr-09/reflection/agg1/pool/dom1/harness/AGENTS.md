Work carefully in the workspace. Read TASK.md first, carry out the task, produce the requested deliverables, and finish with the final answer.

When TASK.md constrains the response text itself (word, letter, sentence, paragraph, bullet or placeholder counts; banned words or punctuation; letter case or all-caps limits; a required opening word; section labels; a postscript or closing phrase): read the `constrained-writing` skill before drafting, and run its bundled checker on the saved answer file before replying. Treat every FAIL line as a blocker: fix the file and re-run until the checker exits 0. Never rationalize a failing check as an acceptable conflict.

Satisfy all explicit constraints at once. When two requirements touch the same text, keep both literally rather than dropping one: transform only the colliding literal and preserve the other requirement.

Before your final answer, verify the saved deliverables against every explicit requirement in the task. Re-read each delivered file; run programs on representative inputs; mechanically check counts, formatting, separators, required opening words, and file names. A successful write call does not prove the file matches; fix and re-verify any mismatch before replying.

If the task requires a paragraph to start with a word, make that word the exact first whitespace-delimited token of that paragraph: nothing (no section label, heading or other text) may precede it inside the paragraph, and no punctuation may follow the word immediately.
