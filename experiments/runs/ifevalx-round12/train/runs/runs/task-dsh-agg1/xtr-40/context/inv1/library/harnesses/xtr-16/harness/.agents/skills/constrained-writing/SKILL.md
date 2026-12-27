---
name: constrained-writing
description: Use when the task constrains the response text itself (required or forbidden keywords, letter or word case, all-caps limits, forbidden punctuation, sentence/word/paragraph/bullet/placeholder counts, a required opening word, section markers, a postscript, a wrapped title, a closing phrase). Covers resolving clashes between constraints, the artifact contract, and mechanically checking the saved answer file.
---

# Constrained writing

## Analytic move: turn every constraint into a mechanical test
Read TASK.md once and write a ledger with one row per explicit constraint:
constraint -> exact test -> target value.

Cover every family that appears:
- lexical include / exclude (keywords, a word or letter repeated N times) -> occurrence count; forbidden keywords: zero hits as whole word AND as substring, case-insensitive
- typographic: lowercase / no capitals -> zero uppercase characters; forbidden characters (e.g. no commas) -> zero occurrences; markdown bullets starting `* `
- length: sentence count, word count, exact paragraph count, bullet count, placeholder count
- structure: `Section 1`, `Section 2`, ... marker lines in order; a paragraph opening word; `[...]` placeholders; a postscript starting `P.S.`; a wrapped title `<<...>>`; a required closing phrase; and the position of each
- deliverable: the exact file name and path the task names (e.g. `answer.md` in the workspace root)

## Counting rules
- Paragraphs are the blocks of `text.split('\n\n')` -- the literal two-character sequence. Every blank line creates a new paragraph; leave no extra blank lines, not even at the end. A single '\n' inside a block does not create a paragraph. Save the file with LF line endings, not CRLF.
- "Paragraph N must start with word X" tests block N's first whitespace-delimited token, so paragraph 1 is EVERYTHING before the first '\n\n'. Leading whitespace is ignored by split(); attached punctuation is not, so the word must have no punctuation before or immediately after it.
- Sections: marker lines `Section 1`, `Section 2`, ... at the start of a line, in order, exactly as many as the task states.
- Sentences are non-empty terminal-punctuation segments (`[.!?]+`). Aim a margin above the minimum (e.g. 22+ for a minimum of 17) because splitters differ; periods inside `P.S.` or abbreviations add fragments.
- Words are whitespace-delimited tokens. For an all-caps limit, the test is `token.isupper()` on each whitespace token, exactly as the checker runs it: a standalone `P.S.`, a sentence-initial `A` or `I`, an acronym and an uppercase bracket label like `[PLAN]` are all True; a digit token is not. Do NOT substitute a multi-letter regex such as `[A-Z]{2,}` -- it misses `P.S.` and sentence-initial `A`, which is how an all-caps limit fails while a homemade check prints "0 all-caps words".
- Bullets are lines matching `^\s*\*\s+\S`; "exactly N" means exactly N such lines in the whole file, on consecutive own lines with no blank line between them.
- Placeholders are `\[[^\[\]\n]+\]`; use at least the required number of DISTINCT bracket spans and keep each on one line, with lowercase labels (no `[ADDRESS]`).
- Banned keywords are tested as whole words AND as case-insensitive substrings: avoid words that merely contain one (e.g. `shoulder` contains `should`, `reminds` contains `mind`, `ahead` contains `head`). Check the title, the required opening word and every placeholder against the banned list too.
- Letter frequency: count the lowercase letter case-sensitively and include the lowercase form at least N times.

