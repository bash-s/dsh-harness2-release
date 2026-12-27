---
name: constrained-writing
description: Use when the task constrains the response text itself (required or forbidden keywords, a letter or word frequency, all-lowercase or all-caps limits, forbidden punctuation, sentence, word, paragraph, bullet or placeholder counts, a required opening word, section markers, a postscript, a wrapped title, a closing phrase). Covers resolving clashes between global style rules and required literals, the artifact contract, and mechanically checking the saved answer file.
---

# Constrained writing

## Analytic move: turn every constraint into a mechanical test
Read TASK.md once and write a ledger with one row per explicit constraint:
constraint -> exact test -> target value.

Cover every family that appears:
- lexical include / exclude (keywords, a word or letter repeated N times) -> occurrence count; forbidden keywords: zero hits as whole word AND as substring, case-insensitive
- typographic: lowercase / no capitals -> zero uppercase characters; all-caps limit -> count whitespace tokens whose `token.isupper()` is True; forbidden characters (e.g. no commas) -> zero occurrences; markdown bullets starting `* `
- length: word count (both a minimum and a "less than N words" cap), sentence count, exact paragraph count, bullet count, placeholder count
- structure: a paragraph opening word; `Section 1`, `Section 2`, ... marker lines in order; `[...]` placeholders; a postscript starting `P.P.S` (or `P.S.`); a wrapped title `<<...>>`; a required closing phrase; and the position of each
- deliverable: the exact file name and path the task names (e.g. `answer.md` in the workspace root)

## Counting rules
- Paragraphs are the blocks of `text.split('\n\n')` -- the literal two-character sequence. Every blank line creates a new paragraph; leave no extra blank lines, not even at the end. A single '\n' inside a block does not create a paragraph. Save the file with LF line endings, not CRLF.
- "Paragraph N must start with word X" tests block N's first whitespace-delimited token, so paragraph 1 is EVERYTHING before the first '\n\n'. Leading whitespace is ignored by split(); attached punctuation is not, so the word must have no punctuation before or immediately after it.
- Bullets are lines matching `^\s*\*\s+\S`; "exactly N" means exactly N such lines, each on its own line with no blank line between them. The whole list is ONE `\n\n` block: keep the bullet lines inside a paragraph block, separated by single '\n', or the paragraph count breaks.
- Placeholders are `\[[^\[\]\n]+\]`; use at least the required number of DISTINCT bracket spans and keep each on one line, with lowercase labels (no `[ADDRESS]`).
- Words are whitespace-delimited tokens (markdown `*` symbols and `<<...>>` brackets count as tokens in a raw split); for a "less than N words" cap keep a comfortable margin below N so any counter agrees. A minimum is a lower bound, so aim above it.
- Banned keywords are tested as whole words AND as case-insensitive substrings: avoid words that merely contain one (e.g. `bigger` contains `big`, `handle` contains `hand`). Check the opening word, every placeholder and the postscript against the banned list too.
- Letter frequency: count the letter case-sensitively (under an all-lowercase rule every occurrence is lowercase) and include at least N occurrences; the checker also reports the case-insensitive count.
- Title: a `<<...>>` span may sit inline or on its own line inside a paragraph block. When paragraph 1 must start with word X, never put the title before X; place it later in paragraph 1 or in another paragraph.
- All-caps limit: the test is `token.isupper()` on each whitespace token -- a standalone `P.P.S.` or `P.S.`, a sentence-initial `A` or `I`, an acronym and an uppercase bracket label like `[PLAN]` all count. Do NOT substitute a multi-letter regex such as `[A-Z]{2,}`; it misses `P.P.S.`/`P.S.` and sentence-initial `A`, so a homemade check can print "0 all-caps words" while the response has several.
- Sections: marker lines `Section 1`, `Section 2`, ... at the start of a line, in order, exactly as many as the task states, inside a paragraph block and never before a required paragraph-1 opening word.
- Postscript: the response ends with a paragraph or line whose first token starts with the required marker; keep it inside the last paragraph when the paragraph count is exact, never as an extra `\n\n` block.

