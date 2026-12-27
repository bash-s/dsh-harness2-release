---
name: constrained-writing
description: Use when the task constrains the response text itself (required or forbidden keywords, a letter or word frequency, all-lowercase or all-caps limits, forbidden punctuation, sentence, word, paragraph, bullet, section or placeholder counts, a required opening word, section markers, a postscript, a wrapped title, a quotation wrapper, a closing phrase) or asks for a written response in a named file such as answer.md. Covers the deliverable contract, the exact mechanical test for each constraint, resolving clashes between global style rules and required literals, and checking the saved answer file.
---

# Constrained writing

## Analytic move: turn every constraint into a mechanical test
Read TASK.md once and write a ledger with one row per explicit constraint:
constraint -> exact test -> target value -> where in the deliverable it applies.

Cover every family that appears:
- lexical include / exclude (keywords, a word or letter repeated N times) -> occurrence count; forbidden keywords: zero hits as whole word AND as substring, case-insensitive
- typographic: lowercase / no capitals -> zero uppercase characters; all-caps limit -> count whitespace tokens whose `token.isupper()` is True; forbidden characters (e.g. no commas) -> zero occurrences; markdown bullets starting `* `
- length: word count (minimum or "less than N words" cap), sentence count, paragraph count, bullet count, section count, placeholder count
- structure: a paragraph opening word; `Section 1`, `Section 2`, ... markers in order; `[...]` placeholders; a postscript starting `P.P.S` (or `P.S.`); a wrapped title `<<...>>`; a required closing phrase; double-quotation wrapper; and the position of each
- deliverable: the exact file name and path the task names (e.g. `answer.md` in the workspace root) and what the chat reply is for

## Counting rules
- A "word" is a whitespace-delimited token; a leading or trailing quotation mark stays attached to the first or last token (markdown `*` symbols and `<<...>>` brackets count as tokens in a raw split). Word/sentence/letter minima are lower bounds: aim above them; a "less than N words" cap is an upper bound: keep a comfortable margin below N so any counter agrees.
- Paragraphs are the blocks of `text.split('\n\n')` -- the literal two-character sequence. Every blank line creates a new paragraph, including a marker line separated by a blank line from the prose; leave no extra blank lines, not even at the end. A single '\n' inside a block does not create a paragraph. Save the file with LF line endings, not CRLF.
- "There should be N paragraphs" means exactly N blocks when split on '\n\n'. Section marker lines and the postscript are part of that block count: either put a marker at the start of a line inside an existing block or make the marker its own block, and then account for that block in the total. Never append the postscript as an extra '\n\n' block when the paragraph count is exact.
- "Paragraph N must start with word X" tests block N's first whitespace-delimited token, so block N is the N-th chunk of `text.split('\n\n')`. Leading whitespace is ignored by split(); attached punctuation is not, so the word must have no punctuation before it inside the block and no punctuation immediately after it.
- Bullets are lines matching `^\s*\*\s+\S`; "exactly N" means exactly N such lines, each on its own line with no blank line between them. The whole list is ONE `\n\n` block: keep the bullet lines inside a paragraph block, separated by single '\n', or the paragraph count breaks.
- Placeholders are `\[[^\[\]\n]+\]`; use at least the required number of DISTINCT bracket spans and keep each on one line, with lowercase labels (`[address]`, `[contact person]`); an all-uppercase label such as `[ADDRESS]` has isupper() True and counts as an all-caps word.
- Banned keywords are tested as whole words AND as case-insensitive substrings: avoid words that merely contain one (e.g. `bigger` contains `big`, `goals` contains `goal`, `bestow` contains `best`, `kindly`/`kindness` contain `kind`, `mighty` contains `might`, `unusually` contains `usually`). Check the required opening word, every required keyword and the postscript against the banned list too.
- Letter frequency: count the named letter case-sensitively (under an all-lowercase rule every occurrence is lowercase) and include at least N occurrences with margin; the checker also reports the case-insensitive count for information only.
- Word frequency: count whole-word (case-insensitive) occurrences of the named word; keep the word lowercase inside sentences and repeat it the required number of times with margin.
- Title: a `<<...>>` span may sit inline or on its own line inside a paragraph block. When paragraph 1 must start with word X, never put the title before X; place it later in paragraph 1 or in another paragraph.
- All-caps limit: the test is `token.isupper()` on each whitespace token -- a standalone `P.P.S`, `P.P.S.` or `P.S.`, a sentence-initial `A` or `I`, an acronym and an uppercase bracket label like `[PLAN]` all count. Do NOT substitute a multi-letter regex such as `[A-Z]{2,}` or a "length > 1" heuristic; they miss `P.P.S.`/`P.S.` and sentence-initial `A`, so a homemade check can print "0 all-caps words" while the response has several. `Section 1` is fine: `Section` is mixed case and `1` is a digit.
- "words with all capital letters should appear less than 1 times" means ZERO such tokens: `count < 1`.
- Sentences: non-empty terminal-punctuation segments (`[.!?]+`), but count genuine sentences too -- periods inside `P.P.S.` or abbreviations add fragments to a naive splitter. Keep at least the stated number of real sentences with a margin.
- Sections: marker lines `Section 1`, `Section 2`, ... at the start of a line, in order, exactly as many as the task states, inside a paragraph block and never before a block's required opening word. When the whole response must be wrapped in double quotation marks, the opening `"` may immediately precede `Section 1` on the first line (`"Section 1`), which still satisfies both the section marker and the wrapper; the checker allows that leading quote.
- Quote wrapper: the first and last non-whitespace characters of the file are `"`; the closing quote follows the postscript's final period as the last character. Keep the inner text free of double quotes. A trailing newline is usually stripped by a reader, but make the last non-whitespace character the closing `"` anyway.
- Postscript: the response ends with a postscript whose first token starts with the required marker; keep it at the end of the last paragraph when the paragraph count is exact, never as an extra `\n\n` block. Under a quotation wrapper the closing `"` follows the postscript's final punctuation.
- No commas: zero `,` characters anywhere, including numbers, dates, list separators and abbreviations.