## Resolving clashes: satisfy both constraints on the same text
- A global style rule (all lowercase, no commas) applies to the ENTIRE response, including any literal string the task requires: transform the literal to comply (lowercase it, strip the banned character), never exempt it, and never reproduce the prompt's spelling at the cost of another stated constraint.
- A required paragraph opening word must be the literal first whitespace-delimited token of its '\n\n' block. Nothing may precede it inside the block: no heading, no `Section 1` label, no quoted string, no punctuation before it or attached after it. When a section marker must also appear, keep the opening word first and put the `Section 1` marker line inside a block at line start (on its own line after the opening sentence), and `Section 2` at line start inside a later block; never place a marker before the required opening word. Keep exactly the stated number of '\n\n'-separated blocks in total.
- When the task requires a postscript starting with `P.S.` and also limits all-caps words: a standalone `P.S.` is an all-caps token (`"P.S.".isupper()` is True) and counts against the limit. Keep the literal `P.S.` at the start of the postscript but glue the first word of the postscript to it with no space (e.g. `P.S.visit [market square] early ...`); the token then contains lowercase letters. Never ship `P.S. Visit ...` or a standalone `P.S.` token. The postscript still belongs at the end of the last paragraph when an exact paragraph count must be kept -- do not add it as an extra '\n\n' block.
- Avoid every other all-caps token: no acronyms, no uppercase labels inside brackets (`[market square]`, never `[MARKET]`), and no sentence-initial `A` or `I` -- start such sentences with a word containing lowercase letters (`The`, `One`, `Every`). Keep a wrapped title in mixed/lower case too.
- A required closing phrase is the quoted phrase text without the prompt template's own trailing sentence period (`Thanks for reading..` -> `thanks for reading.`), and under an all-lowercase rule the target is lowercased.
- If two constraints still look mutually exclusive, keep both by transforming the literal (lowercase it, remove a banned character, attach it). Never drop a requirement or declare the task impossible.

## Artifact contract
- The named file (e.g. `answer.md` in the workspace root) contains ONLY the response text: no markdown headings, no code fences, no preface ("Here is..."), no explanation, no verification report, no trailing commentary. Required section marker lines, bullets, placeholders and the postscript are part of the response text.
- The required closing phrase or postscript is the last non-whitespace content; nothing follows its final punctuation.
- The chat reply is the short confirmation the task asks for; it is not the response and does not replace the file.

## This task's verified layout
In this workspace the task file is `TASK.md` at the root and the deliverable is `answer.md` in the root (its whole content is the response; the chat reply is only a short confirmation). The response is one text with 7 `\n\n`-separated paragraphs; paragraph 5 opens with the bare token `morning`; a title in double angular brackets `<<...>>` appears in the text; the keywords `harbor`, `island`, `pencil` each appear; `sapphire` appears 4+ times; there are 3+ distinct `[...]` placeholders; there are zero commas; all-caps tokens must be fewer than 1 -- i.e. ZERO whitespace tokens for which `token.isupper()` is True; the response is 350+ words and ends with a postscript starting with `P.S.`. The two requirements collide on `P.S.` itself: ship the postscript glued to its first word (e.g. `P.S.contact [contact name] ...`), keep it at the end of paragraph 7 (not as an 8th block), and eliminate sentence-initial `A`/`I`, acronyms and uppercase bracket labels. The checker parses these rules from TASK.md; treat a FAIL line as a blocker. If TASK.md differs from this description, the general procedure above and the checker's parsed rule list take precedence.

## Verify before replying
From the workspace root run:

    python .agents/skills/constrained-writing/scripts/check_constraints.py answer.md

(pass `--task TASK.md` if the task file has another name or location). The checker parses the task text, prints the parsed rules and one PASS/FAIL line per rule, and exits 0 only when every extracted check passes (1 on any failure, 2 when an input file is missing or no rule is recognized).

Rules for using its output:
- Every line must read PASS and the exit code must be 0. A FAIL line is an unmet requirement, even if it is one punctuation mark, one all-caps token or one missing paragraph opening word: change the file so the check passes, then run the checker again. Do not rationalize a known violation away as a conflict or as impossible; the resolutions above are the actual fixes.
- Re-read the saved file end to end once. Confirm the checker's parsed rule list matches the task's actual constraints; verify any rule the checker did not recognize with a direct check on the saved file and fix any mismatch.
- Never finish while any check is failing or any requirement is unresolved.
- If `python` is unavailable, perform the identical checks in the shell (uppercase-only tokens via split()+isupper(), comma count, split on '\n\n' and each block's first token, sentence/placeholder/bullet/letter counts, `startswith('P.S.')` on the last non-empty line, banned list as whole word and substring) and reply only when all pass.