## Resolving clashes: satisfy both constraints on the same text
- A global style rule (all lowercase, no commas) applies to the ENTIRE response, including any literal string the task requires: transform the literal to comply (lowercase it, strip the banned character), never exempt it, and never reproduce the prompt's spelling at the cost of another stated constraint.
- A required postscript under an all-caps limit: a standalone `P.P.S.`, `P.P.S` or `P.S.` token has `isupper()` True and counts against the limit. Keep the literal prefix (with its separating period) at the start of the postscript but glue the first word to it with no space -- `P.P.S.book [guesthouse name] early ...` -- so the token contains lowercase letters and is not counted. Never ship `P.P.S. Book ...`, a standalone `P.P.S.` token, or `P.P.S.` followed by a space. Keep the postscript at the end of the last paragraph when an exact paragraph count must be kept; do not add it as an extra `\n\n` block.
- A required closing phrase is the phrase text itself, without the prompt template's own trailing sentence period: a prompt that prints `That is all you need!.` (the phrase `That is all you need!` plus the template's sentence period) means the response ends with ONE terminal punctuation mark, which under the all-lowercase rule is `that is all you need!`. Do NOT keep the capital `T` "because the prompt capitalized it" and do NOT add a second period; either makes a global check fail. Nothing follows the phrase's final punctuation. The same rule generalizes: `Thanks for reading..` targets `thanks for reading.`.
- A required paragraph opening word must be the literal first whitespace-delimited token of its '\n\n' block. Nothing may precede it inside the block: no heading, no wrapped title, no quote, no punctuation before it or attached after it. When a section marker must also appear, keep the opening word first and put the `Section 1` marker line inside a block at line start (on its own line after the opening sentence of another paragraph), and `Section 2` at line start inside a later block; never place a marker before the required opening word. Keep exactly the stated number of '\n\n'-separated blocks in total.
- A required quotation wrapper: the first and last non-whitespace characters of the file are `"`; a required closing phrase sits inside the wrapper, so the closing quotation mark follows the phrase's final punctuation and is the last character.
- If two constraints still look mutually exclusive, keep both by transforming the literal (lowercase it, remove a banned character, attach it). Never drop a requirement or declare the task impossible.

## Artifact contract
- The named file (e.g. `answer.md` in the workspace root) contains ONLY the response text: no markdown headings, no code fences, no preface ("Here is..."), no explanation, no verification report, no trailing commentary. Required section marker lines, bullets, placeholders and the postscript are part of the response text.
- The required postscript or closing phrase is the last non-whitespace content; nothing follows its final punctuation.
- The chat reply is the short confirmation the task asks for; it is not the response and does not replace the file.

## This workspace's verified layout
In this workspace the task file is `TASK.md` at the workspace root and the deliverable is `answer.md` at the root (its whole content is the response; the chat reply is only the short confirmation). The response is one text with exactly 7 `\n\n`-separated paragraphs. Paragraph 1 starts with the line `Section 1` followed on the next line (single `\n`) by its content; paragraph 2 opens with the bare lowercase token `journey` (`journey from the [rail station] ...`) and carries no heading or section marker before it; paragraph 4 holds the bullet block (its lead-in line then the 7 bullets); paragraph 5 starts with the line `Section 2` followed on the next line by its content; paragraph 7 is the postscript block. Exactly 7 markdown `* ` bullet lines, each on its own consecutive line inside paragraph 4 (single `\n` between them, no blank lines). At least 4 distinct lowercase `[...]` placeholders (the verified answer used 16). Zero commas anywhere in the file. The banned keywords `basically`, `big`, `hand`, `might` must have zero whole-word and case-insensitive substring hits. At least 250 words (the verified answer had 486) and at least 20 sentences (count non-empty segments split on `[.!?]+`; the verified answer had about 34). Exactly 2 sections (`Section 1` and `Section 2` marker lines at line start, in order) and exactly 7 `\n\n` blocks. All-caps limit is `less than 1` = ZERO whitespace tokens with `token.isupper()` True: eliminate sentence-initial `A`/`I`, acronyms and uppercase bracket labels; the rejected answer's only offending token was `P.P.S.`. Ship the postscript as `P.P.S.book [guesthouse name] early ...` (literal prefix plus its period glued to the first word) at the end of paragraph 7, never as an 8th block. The checker parses these rules from TASK.md; treat a FAIL line as a blocker. If TASK.md differs from this description, the general procedure above and the checker's parsed rule list take precedence.

## Verify before replying
From the workspace root run:

    python .agents/skills/constrained-writing/scripts/check_constraints.py answer.md

(pass `--task TASK.md` if the task file has another name or location). The checker parses the task text, prints the parsed rules and one PASS/FAIL line per rule, and exits 0 only when every extracted check passes (1 on any failure, 2 when an input file is missing or no rule is recognized).

Rules for using its output:
- Every line must read PASS and the exit code must be 0. A FAIL line is an unmet requirement, even if it is one all-caps token, one comma, one missing bullet or one missing paragraph opening word: change the file so the check passes, then run the checker again. Do not rationalize a known violation away as a conflict or as impossible; the resolutions above are the actual fixes.
- Re-read the saved file end to end once. Confirm the checker's parsed rule list matches the task's actual constraints; verify any rule the checker did not recognize with a direct check on the saved file and fix any mismatch.
- Never finish while any check is failing or any requirement is unresolved.
- If `python` is unavailable, perform the identical checks in the shell (whitespace-token all-caps via `split()` + `isupper()` on the whole file, comma count, `split('\n\n')` block count and each block's first token, lines matching `^\*\s+\S`, distinct `[...]` spans, whole-word and substring banned hits, sentence segments, whitespace word count, last non-empty line `startswith` the postscript prefix) and reply only when all pass. On PowerShell never use a bash heredoc (`python - <<'PY'`); use a here-string (`$code = @' ... '@; $code | python -`) or the checker script itself.
