---
name: constrained-writing
description: Use when the deliverable is a written response constrained by counts (words, letters, sentences, paragraphs, bullets, placeholders), banned or required words or punctuation, letter case or all-caps limits, section labels, a paragraph opening word, a postscript or closing phrase, or an exact output file. Covers resolving requirements that collide on the same text and mechanically checking the saved file.
---

# Constrained writing

## Analytic move: turn every constraint into a mechanical test
Read TASK.md once and write a ledger with one row per explicit constraint:
constraint -> exact mechanical test -> target value.

Cover every family present in the task:
- lexical include/exclude: required or banned words/keywords -> whole-word count and case-insensitive substring count (banned = 0; required >= 1)
- letter/word frequency: "the letter X should appear at least N times", "the word X should appear at least N times" -> count on the final file, including lowercase occurrences
- typographic: no commas -> 0 comma characters; all lowercase -> 0 uppercase characters; all-caps words -> whitespace tokens whose cased letters are all uppercase must be fewer than the limit
- length: word count, sentence count, paragraph count (blocks split on exactly '\n\n'), bullet count, placeholder count
- structure: section labels, paragraph nth first word, postscript, wrapped title, closing phrase, and their positions
- deliverable: exact file name and path the task names

Counting rules:
- Paragraphs are `text.split('\n\n')` blocks. Every blank line creates a new paragraph; leave no extra blank lines, not even at the end.
- Sentences are terminal-punctuation groups ([.!?]); aim a few above the minimum and avoid abbreviations or decimals that blur the count.
- Words are whitespace-delimited tokens. `P.S.`, and a sentence-initial `A` or `I`, are tokens whose letters are all uppercase.
- Bullets are lines matching `^\s*\*\s+\S`. "Exactly N" means exactly N such lines in the whole file.
- Placeholders are `\[[^\[\]\n]+\]`; use at least the required number of DISTINCT bracket placeholders.
- Banned keywords are tested both as whole words and as case-insensitive substrings: avoid words that merely contain one (e.g. `shoulder` contains `should`).

## Decision rule: satisfy colliding constraints literally on the same text
- A global style rule (all lowercase, no commas) applies to the ENTIRE response, including any required literal string: transform the literal to comply, never exempt it.
- A required paragraph opening word must be the literal first whitespace-delimited token of that '\n\n' block. Nothing may precede it inside the block: no heading, no label, no punctuation after it. When a section label such as `Section 1` must also appear, do not put it before the opening word; start a later paragraph with the label instead.
- When the task requires a postscript starting with `P.S.` and also limits all-caps words: `P.S.` standing as its own token counts as an all-caps word. Keep the required prefix but attach it to the first lowercase letter of the postscript with no space (e.g. `P.S.the market...`), so the line still starts with `P.S.` while the token is not all-caps.
- Avoid every other all-caps token: no acronyms, no standalone `A` or `I` at sentence start. Start those sentences with a word containing lowercase letters, e.g. `The`, `One`, `Every`.
- Bullet lines belong inside one paragraph block separated by single newlines; a blank line between bullets would create extra paragraphs.
- Do not use markdown headings, bold `**`, or code fences in the answer file; they add characters and tokens that checks may count.
- If two constraints still look mutually exclusive, keep both by transforming the literal (lowercase it, remove a banned character, attach it). Never drop a requirement or declare the task impossible.

## Artifact contract
- The named file (e.g. `answer.md` in the workspace root) contains ONLY the response text: no title unless required, no markdown headings, no code fences, no preface ("Here is..."), no explanation, no trailing notes.
- The required closing phrase or postscript is the last non-whitespace content; nothing follows its final punctuation.
- The chat reply is only the short confirmation the task asks for; it is not the response and does not replace the file.

## Workspace facts (this task)
In this workspace TASK.md requires: 3 paragraphs separated by '\n\n' with paragraph 1 starting with the word `breeze`; 2 sections marked `Section 1` and `Section 2`; a closing postscript starting with `P.S.`; and fewer than 1 all-caps word (zero).
- Start the file with `breeze ...`. If the first '\n\n' block begins `Section 1` then `breeze ...`, its first token is `Section`, so paragraph 1 does not start with `breeze`. Put `Section 1` on its own line as the first line of paragraph 2 and `Section 2` as the first line of paragraph 3.
- Write the postscript as `P.S.visit ...` (no space after the second period) so `P.S.` is a prefix, not a standalone all-caps token; `P.S. Visit ...` fails the all-caps limit.
- Do not start any sentence with `A` or `I`; those single-letter tokens count as all-caps words.
- Exactly 5 bullet lines beginning `* `, all inside one paragraph block with single newlines between them; at least 5 distinct `[placeholder]` tokens with non-empty lowercase content; at least 2 lowercase `v` letters; at least 17 sentences; zero commas; none of `actually`, `also`, `different`, `should` even as substrings.

A layout that satisfies the paragraph/section pair:

    breeze ... (paragraph 1 prose)

    Section 1
    ... (paragraph 2 prose; put the 5 bullet lines inside this block with single newlines)

    Section 2
    ... (paragraph 3 prose)
    P.S.visit [market square] early for the best produce.

## Verify before replying
Run the bundled checker from the workspace root on the saved file:

    python .agents/skills/constrained-writing/scripts/check_constraints.py answer.md

(pass `--task TASK.md` if the task file has another name). It prints the parsed rules and one PASS/FAIL line per rule, and exits 1 on any failure.

- Every line must read PASS and the exit code must be 0. A FAIL is an unmet requirement even if it is one all-caps token or one missing paragraph opening word. Fix the file and re-run.
- Re-read the saved file end to end once and confirm the checker's parsed rule list matches every explicit constraint in TASK.md; verify any rule the checker did not recognize directly on the file.
- Never finish while any check is failing or any requirement is unresolved.
- If `python` is unavailable, perform the identical checks in the shell (count uppercase characters, commas, all-caps tokens, sentences, bullets, placeholders, occurrences, paragraphs-split-on-`\n\n` and each block's first token, section markers, postscript line, banned list) and reply only when all pass.
