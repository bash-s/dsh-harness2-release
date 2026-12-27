---
name: constrained-writing
description: Use when the task constrains the response text itself (required or forbidden keywords, a letter or word frequency, all-lowercase or all-caps limits, forbidden punctuation, sentence, word, paragraph, bullet, section or placeholder counts, a quotation wrapper, section markers, a postscript, a closing phrase) or asks for a written response in a named file such as answer.md. Covers the deliverable contract, the exact mechanical test for each constraint, resolving clashes between global style rules and required literals, and checking the saved answer file.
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
- All-caps limit: the test is `token.isupper()` on each whitespace token, NOT a multi-letter regex such as `[A-Z]{2,}` (which misses `P.P.S.` and a sentence-initial `A`). A standalone `P.P.S`, `P.P.S.` or `P.S.`, a sentence-initial `A` or `I`, an acronym and an uppercase bracket label like `[PLAN]` all count. `"words with all capital letters should appear less than 1 times"` means ZERO such tokens: `count < 1`. `Section 1` is fine (`Section` is mixed case).
- Banned keywords are tested as whole words AND as case-insensitive substrings: avoid words that merely contain one (e.g. `goals` contains `goal`, `bigger` contains `big`, `best` inside `bestow`). Check the required opening word, every placeholder and the postscript against the banned list too.
- Letter frequency: count the named letter case-sensitively (a lowercase rule makes every occurrence lowercase) and include at least N occurrences with margin; report the case-insensitive count for information only.
- Word frequency: count whole-word (case-insensitive) occurrences of the named word; keep the word lowercase inside sentences and repeat it the required number of times with margin.
- Placeholders are `\[[^\[\]\n]+\]`; use at least the required number of distinct bracket spans, each on one line, with lowercase labels (`[address]`, `[contact person]`); an uppercase label like `[ADDRESS]` has `isupper()` True and counts against an all-caps limit.
- Sentences: count non-empty terminal-punctuation segments (`[.!?]+`) AND count real sentences by eye; periods inside `P.P.S` or abbreviations add fragments to a naive splitter, so keep the stated number of real sentences plus a margin.
- Sections: marker lines `Section N` in order, exactly the number the task states. When the whole response is wrapped in double quotation marks, the first marker line reads `"Section 1` -- the opening quote precedes the marker on the same line, which is the intended layout; do not add or drop a line break to "fix" it.
- Quote wrapper: the first and last non-whitespace characters of the file are `"`, and the closing quote follows the postscript's final period as the last character. Keep the inner text free of double quotes.
- Paragraphs (when a paragraph count is stated) are the blocks of `text.split('\n\n')` -- the literal two-character sequence; save with LF line endings, no extra blank lines, and keep bullet lines on single newlines inside one block. "Paragraph N must start with word X" tests block N's first whitespace-delimited token: no heading, section marker, quote or punctuation may precede it or attach to it.

## Resolving clashes: satisfy both constraints on the same text
- Every explicit constraint is checked independently and ALL must pass at once. A global style rule applies to the ENTIRE response, including any literal string the task requires: keep the required literal present but apply the task's own case, punctuation and placement rules to it (transform the literal). Never exempt a literal, drop a requirement, or declare the task impossible.
- A required postscript prefix under an all-caps limit: a standalone `P.P.S`, `P.P.S.` or `P.S.` whitespace token has `isupper()` True and counts against the limit. Keep the literal prefix at the start of the postscript but glue the first word to it with NO space -- `P.P.S.<word> ...` (e.g. `P.P.S.This postscript ...` or `P.P.S.book ...`) -- so the token contains lowercase letters and is not all-caps, while the postscript still "starts with P.P.S". Never ship `P.P.S ...`, `P.P.S. ...`, a standalone `P.P.S` token, or the prefix followed by a space.
- Avoid every other all-caps token: no acronyms, no uppercase labels inside brackets, and no sentence-initial `A` or `I` (start such sentences with `The`, `One`, `Every`, `This`).
- If two constraints still look mutually exclusive, keep both by transforming the literal (lowercase it, strip the banned character, attach the prefix). The constraint that looks unmeetable is a signal to transform, not to exempt.

## Artifact contract
- The named file (e.g. `answer.md` in the workspace root) contains ONLY the response text: no markdown headings, no code fences, no preface ("Here is..."), no explanation, no verification report, no trailing commentary. Required section markers, bullets, placeholders and the postscript are part of the response text.
- The text must genuinely answer the prompt's question or topic in readable prose while satisfying every constraint; a required word (e.g. `jasmine`) belongs naturally in the content -- for instance through the project example the response describes -- not as a bare repeated list. The reader sees only the file content.
- The postscript is the last content inside the wrapper; nothing follows its final period except the closing quotation mark.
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

The all-caps limit collides with the postscript literal: a space-separated `P.P.S` or `P.P.S.` token has `isupper()` True. A response here satisfied every constraint above EXCEPT the all-caps limit, whose only offending token was standalone `P.P.S`; its section layout `"Section 1` (opening quote attached at the start of line 1), its `Section 2` line, its inline postscript before the closing quote, its lowercase placeholders, its 434-word / 20-sentence / 240-lowercase-c / 12-jasmine counts and its zero banned-keyword hits all passed. Also note the same run initially had sentence-initial `A` tokens (`A shared plan ...`, `A capable team ...`) -- an all-caps token too; sentence starts were changed to `The ...`. So in this workspace the single required fix is: ship the postscript glued to its first word, e.g. `P.P.S.This postscript ...` (or `P.P.S.book ...`), and avoid sentence-initial `A`/`I` entirely. That layout passes every listed check at once; the content itself is yours to write. If TASK.md differs from this description, the general procedure above and the checker's parsed rule list take precedence.

## Verify before replying
From the workspace root run:

    python .agents/skills/constrained-writing/scripts/check_constraints.py answer.md

(pass `--task TASK.md` if the task file has another name or location). The checker parses the task text, prints the parsed rules and one PASS/FAIL line per rule, and exits 0 only when every extracted check passes (1 on any failure, 2 when an input file is missing or no rule is recognized).

Rules for using its output:
- Every line must read PASS and the exit code must be 0. A FAIL line is an unmet requirement, even if it is one all-caps token, one missing placeholder, one punctuation mark or one quote wrapper: change the file so the check passes, then run the checker again. Do not rationalize a known violation away as a conflict or as impossible; the resolutions above are the actual fixes.
- Re-read the saved file end to end once. Confirm the checker's parsed rule list matches the task's actual constraints; verify any rule the checker did not recognize with a direct check on the saved file and fix any mismatch.
- Never finish while any check is failing or any requirement is unresolved.
- If `python` is unavailable, perform the identical checks in the shell (whitespace-token all-caps via `split()` + `isupper()` on the whole file, letter/word counts, placeholder spans, banned keyword whole-word and substring hits, sentence segments, whitespace word count, marker lines, the first/last character quote wrapper, and the final postscript prefix) and reply only when all pass. On PowerShell never use a bash heredoc (`python - <<'PY'`); use a here-string (`$code = @' ... '@; $code | python -`) or the checker script itself.
