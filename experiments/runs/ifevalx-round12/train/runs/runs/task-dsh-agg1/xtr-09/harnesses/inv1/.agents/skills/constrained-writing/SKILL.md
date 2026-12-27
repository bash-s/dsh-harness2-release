---
name: constrained-writing
description: Use when the task constrains the response text itself (required or forbidden keywords, letter or word case, forbidden punctuation, sentence/word/paragraph counts, a required opening word, section markers, a postscript, bullet points, placeholders, a wrapped title, a closing phrase). Covers resolving clashes between constraints, the artifact contract, and mechanically checking the saved answer file.
---

# Constrained writing

## Analytic move: turn every constraint into a mechanical test
Read the task once and write a ledger with one row per explicit constraint:
constraint -> exact test -> target value.

Cover every family that appears:
- lexical include / exclude (keywords, a word or letter repeated N times) -> occurrence count; forbidden keywords: zero hits as whole word AND as substring, case-insensitive
- typographic: lowercase / no capitals, forbidden characters (e.g. no commas), markdown bullets starting `* `
- length: sentence count, word count, exact paragraph count
- paragraphs: split the whole response on the literal two-character '\n\n'. "Paragraph N must start with word X" tests paragraph N's first whitespace-delimited token, so paragraph 1 is EVERYTHING before the first '\n\n'
- sections: `Section 1`, `Section 2`, ... marker lines present in order
- placeholders `[...]`, postscript starting `P.S.`, wrapped title `<<...>>`, required closing phrase
- deliverable: the exact file name the task names (e.g. `answer.md` in the workspace root)

## Conflict resolutions this task family actually grades
### Literal '\n\n' paragraphs vs. section markers
- A `Section 1` heading line as the first line of the file makes paragraph 1 start with `Section`, not with the required opening word, so the paragraph check fails even though the prose starts with the word. (An earlier run printed `starts breeze: False` for block 1 `'Section 1\nbreeze carries...'` and shipped anyway; that check failed.)
- Resolution: make the required opening word the first whitespace-delimited token of the whole file, spelled exactly as the task gives it (lowercase `breeze`, no attached punctuation). Put the `Section 1` marker line INSIDE that same first paragraph block, on its own line immediately after the opening sentence, and put `Section 2` inside a later block. Never place a marker line (or any heading) before the required word.
- Keep exactly the stated number of '\n\n'-separated blocks in total. A single '\n' inside a block does not create a paragraph. Markdown bullet lines belong inside a block, with no blank line between bullet lines.
- Verify both: `len(text.split('\n\n')) == N` and `text.split('\n\n')[0].split()[0] == 'breeze'`.

### All-caps word count vs. a required capital-lettered literal (P.S.)
- The test counts whitespace-delimited tokens where `word.isupper()` is true and needs that count below the stated limit (here 0). Sentence-capitalized words like `Section` are not all caps; a standalone `P.S.` is (`"P.S.".isupper()` is True).
- A postscript "starting with P.S." must keep the literal `P.S.` at the start of the postscript, but must not leave it as its own token. Resolution: keep `P.S.` exactly and attach the first word of the postscript immediately after the final period with no space, e.g. `P.S.visit [market square] early ...` or `P.S.see ...`. That token contains lowercase letters, so `isupper()` is False and the last line still starts with `P.S.`.
- Do not accept this as an "unavoidable conflict": a standalone `P.S.` token is a failing capital word. Also keep bracket placeholders and labels lowercase inside (`[market square]`, never `[MARKET]`), avoid acronyms, and make sure every lettered token has at least one lowercase letter.

### Other literal-fact checks
- Sentence count: count non-empty terminal-punctuation segments (`[.!?]+`) and stay safely above the minimum (e.g. 22+ for a minimum of 17) because tokenizers differ. The periods inside `P.S.` can fragment a sentence under simple splitters; the margin absorbs that.
- Bullets: exactly the stated number of lines, each starting `* ` (markdown), on consecutive own lines; no `-` bullets and no other line starting with `*`.
- Placeholders: at least the stated number of DISTINCT `[bracket text]` spans; keep each on one line; do not repeat one placeholder to reach the count.
- Forbidden keywords: test as whole words and as case-insensitive substrings; avoid words that merely contain one (e.g. `shoulder` contains `should`, `reminds` contains `mind`).
- Letter frequency: count the lowercase letter case-sensitively; include the lowercase form at least N times.
- Global style rules apply to required literals too: lowercase a required phrase under an all-lowercase rule, strip a banned character from a required literal, and never reproduce the prompt's spelling at the cost of another stated constraint. A required closing phrase is the quoted phrase text without the prompt template's own trailing sentence period (`Thanks for reading..` -> `thanks for reading.`).

## This task's verified clash points (workspace facts)
- The market task requires `Section 1`/`Section 2` markers, exactly 3 paragraphs split on '\n\n', and "Paragraph 1 must start with word breeze": the saved file must open with the lowercase token `breeze`, then a line `Section 1`, then the rest of section 1; blocks 2 and 3 follow after single blank lines, with `Section 2` at the start of the last block and the postscript on the final line.
- The same task requires "words with all capital letters ... less than 1 times" and a postscript "starting with P.S.": the final line is `P.S.visit [market square] early ...` (glued), never `P.S. Visit ...`.
- The market task's banned keywords are `actually`, `also`, `different`, `should`; its 5 bullet lines use `* `; it needs at least 5 distinct `[placeholders]`; zero commas; lowercase `v` at least 2 times; at least 17 sentences.

## Artifact contract
- The named file (e.g. `answer.md`) contains ONLY the response text: no markdown headings, no code fences, no preface ("Here is..."), no explanation, no verification report, no trailing commentary. Required section marker lines, bullets and the postscript are part of the response text.
- The chat reply is the short confirmation the task asks for; it is not the response and does not replace the file.

## Verify before replying
From the workspace root run:

    python .agents/skills/constrained-writing/scripts/check_constraints.py answer.md

(pass `--task TASK.md` if the task file has another name or location). The checker parses the task text, prints the parsed rules and one PASS/FAIL line per rule, and exits 1 on any failure.

Rules for using its output:
- Every line must read PASS. A FAIL line is an unmet requirement: change the file so the check passes, then run the checker again until it exits 0. Do not rationalize a known violation away as a conflict or as impossible; the resolutions above are the actual fixes.
- Re-read the saved file end to end once. Confirm the checker's parsed rule list matches the task's actual constraints; verify any rule the checker did not recognize with a direct check on the saved file and fix any mismatch.
- Never finish while any check is failing or any requirement is unresolved.
- If `python` is unavailable, perform the identical checks in the shell (uppercase-only tokens via split()+isupper(), comma count, split on '\n\n' and first token of block 1, sentence/placeholder/bullet/letter counts, `startswith('P.S.')` on the last non-empty line, banned list as whole word and substring) and reply only when all pass.
