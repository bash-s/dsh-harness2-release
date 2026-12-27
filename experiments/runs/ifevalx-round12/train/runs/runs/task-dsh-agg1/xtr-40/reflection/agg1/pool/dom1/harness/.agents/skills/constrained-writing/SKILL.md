---
name: constrained-writing
description: Use when the task constrains the response text itself (required or forbidden keywords, word case, all-caps limits, forbidden punctuation, sentence, word or paragraph counts, a required opening word, section markers, a postscript, a quotation wrapper, a closing phrase) or asks for the response in a named file such as answer.md. Covers the deliverable contract, the exact mechanical test for each constraint, how the apparent clashes in this task family are resolved, and checking the saved answer file.
---

# Constrained writing

## Analytic move: turn every constraint into a mechanical test
Read TASK.md once and write a ledger with one row per explicit constraint:
constraint -> exact test -> target value -> where in the deliverable it applies.

Cover every family that appears:
- lexical include / exclude (keywords, a word or letter repeated N times) -> occurrence count; forbidden keywords: zero hits as whole word AND as case-insensitive substring
- typographic: lowercase / no capitals -> zero uppercase characters; all-caps limit -> count whitespace tokens whose `token.isupper()` is True; forbidden characters (e.g. no commas) -> zero occurrences
- length: word count (minimum or "less than N words" cap), sentence count, exact paragraph count, section count
- structure: a paragraph opening word; `Section 1`, `Section 2`, ... marker lines in order; a postscript starting `P.P.S` (or `P.S.`); a quotation wrapper; and the position of each
- deliverable: the exact file name and path the task names (e.g. `answer.md` in the workspace root) and what the chat reply is for

## Counting rules
- A "word" is a whitespace-delimited token; a leading or trailing quotation mark stays attached to the first or last token. A minimum is a lower bound, so aim above it; a "less than N words" cap is an upper bound, so keep a margin below it.
- Paragraphs are the blocks of `text.split('\n\n')` -- the literal two-character sequence. Every blank line creates a new paragraph, including a marker line separated by a blank line from the prose; leave no extra blank lines, not even at the end. A single '\n' inside a block does not create a paragraph. Save the file with LF line endings, not CRLF.
- "There should be N paragraphs" means exactly N blocks when split on '\n\n'. Section marker lines and the postscript are part of that block count: either put a marker at the start of a line inside an existing block or make the marker its own block, and then account for that block in the total. Never append the postscript as an extra '\n\n' block when the paragraph count is exact.
- "Paragraph N must start with word X" tests block N's first whitespace-delimited token, so block N is the N-th chunk of `text.split('\n\n')`. Leading whitespace is ignored by split(); attached punctuation is not, so the word must have no punctuation before it inside the block and no punctuation immediately after it.
- All-caps limit: the test is `token.isupper()` on each whitespace token -- a standalone `P.P.S`, `P.P.S.` or `P.S.`, a sentence-initial `A` or `I`, an acronym and an uppercase bracket label like `[PLAN]` all count. Do NOT substitute a multi-letter regex such as `[A-Z]{2,}`; it misses `P.P.S.`/`P.S.` and sentence-initial `A`, so a homemade check can print "0 all-caps words" while the response has several.
- "words with all capital letters should appear less than 1 times" means ZERO such tokens: `count < 1`.
- Sentences: non-empty terminal-punctuation segments (`[.!?]+`), but count genuine sentences too -- periods inside `P.P.S.` or abbreviations add fragments to a naive splitter. Keep at least the stated number of real sentences with a margin.
- Banned keywords are tested as whole words AND as case-insensitive substrings: avoid words that merely contain one (e.g. `mighty` contains `might`, `kindly` and `kindness` contain `kind`, `unusually` contains `usually`). Check the required opening word, every required keyword and the postscript against the banned list too.
- Sections: marker lines `Section 1`, `Section 2`, ... at the start of a line, in order, exactly as many as the task states, inside a paragraph block and never before a block's required opening word. When the whole response must be wrapped in double quotation marks, the opening `"` may immediately precede `Section 1` on the first line (`"Section 1`), which still satisfies both the section marker and the wrapper.
- Quote wrapper: the first and last non-whitespace characters of the file are `"`; the closing quote follows the postscript's final period as the last character. Keep the inner text free of double quotes. A trailing newline is usually stripped by a reader, but make the last non-whitespace character the closing `"` anyway.
- Postscript: the response ends with a postscript whose first token starts with the required marker; keep it at the end of the last paragraph when the paragraph count is exact, never as an extra `\n\n` block. Under a quotation wrapper the closing `"` follows the postscript's final punctuation.
- No commas: zero `,` characters anywhere, including numbers, dates, list separators and abbreviations.

