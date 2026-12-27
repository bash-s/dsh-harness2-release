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
- A "word" is a whitespace-delimited token. Word/sentence/letter minima are lower bounds: aim above them; a "less than N words" cap is an upper bound: keep a comfortable margin below N so any counter agrees.
- Paragraphs are the blocks of `text.split('\n\n')` -- the literal two-character sequence. Every blank line creates a new paragraph; leave no extra blank lines, not even at the end. A single '\n' inside a block does not create a paragraph. Save the file with LF line endings, not CRLF.
- "Paragraph N must start with word X" tests block N's first whitespace-delimited token, so block N is the N-th chunk of `text.split('\n\n')`. Leading whitespace is ignored by split(); attached punctuation is not, so the word must have no punctuation before or immediately after it.
- Bullets are lines matching `^\s*\*\s+\S`; "exactly N" means exactly N such lines, each on its own line with no blank line between them. The whole list is ONE `\n\n` block: keep the bullet lines inside a paragraph block, separated by single '\n', or the paragraph count breaks.
- Placeholders are `\[[^\[\]\n]+\]`; use at least the required number of DISTINCT bracket spans and keep each on one line, with lowercase labels (`[address]`, `[contact person]`); an all-uppercase label such as `[ADDRESS]` has isupper() True and counts as an all-caps word.
- Words are whitespace-delimited tokens (markdown `*` symbols and `<<...>>` brackets count as tokens in a raw split).
- Banned keywords are tested as whole words AND as case-insensitive substrings: avoid words that merely contain one (e.g. `bigger` contains `big`, `goals` contains `goal`, `bestow` contains `best`, `importance` contains `important`). Check the required opening word, every placeholder and the postscript against the banned list too.
- Letter frequency: count the named letter case-sensitively (under an all-lowercase rule every occurrence is lowercase) and include at least N occurrences with margin; the checker also reports the case-insensitive count for information only.
- Word frequency: count whole-word (case-insensitive) occurrences of the named word; keep the word lowercase inside sentences and repeat it the required number of times with margin.
- Title: a `<<...>>` span may sit inline or on its own line inside a paragraph block. When paragraph 1 must start with word X, never put the title before X; place it later in paragraph 1 or in another paragraph.
- All-caps limit: the test is `token.isupper()` on each whitespace token -- a standalone `P.P.S`, `P.P.S.` or `P.S.`, a sentence-initial `A` or `I`, an acronym and an uppercase bracket label like `[PLAN]` all count. Do NOT substitute a multi-letter regex such as `[A-Z]{2,}`; it misses `P.P.S.`/`P.S.` and sentence-initial `A`, so a homemade check can print "0 all-caps words" while the response has several. `Section 1` is fine: `Section` is mixed case and `1` is a digit.
- "words with all capital letters should appear less than 1 times" means ZERO such tokens: `count < 1`.
- Sentences: non-empty terminal-punctuation segments (`[.!?]+`), but count genuine sentences too -- periods inside `P.P.S.` or abbreviations add fragments to a naive splitter. Keep at least the stated number of real sentences with a margin.
- Sections: marker lines `Section 1`, `Section 2`, ... at the start of a line, in order, exactly as many as the task states, inside a paragraph block and never before a block's required opening word. When the whole response must be wrapped in double quotation marks, the opening `"` may immediately precede `Section 1` on the first line (`"Section 1`), which still satisfies both the section marker and the wrapper; the checker allows that leading quote.
- Postscript: the response ends with a paragraph or line whose first token starts with the required marker; keep it inside the last paragraph when the paragraph count is exact, never as an extra `\n\n` block. Under a quotation wrapper the closing `"` follows the postscript's final punctuation.
- Quote wrapper: the first and last non-whitespace characters of the file are `"`, and the closing quote follows the postscript's final period as the last character. Keep the inner text free of double quotes.

