---
name: constrained-writing
description: Use when the task constrains the response text itself (required or forbidden keywords, letter or word case, all-caps limits, forbidden punctuation, sentence/word/paragraph counts, a required opening word, markdown highlights, double-quotation wrapping, a closing phrase). Covers resolving clashes between constraints, the artifact contract, and mechanically checking the saved answer file.
---

# Constrained writing

## Analytic move: turn every constraint into a mechanical test
Read TASK.md once and write a ledger with one row per explicit constraint:
constraint -> exact test -> target value.

Cover every family that appears:
- lexical include / exclude (keywords, a word repeated N times, a word limited to fewer than N) -> occurrence counts; forbidden keywords: zero hits as whole word AND as case-insensitive substring
- typographic: lowercase / no capitals -> zero uppercase characters; forbidden characters (e.g. no commas) -> zero occurrences; markdown highlight spans `*...*`
- length: sentence count, word count, exact paragraph count, highlight count
- structure: paragraph opening word; entire response wrapped in double quotation marks; required closing phrase; and the position of each
- deliverable: the exact file name and path the task names (e.g. `answer.md` in the workspace root)

## Counting rules
- Paragraphs are the blocks of `text.split('\n\n')` -- the literal two-character sequence. Every blank line creates a new paragraph; leave no extra blank lines, not even at the end. A single '\n' inside a block does not create a paragraph. Save the file with LF line endings, not CRLF.
- "Paragraph N must start with word X" tests block N's first whitespace-delimited token, so paragraph 1 is EVERYTHING before the first '\n\n'. Leading whitespace is ignored by split(); attached punctuation is not, so the word must have no punctuation before or immediately after it.
- Sentences are non-empty terminal-punctuation segments (`[.!?]+`). Aim a margin above the minimum (e.g. 20+ for a minimum of 15) because splitters differ; the closing phrase and any abbreviations affect the count.
- Words are whitespace-delimited tokens. A standalone `A` or `I`, an initialism and a token like `PLAN.` all have `token.isupper()` True; count all-caps words with that test. For a minimum, use enough whole uppercase words (e.g. PLAN, FIRST, SECOND...) that punctuation or a single-letter token cannot make the count fall short; for a maximum, avoid sentence-initial `A`/`I`, acronyms and labels.
- Markdown highlights are single-asterisk spans `*highlighted section*`, not `**bold**` and not bullet lines; count spans matching `*[^*\n]+*` and use at least the required number (a small margin, e.g. 5 for a minimum of 4, is safe).
- "Wrap your entire response with double quotation marks" means the saved file's first non-whitespace character is `"` and its last non-whitespace character is `"`. The wrapper is part of the response text, not an instruction about the chat reply.
- "the word X should appear less than N times" counts occurrences of X; zero is safest, and avoid words that merely contain X (e.g. `ongoing` contains `going`).
- Forbidden characters and forbidden words have zero occurrences everywhere, including inside required literals.

## Resolving clashes: satisfy both constraints on the same text
- A global style rule (all lowercase, no commas) applies to the ENTIRE response, including any literal string the task requires: transform the literal to comply (lowercase it, strip the banned character), never exempt it, and never reproduce the prompt's spelling at the cost of another stated constraint.
- A required paragraph opening word must be the literal first whitespace-delimited token of its '\n\n' block. Nothing may precede it inside the block: no heading, no section-marker line, no colon, comma, period, quote, asterisk or other punctuation; and no punctuation may immediately follow it. A required outer double-quote wrapper belongs to the whole response, not to the block's first token.
- A required closing phrase is the quoted phrase text without the prompt template's own trailing sentence period (`Have a great day ahead..` -> `Have a great day ahead.`), single terminal period, and under an all-lowercase rule the target is lowercased.
- When the response must be wrapped in double quotation marks AND finish with a closing phrase, the phrase is the last text inside the wrapper: the closing quotation mark follows the phrase's final period and is the last character of the file (e.g. `... Have a great day ahead."`). Never move the phrase after the closing quotation mark and never drop the wrapper.
- If two constraints still look mutually exclusive, keep both by transforming the literal (lowercase it, remove a banned character, attach it, quote it). Never drop a requirement or declare the task impossible.

## Artifact contract
- The named file (e.g. `answer.md` in the workspace root) contains ONLY the response text: no markdown headings, no code fences, no preface ("Here is..."), no explanation, no verification report, no trailing commentary. Required highlight spans and the closing phrase are part of the response text.
- The chat reply is the short confirmation the task asks for; it is not the response and does not replace the file.

## This task's verified layout
In this workspace the task file is `TASK.md` at the root and the deliverable is `answer.md` in the root. The accepted layout is one double-quoted response with 7 `\n\n`-separated paragraphs, nothing after the closing quotation mark, paragraph 7 opening with the bare token `breeze`, the four keywords present, zero commas, `going` below its limit (zero is safest), lowercase `v` above its minimum, 15+ sentences, 4+ single-asterisk highlight spans and 8+ all-caps tokens. The checker parses these rules from TASK.md; treat a FAIL line as a blocker. If TASK.md differs from this description, the general procedure above and the checker's parsed rule list take precedence.

## Verify before replying
From the workspace root run:

    python .agents/skills/constrained-writing/scripts/check_constraints.py answer.md

The checker parses the task text, prints the parsed rules and one PASS/FAIL line per rule, and exits 0 only when every extracted check passes (1 on any failure, 2 when an input file is missing or no rule is recognized).

Rules for using its output:
- Every line must read PASS and the exit code must be 0. A FAIL line is an unmet requirement, even if it is one punctuation mark, one all-caps token or one missing quote: change the file so the check passes, then run the checker again. Do not rationalize a known violation away as a conflict.
- Re-read the saved file end to end once. Confirm the checker's parsed rule list matches the task's actual constraints; verify any rule the checker did not recognize with a direct check on the saved file and fix any mismatch.
- Never finish while any check is failing or any requirement is unresolved.
- If `python` is unavailable, perform the identical checks in the shell (first/last character quote check, comma count, split on '\n\n' and each block's first token, sentence/letter/highlight/all-caps counts, keyword hits, `endswith` on the unquoted inner response) and reply only when all pass.