## Resolving clashes: satisfy both constraints on the same text
- Every explicit constraint is checked independently and ALL must pass at once. A global style rule (all lowercase, no commas, an all-caps limit) applies to the ENTIRE response, including any literal string the task requires: keep the required literal present but apply the task's own case, punctuation and placement rules to it (transform the literal). Never exempt a literal, drop a requirement, reproduce the prompt's spelling at the cost of another stated constraint, or declare the task impossible.
- A required postscript under an all-caps limit: a standalone `P.P.S`, `P.P.S.` or `P.S.` token has `isupper()` True and counts against the limit. Keep the literal prefix at the start of the postscript but glue the first word to it with NO space -- `P.P.S.Tomorrow ...` or `P.P.S.book ...` -- so the whitespace token contains lowercase letters and is not counted, while the postscript still starts with `P.P.S`. The glued first word must itself contain a lowercase letter: `P.P.S.A` or `P.P.S.I` is still `isupper()` True and still fails. Never ship `P.P.S. This ...` (space after the prefix), `P.P.S ...`, or a standalone `P.P.S.`/`P.P.S` token.
- Avoid every other all-caps token: no acronyms, no uppercase labels inside brackets, and no sentence-initial `A` or `I` -- start such sentences with a word containing lowercase letters (`The`, `One`, `Every`, `This`). `Section 1` is fine: `Section` is mixed case and `1` is a digit.
- A required paragraph opening word must be the literal first whitespace-delimited token of its '\n\n' block. Nothing may precede it inside the block: no heading, no wrapped title, no `Section 1` label, no quote, no punctuation before it or attached after it.
- A required quotation wrapper applies to the whole response while the section markers still have to be found: put the opening quote directly before `Section 1` on the first line (`"Section 1`) and the closing quote after the last sentence's final punctuation. The section count then includes that first marker block.
- If two constraints still look mutually exclusive, keep both by transforming the literal (glue the prefix, lowercase it, strip a banned character). The constraint that looks unmeetable is a signal to transform, not to exempt.

## Artifact contract
- The named file (e.g. `answer.md` in the workspace root) contains ONLY the response text: no markdown headings, no code fences, no preface ("Here is..."), no explanation, no verification report, no trailing commentary. Required section marker lines and the postscript are part of the response text.
- The file content is what is read and evaluated; it must genuinely answer the prompt's topic in readable prose while satisfying every constraint, not a bare list of keywords. The required keywords belong naturally in the prose.
- The required postscript is the last non-whitespace content; nothing follows its final punctuation except the closing quotation mark.
- The chat reply is the short confirmation the task asks for; it is not the response and does not replace the file.

## This workspace's verified facts
In this workspace `TASK.md` is at the root and the deliverable is `answer.md` at the root (its whole content is the response; the chat reply is only a short confirmation). TASK.md here asks for a typical day in the life of a baker with:
- at least 250 words and at least 18 sentences;
- exactly 6 `\n\n`-separated paragraphs; paragraph 3's first whitespace token must be the exact lowercase word `jasper`;
- exactly 2 section markers, `Section 1` and `Section 2`, each at the start of a line in order;
- the entire response wrapped in double quotation marks, so the first line can read `"Section 1`;
- zero commas;
- zero occurrences of the banned keywords `could`, `kind`, `might`, `usually`, as whole words AND as case-insensitive substrings;
- `nectar`, `paper` and `parrot` each present at least once;
- words with all capital letters fewer than 1 -- i.e. ZERO whitespace tokens for which `token.isupper()` is True;
- a postscript at the very end starting with `P.P.S`.

The observed failure in this workspace: a delivered answer that passed every other constraint failed only `capital_word_frequency`, and its sole all-caps whitespace token was a standalone `P.P.S.` left in `... P.P.S. The baker ...`; a sentence-initial `A` token had already been replaced with `One` and was also a would-be offender. A homemade check using `[A-Z]{2,}` or requiring length > 1 reported no all-caps words and missed these tokens.

Resolve the postscript/all-caps collision in this workspace by keeping `P.P.S` at the start of the postscript and gluing the first postscript word to it with no space, with the glued word containing lowercase letters: for example `P.P.S.Tomorrow ...`, `P.P.S.The ...` or `P.P.S.book ...`. Do NOT ship `P.P.S. The ...`, a standalone `P.P.S`/`P.P.S.` token, or `P.P.S.A`/`P.P.S.I`. Keep the postscript inside the last paragraph (block 6), not as a new `\n\n` block.

A layout verified here to satisfy all checks at once:
  block 1: `"Section 1` -- opening quote immediately followed by the marker, nothing else
  block 2: prose that starts with a mixed-case word (never a bare `A` or `I`)
  block 3: prose starting with the bare lowercase token `jasper`
  block 4: `Section 2` at the start of its line (alone, or followed after a single newline by the section's prose)
  block 5: prose
  block 6: prose whose last sentences are `... P.P.S.Tomorrow ...` followed by the closing `"`
That is 6 `\n\n` blocks, 2 section markers, the quote wrapper, paragraph 3 starting with `jasper`, and the postscript at the end -- all at once. The baker content is yours to write. If TASK.md differs from this description, the general procedure above and the checker's parsed rule list take precedence.

## Verify before replying
From the workspace root run:

    python .agents/skills/constrained-writing/scripts/check_constraints.py answer.md

(pass `--task TASK.md` if the task file has another name or location). The checker parses the task text, prints the parsed rules and one PASS/FAIL line per rule, and exits 0 only when every extracted check passes (1 on any failure, 2 when an input file is missing or no rule is recognized).

Rules for using its output:
- Every line must read PASS and the exit code must be 0. A FAIL line is an unmet requirement, even if it is one all-caps token, one comma, one wrong paragraph opening token or one missing quote character: change the file so the check passes, then run the checker again. Do not rationalize a known violation away as a conflict or as impossible; the resolutions above are the actual fixes.
- Re-read the saved file end to end once. Confirm the checker's parsed rule list matches the task's actual constraints; verify any rule the checker did not recognize with a direct check on the saved file and fix any mismatch.
- Never finish while any check is failing or any requirement is unresolved.
- If `python` is unavailable, perform the identical checks in the shell (whitespace-token all-caps via `split()` + `isupper()` on the whole file, comma count, `split('\n\n')` block count and each block's first token, section line starts, banned-keyword whole-word and substring hits, sentence segments, whitespace word count, the first and last non-whitespace characters, and the postscript prefix in the last block) and reply only when all pass. On PowerShell never use a bash heredoc (`python - <<'PY'`); use a here-string (`$code = @' ... '@; $code | python -`) or the checker script itself.