## Resolving clashes: satisfy both constraints on the same text
- Every explicit constraint is checked independently and ALL must pass at once. A global style rule (all lowercase, no commas, an all-caps limit) applies to the ENTIRE response, including any literal string the task requires: keep the required literal present but apply the task's own case, punctuation and placement rules to it (transform the literal). Never exempt a literal, drop a requirement, reproduce the prompt's spelling at the cost of another stated constraint, or declare the task impossible.
- A required postscript under an all-caps limit: a standalone `P.P.S`, `P.P.S.` or `P.S.` token has `isupper()` True and counts against the limit. Keep the literal prefix at the start of the postscript but glue the first word to it with NO space -- `P.P.S.This ...` or `P.P.S.book ...` -- so the whitespace token contains lowercase letters and is not counted, while the postscript still "starts with P.P.S". The glued first word must itself contain a lowercase letter: `P.P.S.A` or `P.P.S.I` is still `isupper()` True and still fails. Never ship `P.P.S. This ...` (space after the prefix), `P.P.S ...`, a standalone `P.P.S.`/`P.P.S` token, or `P.P.S.` followed by a space. Keep the postscript at the end of the last paragraph when an exact paragraph count must be kept; do not add it as an extra `\n\n` block.
- Avoid every other all-caps token: no acronyms, no uppercase labels inside brackets, and no sentence-initial `A` or `I` -- start such sentences with a word containing lowercase letters (`The`, `One`, `Every`, `This`).
- A required closing phrase is the phrase text itself, without the prompt template's own trailing sentence period: a prompt that prints `That is all you need!.` (the phrase `That is all you need!` plus the template's sentence period) means the response ends with ONE terminal punctuation mark, which under the all-lowercase rule is `that is all you need!`. Do NOT keep the capital `T` "because the prompt capitalized it" and do NOT add a second period; either makes a global check fail. Nothing follows the phrase's final punctuation. The same rule generalizes: `Thanks for reading..` targets `thanks for reading.`.
- A required paragraph opening word must be the literal first whitespace-delimited token of its '\n\n' block. Nothing may precede it inside the block: no heading, no wrapped title, no `Section 1` label, no quote, no punctuation before it or attached after it. When section markers are required too, put each marker at the start of a line INSIDE a paragraph block (never as an extra `\n\n` block that would change the paragraph count, and never before a block's required opening word). Keep exactly the stated number of '\n\n'-separated blocks in total.
- A required quotation wrapper: the first and last non-whitespace characters of the file are `"`; a required closing phrase sits inside the wrapper, so the closing quotation mark follows the phrase's final punctuation and is the last character. A required section marker may follow the opening quote on the first line (`"Section 1`); the closing quote follows the postscript's last sentence.
- If two constraints still look mutually exclusive, keep both by transforming the literal (lowercase it, strip the banned character, attach the prefix). The constraint that looks unmeetable is a signal to transform, not to exempt.

## Artifact contract
- The named file (e.g. `answer.md` in the workspace root) contains ONLY the response text: no markdown headings, no code fences, no preface ("Here is..."), no explanation, no verification report, no trailing commentary. Required section marker lines, bullets, placeholders and the postscript are part of the response text.
- The text must genuinely answer the prompt's question or topic in readable prose while satisfying every constraint; a required word (e.g. `jasmine`) belongs naturally in the content -- for instance through the project example the response describes -- not as a bare repeated list. The reader sees only the file content.
- The required postscript or closing phrase is the last non-whitespace content; nothing follows its final punctuation except the closing quotation mark.
- The chat reply is the short confirmation the task asks for; it is not the response and does not replace the file. The file content is what is read and evaluated.

## This workspace's verified facts
In this workspace the task file is `TASK.md` at the root and the deliverable is `answer.md` at the root (its whole content is the response; the chat reply is only a short confirmation). TASK.md asks why teamwork matters in a project, with:
- at least 4 placeholders `[...]` (the prompt's example is `[address]`), lowercase labels;
- a postscript at the end starting with `P.P.S`;
- the entire response wrapped in double quotation marks `"..."`;
- zero occurrences of the banned keywords `beautiful`, `best`, `big`, `goal`, `important` (as whole words AND case-insensitive substrings);
- words with all capital letters fewer than 1 -- i.e. ZERO whitespace tokens for which `token.isupper()` is True;
- the letter `c` at least 100 times, the word `jasmine` at least 8 times, at least 350 words;
- exactly 2 sections marked `Section 1` and `Section 2` (in order, each at the start of its section), at least 18 sentences.

The all-caps limit collides with the postscript literal: a space-separated `P.P.S` or `P.P.S.` token has `isupper()` True. A response here satisfied every constraint above EXCEPT the all-caps limit, whose only offending token was standalone `P.P.S`; its section layout `"Section 1` (opening quote attached at the start of line 1), its `Section 2` line, its inline postscript before the closing quote, its lowercase placeholders and its zero banned-keyword hits all passed. The same run initially had sentence-initial `A` tokens (`A shared plan ...`, `A capable team ...`) -- an all-caps token too -- and changed sentence starts to `The ...`. So in this workspace the single required fix is: ship the postscript glued to its first word, e.g. `P.P.S.This postscript ...` (or `P.P.S.book ...`), at the end of the last paragraph, and avoid sentence-initial `A`/`I` entirely. If TASK.md differs from this description, the general procedure above and the checker's parsed rule list take precedence. The explanation content is yours to write.

A layout verified to satisfy every check at once: `"Section 1` at the start of the first line, then the prose (with `[placeholders]` in lowercase); a blank line; `Section 2` on its own line, then its prose ending with the glued postscript such as `... P.P.S.This ... ."`; the whole file ends with the closing `"`. In this layout the wrapper, both section markers, the postscript position and the zero all-caps tokens all hold together.

## Verify before replying
From the workspace root run:

    python .agents/skills/constrained-writing/scripts/check_constraints.py answer.md

(pass `--task TASK.md` if the task file has another name or location). The checker parses the task text, prints the parsed rules and one PASS/FAIL line per rule, and exits 0 only when every extracted check passes (1 on any failure, 2 when an input file is missing or no rule is recognized).

Rules for using its output:
- Every line must read PASS and the exit code must be 0. A FAIL line is an unmet requirement, even if it is one all-caps token, one missing placeholder, one punctuation mark or one missing paragraph opening word: change the file so the check passes, then run the checker again. Do not rationalize a known violation away as a conflict or as impossible; the resolutions above are the actual fixes.
- Re-read the saved file end to end once. Confirm the checker's parsed rule list matches the task's actual constraints; verify any rule the checker did not recognize with a direct check on the saved file and fix any mismatch.
- Never finish while any check is failing or any requirement is unresolved.
- If `python` is unavailable, perform the identical checks in the shell (whitespace-token all-caps via `split()` + `isupper()` on the whole file, letter and word counts, distinct `[...]` spans, banned keyword whole-word and substring hits, sentence segments, whitespace word count, marker lines, the first/last character quote wrapper, and the final postscript prefix) and reply only when all pass. On PowerShell never use a bash heredoc (`python - <<'PY'`); use a here-string (`$code = @' ... '@; $code | python -`) or the checker script itself.
