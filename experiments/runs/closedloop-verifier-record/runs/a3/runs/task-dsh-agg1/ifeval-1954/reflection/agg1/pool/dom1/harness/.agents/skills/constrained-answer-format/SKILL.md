---
name: constrained-answer-format
description: Use when the task asks for a written response whose structure is constrained - an exact number of paragraphs, a named paragraph that must start with a given word or phrase, a required paragraph separator, word/character counts, or a fixed answer file. Turns every such constraint into a testable line and runs a mechanical check on the file before finishing.
---

# Format-constrained answer delivery

## What the deliverable is
- The content of the file the task names (e.g. `answer.md` in the workspace root) is the response that gets evaluated.
- The chat reply is only the short confirmation the task asks for. Never put the answer in the reply with a stub in the file, and never add the confirmation, a title, a note or any meta-commentary to the file.
- File content is the answer only, in the requested order: nothing before the first paragraph, nothing after the last.

## Extract the constraints before drafting
Copy each constraint out of the task literally and turn it into a testable line:
- paragraph count ("exactly 7 paragraphs") -> number of blocks == 7
- required opening of a named paragraph ("the last paragraph must start with the word X") -> `block[index].split()[0] == X`
- separator ("separated by two new lines") -> blocks joined by `"\n\n"` (one blank line); LF only, no `\r`; no leading blank line; no extra blank lines at end
- any other limit (word/character/sentence count, case, banned words, file path)

Count paragraphs the way a checker does: strip the file text and split on `"\n\n"`; each block is one paragraph. Do not number, title or bold the paragraphs, do not use markdown lists or headings, and never leave a blank line inside a paragraph (it creates an extra, empty block).

## Required opening word: the exact-token rule
A checker splits the paragraph on whitespace and compares the first token to the required word character for character, so attached punctuation is part of the token.
- Write the bare word, then a space: no colon, comma, period, dash, parentheses, quotes or asterisks.
- Keep the capitalization the task uses for the word, even where `Summary: ...` would read more naturally.
- `Summary: Poppy seeds are ...` FAILS; `Summary Poppy seeds are ...` or `Summary The uses of poppy seeds are ...` PASSES. The same applies to an opening phrase: its words must be the first tokens of the paragraph.
- The paragraph must still be a complete sentence after the bare word; restructure the wording instead of adding punctuation.
- Satisfy every constraint on those same words at once: if the task also sets a case rule for the whole answer (e.g. all lowercase) or requires a quoted phrase, apply the task's case/punctuation rule to the required word too, instead of reproducing the prompt's spelling at the cost of the other constraint.

## Fit the content to the fixed budget
- Plan one distinct point per paragraph so the exact count is met with real content, not filler or a sentence split in two.
- If one paragraph is mandated as a summary or overview, that same paragraph carries the required opening word: merge the two requirements there and put no summary text anywhere else.
- A paragraph budget is not a reason to under-answer: each paragraph should be a full, substantive paragraph.

## Final check (mechanical, on the written file)
After writing the file, run the helper with the constraints you extracted:

    python .agents/skills/constrained-answer-format/scripts/check_answer.py answer.md --paragraphs <N> --first-word -1:<RequiredWord>

`--first-word` takes `INDEX:WORD` (1-based index; `-1` is the last paragraph; repeatable). It prints the number of blocks and each block's first token with `repr`, and exits non-zero on any mismatch. A glance at the opening characters is not a check: `Summary:` looks right and fails. In this workspace, a file with `\n\n` separators and 7 blocks passed the paragraph and separator checks while its only failure was writing the required word as `Summary:`. Fix the file and re-run until the script prints PASS, then confirm the checked path is the exact path the task named.