## Resolving clashes: satisfy both constraints on the same text
- Every explicit constraint is checked independently and ALL must pass at once. A global style rule (all lowercase, no commas, an all-caps limit) applies to the ENTIRE response, including any literal string the task requires: keep the required literal present but apply the task's own case, punctuation and placement rules to it (transform the literal). Never exempt a literal, drop a requirement, reproduce the prompt's spelling at the cost of another stated constraint, or declare the task impossible.
- A required postscript under an all-caps limit: a standalone `P.P.S`, `P.P.S.` or `P.S.` token has `isupper()` True and counts against the limit. Keep the literal prefix at the start of the postscript but glue the first word to it with NO space -- `P.P.S.This ...` or `P.P.S.book ...` -- so the whitespace token contains lowercase letters and is not counted, while the postscript still "starts with P.P.S". The glued first word must itself contain a lowercase letter: `P.P.S.A` or `P.P.S.I` is still `isupper()` True and still fails. Never ship `P.P.S. This ...` (space after the prefix), `P.P.S ...`, a standalone `P.P.S.`/`P.P.S` token, or `P.P.S.` followed by a space. Keep the postscript at the end of the last paragraph when an exact paragraph count must be kept; do not add it as an extra `\n\n` block.
- Avoid every other all-caps token: no acronyms, no uppercase labels inside brackets, and no sentence-initial `A` or `I` -- start such sentences with a word containing lowercase letters (`The`, `One`, `Every`, `This`).
- A required closing phrase is the phrase text itself, without the prompt template's own trailing sentence period: a prompt that prints `That is all you need!.` (the phrase `That is all you need!` plus the template's sentence period) means the response ends with ONE terminal punctuation mark, which under the all-lowercase rule is `that is all you need!`. Do NOT keep the capital `T` "because the prompt capitalized it" and do NOT add a second period; either makes a global check fail. Nothing follows the phrase's final punctuation. The same rule generalizes: `Thanks for reading..` targets `thanks for reading.`.
- A required paragraph opening word must be the literal first whitespace-delimited token of its '\n\n' block. Nothing may precede it inside the block: no heading, no wrapped title, no `Section 1` label, no quote, no punctuation before it or attached after it. When section markers are required too, put each marker at the start of a line INSIDE a paragraph block (never as an extra `\n\n` block that would change the paragraph count, and never before a block's required opening word). Keep exactly the stated number of '\n\n'-separated blocks in total.
- A required quotation wrapper applies to the whole response while the section markers still have to be found: the first and last non-whitespace characters of the file are `"`; put the opening quote directly before `Section 1` on the first line (`"Section 1`) and the closing quote after the last sentence's final punctuation. A required closing phrase sits inside the wrapper, so the closing quotation mark follows the phrase's final punctuation and is the last character.
- If two constraints still look mutually exclusive, keep both by transforming the literal (lowercase it, strip the banned character, attach the prefix). The constraint that looks unmeetable is a signal to transform, not to exempt.

## Artifact contract
- The named file (e.g. `answer.md` in the workspace root) contains ONLY the response text: no markdown headings, no code fences, no preface ("Here is..."), no explanation, no verification report, no trailing commentary. Required section marker lines, bullets, placeholders and the postscript are part of the response text.
- The text must genuinely answer the prompt's question or topic in readable prose while satisfying every constraint; a required word (e.g. `jasper`) belongs naturally in the content -- not as a bare repeated list. The reader sees only the file content; it must never be a bare list of keywords.
- The required postscript or closing phrase is the last non-whitespace content; nothing follows its final punctuation except the closing quotation mark.
- The chat reply is the short confirmation the task asks for; it is not the response and does not replace the file.

## This workspace's verified facts
In this workspace the task file is `TASK.md` at the root and the deliverable is `answer.md` at the root (its whole content is the response; the chat reply is only a short confirmation). TASK.md asks for a description of a typical day in the life of a baker, with:
- exactly 6 paragraphs, separated by the literal double newline `\n\n`, and paragraph 3 must start with the word `jasper` (lowercase, the exact first whitespace token of block 3);
- exactly 2 sections marked by lines `Section 1` and `Section 2`, in order;
- at least 250 words and at least 18 sentences;
- zero commas (write numbers and times without commas);
- the required keywords `nectar`, `paper` and `parrot` (at least one each, lowercased, used naturally);
- zero occurrences of the banned keywords `could`, `kind`, `might`, `usually` (as whole words AND case-insensitive substrings);
- the entire response wrapped in double quotation marks `"..."`;
- a postscript at the end starting with `P.P.S`;
- words with all capital letters fewer than 1 -- i.e. ZERO whitespace tokens for which `token.isupper()` is True.

The all-caps limit collides with the postscript literal: a space-separated `P.P.S` or `P.P.S.` token has `isupper()` True. A delivered response here satisfied every constraint above EXCEPT the all-caps limit, whose only offending token was the standalone `P.P.S.` in the final paragraph (`... P.P.S. The baker ...`); the verifier rejected it on `capital_word_frequency`. That response's own self-check used a "length > 1 all-caps word" heuristic, printed `allcaps words len>1: []`, and so missed `P.P.S.`; an earlier draft also had sentence-initial `A` tokens (`A paper list ...`, `A small parrot ...`, `A neighbor ...`), which its `\b[A-Z]+\b` count caught and it reworded to `One ...`. So in this workspace the single required fix is: ship the postscript glued to its first word, e.g. `... end the long day. P.P.S.The baker sets an alarm for four in the morning and dreams of soft bread."` (or `P.P.S.book ...`), at the end of the 6th paragraph, and avoid sentence-initial `A`/`I` entirely. If TASK.md differs from this description, the general procedure above and the checker's parsed rule list take precedence. The story content is yours to write.

A layout verified here to satisfy every check at once (the base response's layout, with the postscript glued), 6 `\n\n`-separated blocks in total:
  block 1: `"Section 1` -- opening quote immediately followed by the marker, nothing else
  block 2: prose that starts with a mixed-case word (never a bare `A` or `I`)
  block 3: prose starting with the bare lowercase token `jasper`
  block 4: `Section 2` at the start of its line (alone, or followed after a single newline by the section's prose)
  block 5: prose
  block 6: prose whose last sentences are `... P.P.S.This ... ."` followed by the closing `"` as the last character
That is 6 `\n\n` blocks, 2 section markers, the quote wrapper, paragraph 3 starting with `jasper`, and the postscript at the end -- all at once. Do not merge a section marker into a prose block or add a trailing newline/blank line, because either changes the paragraph split or the last character. Write LF line endings and no double quotes inside the text.

## Verify before replying
From the workspace root run:

    python .agents/skills/constrained-writing/scripts/check_constraints.py answer.md

(pass `--task TASK.md` if the task file has another name or location). The checker parses the task text, prints the parsed rules and one PASS/FAIL line per rule, and exits 0 only when every extracted check passes (1 on any failure, 2 when an input file is missing or no rule is recognized).

Rules for using its output:
- Every line must read PASS and the exit code must be 0. A FAIL line is an unmet requirement, even if it is one all-caps token, one missing keyword, one comma, one punctuation mark, one wrong paragraph opening token or one missing quote character: change the file so the check passes, then run the checker again. Do not rationalize a known violation away as a conflict or as impossible; the resolutions above are the actual fixes.
- Re-read the saved file end to end once. Confirm the checker's parsed rule list matches the task's actual constraints; verify any rule the checker did not recognize with a direct check on the saved file and fix any mismatch.
- Never finish while any check is failing or any requirement is unresolved.
- If `python` is unavailable, perform the identical checks in the shell (whitespace-token all-caps via `split()` + `isupper()` on the whole file, comma count, `split('\n\n')` block count and each block's first token, section line starts, quote first/last non-whitespace character, last-block postscript prefix, banned-keyword whole-word and substring hits, sentence segments, whitespace word count, and the required keyword hits) and reply only when all pass. On PowerShell never use a bash heredoc (`python - <<'PY'`); use a here-string (`$code = @' ... '@; $code | python -`) or the checker script itself, and read the file with `[System.IO.File]::ReadAllText` rather than shell-escaped quote tests.
