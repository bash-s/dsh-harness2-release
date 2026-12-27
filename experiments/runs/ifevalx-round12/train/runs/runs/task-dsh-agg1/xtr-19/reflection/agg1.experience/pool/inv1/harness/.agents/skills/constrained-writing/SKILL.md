---
name: constrained-writing
description: Use when the deliverable is a written response that must satisfy many explicit constraints at once (required or forbidden keywords, lowercase or all-caps rules, forbidden punctuation, word/sentence/paragraph/bullet/placeholder counts, a required opening word or title, a required closing phrase, a letter or word frequency). Covers resolving apparent clashes between global style rules and required literals, the artifact contract, and mechanically checking the saved file.
---

# Constrained writing

## Turn every constraint into a mechanical test
Read TASK.md once and write a ledger with one row per explicit constraint:
constraint -> exact test -> target value.

Cover every family that appears:
- lexical include / exclude (keywords, a word or letter repeated N times) -> occurrence count; forbidden keywords: zero hits as whole words AND as case-insensitive substrings
- typographic: all lowercase / no capitals -> zero uppercase characters; forbidden characters (e.g. no commas) -> zero occurrences; English
- length: word count (both minimum and MAXIMUM), sentence count, exact paragraph count, bullet count, placeholder count, letter count
- structure: a wrapped title `<<...>>`, `[...]` placeholders, a paragraph opening word, markdown bullet lines, a required closing phrase, and the position of each
- deliverable: the exact file name and path the task names (e.g. `answer.md` in the workspace root)

## Counting rules
- Paragraphs are the blocks of `text.split('\n\n')`, the literal two-character sequence. Every blank line creates a new paragraph; leave no extra blank line, not even at the end. A single `\n` inside a block does not create a paragraph. Save the file with LF line endings, not CRLF.
- "Paragraph N must start with word X" tests block N's first whitespace-delimited token; paragraph 1 is everything before the first `\n\n`. No heading, title, marker, quote or punctuation may come before it inside the block, and no punctuation may immediately follow it.
- Words are whitespace-delimited tokens. A maximum such as "less than 150 words" is a strict upper bound on that count: keep a margin below it; a minimum is a lower bound, so aim above it.
- Markdown bullets are lines matching `^\s*\*\s+\S`. "Exactly N bullet points" means exactly N such lines. Bullet lines are separated from one another by single `\n` and sit inside a `\n\n` paragraph block; do not put blank lines between them, or each bullet group becomes extra paragraphs.
- Placeholders are `\[[^\[\]\n]+\]`; use at least the required number of DISTINCT bracket spans, each on one line, with lowercase labels.
- Banned keywords are tested as whole words AND as case-insensitive substrings: avoid words that merely contain one (e.g. `ahead` contains `head`, `largely` contains `large`). Check the title, the opening word and every placeholder against the banned list too.
- Letter frequency: count the exact letter case-sensitively and include the lowercase form at least N times (the checker counts `answer.count(letter)`).
- Title: a `<<...>>` span may sit inline or on its own line inside a paragraph block. When paragraph 1 must start with word X, never put the title before X; place it later in paragraph 1 or in another paragraph.

## Resolving clashes: satisfy all constraints on the same text
- A global style rule (all lowercase, no capitals, no commas) governs the ENTIRE response, including any literal phrase, title, keyword or placeholder the task requires. Transform the literal to comply (lowercase it, strip a banned character); never carve out an exception for it, never reproduce the prompt's spelling at the cost of another stated constraint, and never declare the task impossible.
- A required closing phrase is the phrase text itself, without the prompt template's own sentence period. A prompt that writes `Finish your response with this exact phrase Thanks for reading.. No other words should follow` means the phrase `Thanks for reading.` plus the template's own final period, so the answer ends with ONE terminal period. Under an all-lowercase rule the target is lowercased, e.g. `thanks for reading.`.
- When the closing phrase contains its own final punctuation (e.g. `!`), the template may add a further `.` after it: drop only that template period, then apply the case rule, e.g. `That is all you need!.` -> `that is all you need!`.
- The closing phrase is the last non-whitespace content of the file; no words follow its final punctuation.
- If two constraints still look mutually exclusive, keep both by transforming or placing the literal. Never drop a requirement, and never keep a violating capital "because the prompt capitalized it".

## Artifact contract
- The named file (e.g. `answer.md` in the workspace root) contains ONLY the response text: no markdown headings, no code fences, no preface ("Here is..."), no explanation, no verification report, no trailing commentary. Required titles, bullets and placeholders are part of the response text.
- The chat reply is the short confirmation the task asks for; it is not the response and does not replace the file.

## Verified facts for this workspace
In this workspace the task is `TASK.md` at the root and the deliverable is `answer.md` in the root. The task requires: an all-lowercase English response; at least 4 distinct `[...]` placeholders; zero occurrences of `basically`, `head`, `idea`, `large` (checked as whole words and substrings); fewer than 150 words; the closing phrase printed `That is all you need!.`; a `<<...>>` title; exactly 3 `\n\n`-separated paragraphs with paragraph 1 starting with the bare token `glass`; the keywords `forest`, `silver`, `umbrella`, `yarn`; exactly 8 markdown `* ` bullet lines; and at least 3 occurrences of `v`. The global lowercase rule and the prompt-spelled closing phrase collide on `That`; the required target is `that is all you need!` (lowercase, one `!`, and the prompt's trailing template period dropped). The 8 bullet lines must live inside one paragraph block using single newlines, so the file still has exactly 3 blocks. The checker parses these rules from TASK.md; if TASK.md differs from this description, the general procedure and the checker's parsed rule list take precedence.

## Verify before replying
From the workspace root run:

    python .agents/skills/constrained-writing/scripts/check_constraints.py answer.md

(pass `--task TASK.md` if the task file has another name or location). The checker parses the task text, prints the parsed rules and one PASS/FAIL line per rule, and exits 0 only when every extracted check passes (1 on any failure, 2 when an input file is missing or no rule is recognized).

Rules for using its output:
- Every line must read PASS and the exit code must be 0. A FAIL line is an unmet requirement, even if it is one uppercase letter inside the required phrase or one word above the maximum: change the file, then run the checker again. Do not rationalize a failing check away as a conflict, impossible, or an over-strict checker.
- Re-read the saved file end to end once. Confirm the checker's parsed rule list matches the task's actual constraints; verify any rule the checker did not recognize with a direct check on the saved file and fix any mismatch.
- Never finish while any check is failing or any requirement is unresolved.
- If `python` is unavailable, perform the identical checks in the shell (count uppercase characters, count words, split on `\n\n`, check paragraph 1's first token, count bullet lines, distinct placeholders, keyword and banned hits, letter counts, `endswith` on the lowercased closing target) and reply only when all pass.
